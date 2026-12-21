# 01 — Data & Pipeline Versioning (DVC)

This module implements reproducible data management, model fitting, and artifact storage for [MVTec AD 2](https://www.mvtec.com/company/research/datasets/mvtec-ad-2) using Git and DVC.

## Progressive Stages

Each directory is self-contained and builds on the previous stage:

| Stage | Directory | Capability Added |
| --- | --- | --- |
| 1 | [`01-git/`](01-git/README.md) | Git metadata pointers (`.dvc`) and local DVC cache checkout |
| 2 | [`02-data/`](02-data/README.md) | Bounded MVTec AD 2 category snapshot ingestion (`prepare.py`) |
| 3 | [`03-fit/`](03-fit/README.md) | Parameterized `dvc.yaml` pipeline, SHA-256 manifests, metrics, and serving bundle export |
| 4 | [`04-local/`](04-local/README.md) | Local filesystem DVC remote push, pull, and clean-clone reproduction |
| 5 | [`05-s3/`](05-s3/README.md) | Amazon S3 remote storage and automated execution (`run.ps1`) |

## Prerequisites

Install the shared DVC virtual environment from the repository root before running any stage:

1. Create the virtual environment:

```powershell
python -m venv .venv-dvc
```

2. Install the pinned dependencies:

```powershell
./.venv-dvc/Scripts/python.exe -m pip install -r 01-dvc/requirements.txt
```

## Outputs for Downstream Stages

Running `03-fit`, `04-local`, or `05-s3` produces the following versioned artifacts consumed by [`02-mlflow`](../02-mlflow/README.md) and [`03-monitoring`](../03-monitoring/README.md):

| Artifact | Purpose |
| --- | --- |
| `raw.dvc` | DVC hash pointer for the input image snapshot |
| `dvc.lock` | Locked dependency, parameter, and output hashes for reproducibility |
| `manifest.json` | File-level SHA-256 manifest of `raw/` (hashed to produce `data_id`) |
| `metrics.json` | Public test evaluation rates (`good_flag_rate`, `bad_flag_rate`) |
| `bundle/model.json` | Schema v1 detector weights, threshold, parameters, and identity metadata |
| `bundle/reference.csv` | Normal validation `brightness,score` baseline for drift monitoring |
