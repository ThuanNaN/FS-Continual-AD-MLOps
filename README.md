# FS-Continual-AD-MLOps

An end-to-end MLOps pipeline for visual anomaly detection on [MVTec AD 2](https://www.mvtec.com/company/research/datasets/mvtec-ad-2). The project separates data versioning, experiment tracking and model registry, and production observability into three modular stages:

```text
01-dvc (Data & Artifact Versioning)
        │
        ├──▶ 02-mlflow (Tracking, Registry & Export Contract)
        │             │
        ▼             ▼
03-monitoring (FastAPI, Prometheus, Grafana, Loki & Evidently AI)
```

- **Data & Pipeline Versioning (`01-dvc`)**: Tracks MVTec AD 2 category snapshots, training parameters, SHA-256 data manifests, metrics, and exported model bundles with Git, DVC, local storage, and Amazon S3.
- **Experiment Tracking & Model Registry (`02-mlflow`)**: Interface specification defining the upstream DVC input contract, MLflow tracking/registry workflow, and downstream serving bundle contract.
- **Serving & Monitoring (`03-monitoring`)**: Serves one product category per FastAPI process and observes service health, latency, prediction scores, structured logs, and distribution drift via Prometheus, Grafana, Loki, and Evidently AI.

> **Baseline Model Scope**: The included CPU detector computes a grayscale 16x16 prototype from a few normal training images and flags test images whose mean absolute deviation exceeds a validation quantile threshold. It serves as a deterministic, lightweight baseline for full MLOps pipeline integration without requiring GPU hardware.

Because `01-dvc` exports a schema-compliant `bundle/` directly, `03-monitoring` can run immediately against DVC outputs without waiting for an MLflow server, S3 bucket, or dataset download.

---

## Repository Structure

| Component | Directory | Description |
| --- | --- | --- |
| Data Versioning | [`01-dvc/`](01-dvc/README.md) | Five progressive DVC stages from Git/DVC fundamentals to S3-backed automated pipelines |
| Tracking & Registry | [`02-mlflow/`](02-mlflow/README.md) | Upstream/downstream contracts and implementation specification for MLflow integration |
| Serving & Monitoring | [`03-monitoring/`](03-monitoring/README.md) | Five progressive monitoring stages from FastAPI serving to Prometheus, Grafana, Loki, and Evidently AI drift reports |

### Progressive Stage Overview

Each numbered subdirectory is self-contained and incrementally adds one layer of the pipeline:

| Stage | Data Versioning (`01-dvc`) | Serving & Monitoring (`03-monitoring`) |
| --- | --- | --- |
| 01 | [Git and DVC synchronization](01-dvc/01-git/README.md) | [Inference API with FastAPI](03-monitoring/01-api/README.md) |
| 02 | [MVTec AD 2 dataset snapshots](01-dvc/02-data/README.md) | [Prometheus metrics collection](03-monitoring/02-metrics/README.md) |
| 03 | [Reproducible DVC pipeline](01-dvc/03-fit/README.md) | [Grafana service dashboards](03-monitoring/03-dashboard/README.md) |
| 04 | [Local filesystem remote storage](01-dvc/04-local/README.md) | [Structured prediction logs with Loki](03-monitoring/04-logs/README.md) |
| 05 | [Amazon S3 remote and automation](01-dvc/05-s3/README.md) | [KS drift gauges and Evidently AI reports](03-monitoring/05-drift/README.md) |

---

## Prerequisites

- **Python 3.12**
- **Git 2.23+** (with `user.name` and `user.email` configured for commits)
- **PowerShell** (Windows PowerShell 5.1 or PowerShell 7+)
- **Docker & Docker Compose v2** with Linux containers (required for `03-monitoring/02-metrics` through `03-monitoring/05-drift`)

---

## Installation

Run each command below sequentially from the parent directory where you want to store the repository.

### 1. Clone the repository

```powershell
git clone https://github.com/ThuanNaN/FS-Continual-AD-MLOps.git
```

### 2. Enter the repository root

```powershell
Set-Location FS-Continual-AD-MLOps
```

### 3. Create the DVC virtual environment

```powershell
python -m venv .venv-dvc
```

### 4. Install DVC pipeline dependencies

```powershell
./.venv-dvc/Scripts/python.exe -m pip install -r 01-dvc/requirements.txt
```

### 5. Create the monitoring virtual environment

```powershell
python -m venv .venv-monitor
```

### 6. Install monitoring service dependencies

```powershell
./.venv-monitor/Scripts/python.exe -m pip install -r 03-monitoring/05-drift/requirements.txt
```

---

## End-to-End Quick Start

This walkthrough executes the complete DVC pipeline in an isolated temporary workspace (using deterministic synthetic images) and serves the resulting bundle directly through the drift-enabled FastAPI service. To use real MVTec AD 2 data, replace `demo` with the path to a single category folder (for example, `D:\mvtecad2\can`).

### Part A: Generate a versioned bundle with DVC

1. Activate the DVC environment from the repository root:

```powershell
./.venv-dvc/Scripts/Activate.ps1
```

2. Create a clean workspace path outside the Git repository:

```powershell
$workspace = Join-Path $env:TEMP ("mvtec-" + [guid]::NewGuid())
```

3. Copy the complete DVC pipeline template into the workspace:

```powershell
Copy-Item ./01-dvc/05-s3 $workspace -Recurse
```

4. Switch into the workspace directory:

```powershell
Push-Location $workspace
```

5. Run the automated pipeline to prepare data, track `raw/`, fit the model, and export `bundle/`:

```powershell
./run.ps1 -Source demo
```

6. Inspect the computed evaluation metrics:

```powershell
Get-Content metrics.json
```

7. Return to the repository root:

```powershell
Pop-Location
```

8. Deactivate the DVC environment:

```powershell
deactivate
```

### Part B: Start the inference and drift API

1. Activate the monitoring environment:

```powershell
./.venv-monitor/Scripts/Activate.ps1
```

2. Point the service to the bundle exported by DVC:

```powershell
$env:BUNDLE = "$workspace/bundle"
```

3. Enter the full monitoring service directory:

```powershell
Set-Location ./03-monitoring/05-drift
```

4. Run the integration test suite against the bundle:

```powershell
python -m unittest -q
```

5. Start the FastAPI server (when running without Docker Compose, failed Loki log deliveries are safely counted in `ad_log_errors_total`):

```powershell
python -m uvicorn app:app --port 8000
```

### Part C: Send traffic and export an Evidently AI drift report

Open a **second PowerShell terminal** at the repository root and run each step:

1. Verify service health and loaded model identity:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

2. Send 60 brightness-shifted images to trigger distribution drift:

```powershell
./.venv-monitor/Scripts/python.exe ./03-monitoring/05-drift/send.py --count 60 --factor 1.8
```

3. Download the generated Evidently AI HTML drift report:

```powershell
curl.exe -f http://127.0.0.1:8000/report -o drift.html
```

4. Stop Uvicorn with `Ctrl+C` in the first terminal before launching the full Docker Compose stack (Prometheus, Grafana, Loki, and FastAPI) described in [`03-monitoring/05-drift/README.md`](03-monitoring/05-drift/README.md).

---

## Security & Operational Notes

- Keep raw datasets, AWS credentials, `.env` files, and runtime artifacts outside Git (see [`.gitignore`](.gitignore)).
- Never hardcode AWS keys inside tracked scripts or DVC configuration files; always use `--local` DVC remotes and AWS profiles or environment variables.
- All Docker Compose ports bind strictly to `127.0.0.1` for local operation.
