# Stage 05: Distribution Drift Detection (KS Gauges & Evidently AI)

Complete observability stack combining FastAPI, Prometheus, Grafana, Loki, rolling two-sample Kolmogorov-Smirnov (KS) drift gauges, and on-demand Evidently AI HTML drift reports.

## Prerequisites

- Complete the [monitoring environment installation](../../README.md#installation).
- Start Docker with Linux containers enabled.

---

## Step 1: Prepare the Bundle and Launch the Stack

Run each command from the repository root.

1. Activate the monitoring virtual environment:

```powershell
./.venv-monitor/Scripts/Activate.ps1
```

2. Enter the stage directory:

```powershell
Push-Location ./03-monitoring/05-drift
```

3. Provide a model bundle using **one** of the following options (both `model.json` and `reference.csv` with at least 50 finite normal rows are required):

   - **Option A — Generate a synthetic local fixture**:

```powershell
python demo.py
```

   - **Option B — Copy an existing bundle exported by DVC or MLflow**:

```powershell
Copy-Item -Recurse "D:\exports\bundle" ./bundle
```

4. Build and start FastAPI, Prometheus, Grafana, and Loki:

```powershell
docker compose up -d --build
```

5. Confirm all four containers are running:

```powershell
docker compose ps
```

---

## Step 2: Verify Stack Health

1. Confirm API health and model identity:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

2. Confirm Loki readiness:

```powershell
Invoke-RestMethod http://127.0.0.1:3100/ready
```

3. Open Prometheus Targets (`http://127.0.0.1:9090/targets`) and verify `detector` is `UP`.

4. Open the provisioned Grafana dashboard at `http://127.0.0.1:3000/d/mvtec` (default login `admin` / `admin`).

---

## Step 3: Observe Warm-Up, Normal Baseline, and Drift Detection

The API maintains an in-memory rolling window of the last `50` valid predictions per process. Before 50 valid predictions arrive, `ad_drift` reports `-1` and `GET /report` returns HTTP `409`. Once full, the service runs a two-sample KS test against `bundle/reference.csv` for both `brightness` and `score` (`p < 0.01` sets `ad_drift` to `1`, otherwise `0`).

1. Restart the API container to start from a clean warm-up window:

```powershell
docker compose restart api
```

2. Wait until the API responds with HTTP `200`:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

3. Send 20 normal requests (window is still warming up):

```powershell
python send.py --count 20
```

4. Request `/report` during warm-up (expected HTTP `409 Conflict`):

```powershell
curl.exe -i http://127.0.0.1:8000/report
```

5. Send 40 more normal requests to fill the 50-sample window:

```powershell
python send.py --count 40
```

6. Export the baseline Evidently AI HTML report:

```powershell
curl.exe -f http://127.0.0.1:8000/report -o normal.html
```

7. Send 60 brightness-shifted requests (`--factor 1.8`) to replace the window with drifted traffic:

```powershell
python send.py --count 60 --factor 1.8
```

8. Export the drifted Evidently AI HTML report:

```powershell
curl.exe -f http://127.0.0.1:8000/report -o drift.html
```

9. Inspect the **KS drift** (`ad_drift`) panel in Grafana (`http://127.0.0.1:3000/d/mvtec`) and open `normal.html` vs. `drift.html` in a browser to compare `brightness` and `score` distributions.

> **Interpretation Note**: Evidently AI's `DataDriftPreset` uses its own statistical tests and thresholds, so its overall verdict can differ from the KS `p < 0.01` Prometheus gauge. Input distribution shift indicates environmental or camera changes; always verify accuracy on labeled samples before retraining or replacing a model.

---

## Step 4: Query Metrics and Logs

### PromQL queries (`http://127.0.0.1:9090`)

1. Request rate per second by outcome:

```promql
sum by (outcome) (rate(ad_requests_total[1m]))
```

2. Estimated p95 inference latency (seconds):

```promql
histogram_quantile(0.95, sum by (le) (rate(ad_seconds_bucket[1m])))
```

3. Mean anomaly score:

```promql
rate(ad_score_sum[1m]) / rate(ad_score_count[1m])
```

4. Rolling KS drift flags (`-1` warmup, `0` normal, `1` drifted):

```promql
ad_drift
```

### LogQL queries (Grafana Explore -> Loki)

1. All flagged anomaly predictions:

```logql
{job="detector"} | json | flagged="true"
```

2. Specific prediction by `request_id`:

```logql
{job="detector"} | json | request_id="REPLACE_WITH_REQUEST_ID"
```

---

## Step 5: Run Automated Verification Tests

With a valid `bundle/` present in this directory and the monitoring environment active, execute the integration test suite (`test_service.py`):

```powershell
python -m unittest -q
```

The test suite verifies `/health`, invalid image rejection (`400`), warm-up guard (`409`), threshold decisions, model identity propagation, mocked Loki background publishing, Prometheus `/metrics/` output, and Evidently AI HTML `/report` rendering.

---

## Step 6: Shutdown

1. Stop and remove all containers:

```powershell
docker compose down
```

2. Return to the repository root:

```powershell
Pop-Location
```

Inspect container logs if troubleshooting:

```powershell
docker compose logs api
```
