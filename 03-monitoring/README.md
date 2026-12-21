# 03 — Model Serving & Observability (Monitoring)

This module serves a versioned anomaly detection bundle (`bundle/`) behind FastAPI and layers production observability across five progressive stages using Prometheus, Grafana, Loki, and Evidently AI.

## Progressive Stages

Each directory is self-contained and incrementally adds one observability capability:

| Stage | Directory | Services Included | Capability Added |
| --- | --- | --- | --- |
| 1 | [`01-api/`](01-api/README.md) | FastAPI (local Uvicorn) | `/health` and `/predict` endpoints with bundle schema validation |
| 2 | [`02-metrics/`](02-metrics/README.md) | FastAPI + Prometheus | `/metrics/` exposition for request rate, latency histograms, and score histograms |
| 3 | [`03-dashboard/`](03-dashboard/README.md) | FastAPI + Prometheus + Grafana | Provisioned Grafana datasource and service dashboard |
| 4 | [`04-logs/`](04-logs/README.md) | FastAPI + Prometheus + Grafana + Loki | Structured JSON prediction logs shipped to Loki with failure counter |
| 5 | [`05-drift/`](05-drift/README.md) | Full stack + SciPy + Evidently AI | Rolling 50-request KS drift gauges (`ad_drift`) and HTML `/report` endpoint |

## Service Endpoints & Local Ports

All Docker Compose bindings are restricted to `127.0.0.1`:

| Service | Local URL | Purpose |
| --- | --- | --- |
| Inference API | `http://127.0.0.1:8000` | `/health`, `/predict`, `/metrics/`, `/report`, `/docs` |
| Prometheus | `http://127.0.0.1:9090` | Metric scraping, target status, and PromQL queries |
| Grafana | `http://127.0.0.1:3000` | Provisioned dashboard (`/d/mvtec`) and LogQL Explore |
| Loki | `http://127.0.0.1:3100` | Structured log aggregation (`/ready`) |

## Prerequisites

- Complete the [monitoring virtual environment installation](../README.md#installation).
- Start Docker Desktop (or Docker Engine) with Linux containers for stages `02-metrics` through `05-drift`.
- Prepare a schema-compliant `bundle/` directory either from [`01-dvc`](../01-dvc/05-s3/README.md), [`02-mlflow`](../02-mlflow/README.md#bundle-schema), or by running `python demo.py` inside the chosen stage directory.
