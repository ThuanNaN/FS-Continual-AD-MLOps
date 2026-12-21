# FS-Continual-AD-MLOps

A CPU-based anomaly detection pipeline for [MVTec AD 2](https://www.mvtec.com/company/research/datasets/mvtec-ad-2). DVC tracks image snapshots and model artifacts. FastAPI serves one product category per process. Prometheus, Grafana, Loki and Evidently expose service behavior and changes in the input distribution.

The detector averages a small set of normal images into a grayscale prototype. It flags images whose mean absolute deviation exceeds a threshold calibrated on normal validation images. This repository implements a baseline for pipeline integration. It does not implement continual adapter updates or a DINOv2 backbone.

## Components

| Directory | Role |
| --- | --- |
| [DVC](01-dvc/05-s3/README.md) | Prepare data, fit the detector and publish versioned artifacts locally or to S3 |
| [MLflow](02-mlflow/README.md) | Proposed tracking, registry and export contract. Implementation pending |
| [Monitoring](03-monitoring/05-drift/README.md) | Serve a bundle, collect metrics and logs, and generate drift reports |

The DVC output can go directly to the API. No MLflow server, S3 account or dataset download is required for a local run.

## Installation

Use Python 3.12, Git and PowerShell 7. Docker Compose v2 with Linux containers is required for the full monitoring stack. Run commands from the repository root unless a component specifies otherwise.

```powershell
git clone --branch workshop/module07 https://github.com/ThuanNaN/FS-Continual-AD-MLOps.git
Set-Location FS-Continual-AD-MLOps
$repo = (Get-Location).Path
python -m venv .venv-dvc
./.venv-dvc/Scripts/python.exe -m pip install -r 01-dvc/requirements.txt
python -m venv .venv-monitor
./.venv-monitor/Scripts/python.exe -m pip install -r 03-monitoring/05-drift/requirements.txt
```

## Quick start

Create an independent Git and DVC workspace outside the source tree. Keep its path for subsequent runs. To use real images, replace `demo` with the path to one [category directory](01-dvc/02-data/README.md).

```powershell
./.venv-dvc/Scripts/Activate.ps1
$workspace = Join-Path $env:TEMP ("mvtec-" + [guid]::NewGuid())
Copy-Item ./01-dvc/05-s3 $workspace -Recurse
Push-Location $workspace
./run.ps1 -Source demo
Get-Content metrics.json
Pop-Location
deactivate
```

Run the API against the generated bundle. The API-only configuration counts failed log deliveries when Loki is unavailable.

```powershell
./.venv-monitor/Scripts/Activate.ps1
$env:BUNDLE = "$workspace/bundle"
Set-Location ./03-monitoring/05-drift
python -m unittest -q
python -m uvicorn app:app --port 8000
```

In a second PowerShell terminal at the repository root, send synthetic traffic and export an HTML report.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
./.venv-monitor/Scripts/python.exe ./03-monitoring/05-drift/send.py --count 60 --factor 1.8
curl.exe -f http://127.0.0.1:8000/report -o drift.html
```

Stop Uvicorn with Ctrl+C before starting [Docker Compose](03-monitoring/05-drift/README.md). For real traffic, pass `--source` with a directory of images from the same category. Synthetic results only verify the integration.

## Available configurations

Each directory is self-contained. Choose the smallest configuration that meets your requirements.

| Data management | Service operations |
| --- | --- |
| [Git and DVC synchronization](01-dvc/01-git/README.md) | [Inference API](03-monitoring/01-api/README.md) |
| [Dataset snapshots](01-dvc/02-data/README.md) | [Prometheus metrics](03-monitoring/02-metrics/README.md) |
| [Reproducible fitting](01-dvc/03-fit/README.md) | [Grafana dashboards](03-monitoring/03-dashboard/README.md) |
| [Filesystem remote](01-dvc/04-local/README.md) | [Loki logs](03-monitoring/04-logs/README.md) |
| [S3 and automation](01-dvc/05-s3/README.md) | [Drift detection](03-monitoring/05-drift/README.md) |

Keep image data, credentials and runtime artifacts outside Git. The Compose services bind to localhost and are intended for local use.
