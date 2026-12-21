# Stage 02: Inference Metrics with Prometheus

Containerize the FastAPI inference service alongside Prometheus to scrape request counts by outcome, inference latency histograms, and anomaly score distributions.

## Prerequisites

- Complete the [monitoring environment installation](../../README.md#installation).
- Start Docker with Linux containers enabled.

---

## Step 1: Prepare the Bundle and Launch Services

Run each command from the repository root.

1. Activate the monitoring virtual environment:

```powershell
./.venv-monitor/Scripts/Activate.ps1
```

2. Enter the stage directory:

```powershell
Push-Location ./03-monitoring/02-metrics
```

3. Provide a model bundle using **one** of the following options (Docker Compose mounts `./bundle` read-only into the API container):

   - **Option A — Generate a synthetic local fixture**:

```powershell
python demo.py
```

   - **Option B — Copy an existing bundle exported by DVC or MLflow**:

```powershell
Copy-Item -Recurse "D:\exports\bundle" ./bundle
```

4. Build and start the API and Prometheus containers in detached mode:

```powershell
docker compose up -d --build
```

5. Confirm both containers are running:

```powershell
docker compose ps
```

---

## Step 2: Verify Endpoints and Generate Traffic

1. Check `/health` on the containerized API:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

2. Send one normal image:

```powershell
python send.py --count 1
```

3. Send one brightness-shifted image (`--factor 1.8`):

```powershell
python send.py --count 1 --factor 1.8
```

4. Open Prometheus Targets at `http://127.0.0.1:9090/targets` and verify that the `detector` job state is `UP` (Prometheus scrapes `/metrics/` every 5 seconds).

5. Generate a batch of 60 prediction requests:

```powershell
python send.py --count 60
```

6. Send an invalid payload to increment the `error` outcome counter (expected HTTP `400`):

```powershell
curl.exe -i -X POST --data-binary invalid http://127.0.0.1:8000/predict
```

7. Inspect the raw Prometheus exposition text from the API:

```powershell
curl.exe http://127.0.0.1:8000/metrics/
```

---

## Step 3: Query Metrics in Prometheus

Wait at least 10 seconds (two scrape intervals), open `http://127.0.0.1:9090`, and run each PromQL query individually:

1. **Request rate per second by outcome (`ok`, `flagged`, `error`)**:

```promql
sum by (outcome) (rate(ad_requests_total[1m]))
```

2. **Estimated p95 inference latency in seconds**:

```promql
histogram_quantile(0.95, sum by (le) (rate(ad_seconds_bucket[1m])))
```

3. **Mean anomaly score across valid predictions**:

```promql
rate(ad_score_sum[1m]) / rate(ad_score_count[1m])
```

Invalid images increment `ad_requests_total{outcome="error"}` and are excluded from latency and score histograms.

---

## Step 4: Shutdown

1. Stop and remove the Docker Compose services before switching to another stage on the same ports:

```powershell
docker compose down
```

2. Return to the repository root:

```powershell
Pop-Location
```

If startup fails, inspect container logs with:

```powershell
docker compose logs api
```
