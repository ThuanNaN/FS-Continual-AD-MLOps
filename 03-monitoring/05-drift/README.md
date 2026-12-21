# Anomaly detection and drift monitoring

Run FastAPI, Prometheus, Grafana and Loki with rolling drift indicators and on-demand Evidently reports.

## Setup

Install the [monitoring environment](../../README.md#installation) and start Docker with Linux containers. From the repository root, run the following in PowerShell. Use exactly one bundle source. Skip `demo.py` when reusing an existing bundle. Compose mounts the local bundle read-only.

```powershell
./.venv-monitor/Scripts/Activate.ps1
Push-Location ./03-monitoring/05-drift
python demo.py
# Alternative to demo.py for an existing export
# Copy-Item -Recurse "D:\exports\bundle" ./bundle
docker compose up -d --build
docker compose ps
```

The [bundle contract](../../02-mlflow/README.md#bundle-schema) defines the model and reference format. Both files are required. Restart the API after replacing a bundle.

## Inference

Use a second terminal in this directory for requests if Uvicorn is running in the foreground. Activate the monitoring environment in that terminal as well.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
python send.py --count 1
python send.py --count 1 --factor 1.8
```

`GET /health` returns the category, data ID and run ID. `POST /predict` accepts raw image bytes and returns those identifiers plus `request_id`, `latency_ms`, `brightness`, `score` and `flagged`. Invalid image data returns HTTP 400. Use [OpenAPI](http://127.0.0.1:8000/docs) to inspect routes.

For a real bundle, append `--source "D:\images\can\good"` to the client commands. The client cycles through files if the count exceeds the directory size. Use distinct images for distribution analysis.

## Prometheus

Check [target health](http://127.0.0.1:9090/targets) before generating traffic. Prometheus scrapes `/metrics/` every five seconds. Allow at least two scrapes before evaluating rates.

```powershell
python send.py --count 60
curl.exe -i -X POST --data-binary invalid http://127.0.0.1:8000/predict
curl.exe http://127.0.0.1:8000/metrics/
```

Run these queries in [Prometheus](http://127.0.0.1:9090).

```promql
sum by (outcome) (rate(ad_requests_total[1m]))
histogram_quantile(0.95, sum by (le) (rate(ad_seconds_bucket[1m])))
rate(ad_score_sum[1m]) / rate(ad_score_count[1m])
```

The queries return requests per second by outcome, estimated p95 latency in seconds and mean score. Invalid images increment the error counter and are excluded from latency and score histograms.

## Grafana

Open the [provisioned dashboard](http://127.0.0.1:3000/d/mvtec). On a fresh local instance, sign in with `admin` / `admin` and change the password when prompted. The dashboard definition is in [dashboard.json](dashboard.json). Data sources are configured in [sources.yaml](sources.yaml).

```powershell
python send.py --count 120
Start-Sleep -Seconds 10
python send.py --count 120 --factor 1.8
```

Use a 15-minute range to compare latency, traffic, mean score and flagged fraction. The fraction excludes invalid requests. Empty intervals can produce gaps when no valid requests occurred. For missing panels, verify `up{job="detector"}` in Grafana Explore.

## Structured logs

Check [Loki readiness](http://127.0.0.1:3100/ready). Send a prediction and copy the returned request ID. Select Loki in Grafana Explore and run the following LogQL queries individually.

```logql
{job="detector"} | json | flagged="true"
{job="detector"} | json | request_id="REPLACE_WITH_REQUEST_ID"
```

The API writes successful prediction events to stdout and sends them to Loki in a background task. Only `job` is indexed as a stream label. Request and run IDs remain JSON fields. Failed deliveries increment `ad_log_errors_total`. Inspect `docker compose logs api` for local events. Failed writes are not replayed.

## Distribution drift

The API keeps the last 50 successful predictions in process memory. Restarting the service clears the window. Use one worker per category. Run the following against the synthetic fixture, waiting for `/health` to respond after restart.

```powershell
docker compose restart api
# Resume after the health endpoint returns HTTP 200
python send.py --count 20
curl.exe -i http://127.0.0.1:8000/report
python send.py --count 40
curl.exe -f http://127.0.0.1:8000/report -o normal.html
python send.py --count 60 --factor 1.8
curl.exe -f http://127.0.0.1:8000/report -o drift.html
```

Before the window fills, `/report` returns HTTP 409 and `ad_drift` is -1. Once full, each feature is compared with `reference.csv` using a two-sample Kolmogorov–Smirnov test. A p-value below 0.01 sets the corresponding gauge to 1. Otherwise it is 0.

Compare brightness and score in the two HTML files. Evidently uses its own `DataDriftPreset` criteria, so its result can differ from the gauges. A distribution change alone cannot establish a loss of accuracy. Evaluate labeled samples before changing the model.

## Verification

With a valid local `bundle/` and the monitoring environment active, run `python -m unittest -q`. The test checks image validation, model identity, threshold decisions, warm-up, metrics and HTML rendering. Loki delivery is mocked.

## Shutdown

Run `docker compose down` before starting another configuration on the same ports. Local service data may be lost when containers are removed. Check `docker compose logs api` if startup fails. Run `Pop-Location` to return to the repository root.
