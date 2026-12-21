# Stage 04: Structured Prediction Logs with Loki

Extend the monitoring stack with Grafana Loki so every successful prediction emits a structured JSON log event correlated by `request_id`, `run_id`, and `data_id`.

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
Push-Location ./03-monitoring/04-logs
```

3. Provide a model bundle using **one** of the following options:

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

5. Verify all four containers are running:

```powershell
docker compose ps
```

---

## Step 2: Verify Stack Readiness and Generate Traffic

1. Check API health:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

2. Check Loki readiness (wait until it returns `ready`):

```powershell
Invoke-RestMethod http://127.0.0.1:3100/ready
```

3. Send one normal prediction (note the returned `request_id`):

```powershell
python send.py --count 1
```

4. Send one brightness-shifted prediction (note the returned `request_id` and `flagged: True`):

```powershell
python send.py --count 1 --factor 1.8
```

5. Generate normal and shifted traffic batches to populate dashboard panels and log streams:

```powershell
python send.py --count 60
```

```powershell
Start-Sleep -Seconds 10
```

```powershell
python send.py --count 60 --factor 1.8
```

---

## Step 3: Query Structured Logs in Grafana + Loki

1. Open the provisioned dashboard at `http://127.0.0.1:3000/d/mvtec` (default login `admin` / `admin`) to view Prometheus panels, **Loki failures** (`ad_log_errors_total`), and the embedded **Requests** log panel.

2. Open **Grafana Explore**, select the **Loki** datasource, and run each LogQL query individually:

   - **Filter all flagged anomaly predictions**:

```logql
{job="detector"} | json | flagged="true"
```

   - **Trace a single prediction by `request_id`** (replace the placeholder with a `request_id` printed by `send.py`):

```logql
{job="detector"} | json | request_id="REPLACE_WITH_REQUEST_ID"
```

   - **Filter predictions by model `run_id`**:

```logql
{job="detector"} | json | run_id="offline"
```

> **Logging Design**: Only `job="detector"` is indexed as a Loki stream label to prevent high-cardinality label explosion. High-cardinality fields (`request_id`, `run_id`, `data_id`) remain inside the JSON payload and are parsed at query time with `| json`. Failed Loki deliveries increment `ad_log_errors_total` without blocking inference.

---

## Step 4: Shutdown

1. Stop and remove all containers:

```powershell
docker compose down
```

2. Return to the repository root:

```powershell
Pop-Location
```

Inspect container stdout events at any time with:

```powershell
docker compose logs api
```
