# Grafana service dashboard

Provision Grafana with Prometheus metrics and a dashboard for the inference API.

## Setup

Install the [monitoring environment](../../README.md#installation) and start Docker with Linux containers. From the repository root, run the following in PowerShell. Use exactly one bundle source. Skip `demo.py` when reusing an existing bundle. Compose mounts the local bundle read-only.

```powershell
./.venv-monitor/Scripts/Activate.ps1
Push-Location ./03-monitoring/03-dashboard
python demo.py
# Alternative to demo.py for an existing export
# Copy-Item -Recurse "D:\exports\bundle" ./bundle
docker compose up -d --build
docker compose ps
```

The [bundle contract](../../02-mlflow/README.md#bundle-schema) defines the model and reference format. This service reads only model.json. Restart the API after replacing a bundle.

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

## Shutdown

Run `docker compose down` before starting another configuration on the same ports. Local service data may be lost when containers are removed. Check `docker compose logs api` if startup fails. Run `Pop-Location` to return to the repository root.
