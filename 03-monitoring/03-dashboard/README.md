# Stage 03: Grafana Service Dashboard

Add auto-provisioned Grafana on top of FastAPI and Prometheus to visualize request throughput, p95 latency, mean anomaly score, and flagged fraction in real time.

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
Push-Location ./03-monitoring/03-dashboard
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

4. Build and start FastAPI, Prometheus, and Grafana:

```powershell
docker compose up -d --build
```

5. Verify container status:

```powershell
docker compose ps
```

---

## Step 2: Verify API Health and Prometheus Scraping

1. Verify the loaded model identity:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

2. Open Prometheus Targets at `http://127.0.0.1:9090/targets` and verify `detector` is `UP`.

3. Optionally test invalid request accounting (expected HTTP `400`):

```powershell
curl.exe -i -X POST --data-binary invalid http://127.0.0.1:8000/predict
```

---

## Step 3: Observe Live Traffic on the Grafana Dashboard

1. Open the auto-provisioned dashboard at `http://127.0.0.1:3000/d/mvtec`.
   - Default credentials on a fresh container: `admin` / `admin` (change or skip when prompted).
   - Configuration files: [`sources.yaml`](sources.yaml), [`provider.yaml`](provider.yaml), and [`dashboard.json`](dashboard.json).

2. Send 120 normal requests to establish baseline panels:

```powershell
python send.py --count 120
```

3. Wait 10 seconds so Prometheus records at least two scrape intervals of normal traffic:

```powershell
Start-Sleep -Seconds 10
```

4. Send 120 brightness-shifted requests (`--factor 1.8`) to produce a visible spike in mean score and flagged fraction:

```powershell
python send.py --count 120 --factor 1.8
```

5. Set the dashboard time range to **Last 15 minutes** and compare **Request/s**, **P95 (s)**, **Mean score**, and **Flagged fraction**.

> **Troubleshooting**: If panels show no data, open Grafana Explore and query `up{job="detector"}` against Prometheus.

---

## Step 4: Shutdown

1. Stop and remove containers before starting another stage:

```powershell
docker compose down
```

2. Return to the repository root:

```powershell
Pop-Location
```

Inspect API logs on startup issues with:

```powershell
docker compose logs api
```
