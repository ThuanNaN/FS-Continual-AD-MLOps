# 02 — Experiment Tracking & Model Registry (MLflow)

[Data versioning](../01-dvc/README.md) provides the images and DVC pointer. This module records experiments, packages a PyFunc model, and exports the registered champion for [serving and monitoring](../03-monitoring/README.md).

![MLflow module pipeline and notebook workflow](assets/pipeline.png)

## Integrated Setup

Complete the [installation](../README.md#installation) and activate the Python 3.12 environment. Run these commands from the repository root.

```bash
python pipeline.py data
python pipeline.py train
python pipeline.py ui
```

Skip the first command if the snapshot is ready. Training stops if DVC detects unrecorded changes. The integrated workflow reads `01-dvc/workspace/data/raw/` and [training parameters](../01-dvc/05-s3/params.yaml). It stores tracking metadata in `runtime/tracking.db` and artifacts in `runtime/mlruns/`.

## Verify a Model Version

1. Open [MLflow](http://127.0.0.1:5000) and select the **mvtec-demo** experiment. For real data, replace `demo` with the category name.
2. Inspect the **4-shot** training run. Compare `raw_dvc_hash` with the DVC pointer and review `git_sha`, `data_id`, `threshold`, and `n_validation`. The training code removes duplicate images across splits, giving validation images priority.
3. Open **package-and-check**. The PyFunc model receives an `image_base64` column. Its brightness, score, and label must agree with the shared detector on four validation images. Check that `parity_images` equals 4.
4. Under **Models**, inspect the **champion** alias for **local-ad-demo**. The local workflow selects the newly verified version. The notebooks in `04-lifecycle` cover quality comparisons and rollback.
5. Compare `training_run`, `evidence_run`, `dvc_hash`, and `version` in `runtime/outputs/deployment/deployment.json` with the corresponding runs and registry entry. Run `python pipeline.py test` in a separate terminal to verify the export.

## Experiment Lineage

| Run data | Fields and artifacts |
| --- | --- |
| Source | `git_sha`, `source_dirty`, `raw_dvc_hash`, `data_id`, category, and dependency versions |
| Configuration | `shots`, `quantile`, and `params.yaml` |
| Validation | Threshold, sample counts, score statistics, and fit duration |
| Reproduction | `manifest.json`, `raw.dvc`, `selected_images.json`, `splits.json`, detector source, and requirements |
| Model | Candidate bundle, PyFunc signature, and registered version |

The PyFunc signature uses `image_base64` as input and returns `brightness`, `score`, and `is_anomaly`. FastAPI accepts raw image bytes and returns the decision as a Boolean `flagged` field.

## Deployment Contract

The API loads `runtime/outputs/deployment/bundle/` at startup. The exported model includes `model_version`, which the API returns alongside the training run and dataset identifiers.

### Bundle Schema

| File | Required Format and Constraints |
| --- | --- |
| `bundle/model.json` | UTF-8 JSON object containing: `schema` (integer `1`), `category` (non-empty string), `data_id` (64-char SHA-256 hex string of `manifest.json`), `run_id` (non-empty string — `"local"` for DVC, actual MLflow run ID for exported models), `shots` (positive integer), `quantile` (float in `(0, 1)`), `threshold` (finite float in `[0, 1]`), and `center` (array of exactly 256 finite floats in `[0, 1]`). |
| `bundle/reference.csv` | UTF-8 CSV with header `brightness,score` and at least `50` finite numeric rows computed from `validation/good` images using the exact same category and model weights. |

### Preprocessing and Scoring Contract

MLflow packages [the shared detector](../shared/detector.py) so the API and PyFunc model use the same scoring steps:

1. Convert the input image to 8-bit grayscale (`PIL.Image.convert("L")`).
2. Resize to `16 x 16` using bilinear resampling (`Image.Resampling.BILINEAR`).
3. Flatten in row-major order to a length-256 float vector and normalize to `[0, 1]` by dividing by `255.0`.
4. Compute `brightness = float(x.mean())`.
5. Compute `score = float(np.mean(np.abs(x - center)))`.
6. Compute `flagged = score > threshold` (strict greater-than).

## Notebook Workflow

Clone the full repository so the notebooks can import `shared/detector.py`. Install `02-mlflow/requirements.txt` in the notebook environment. You can skip the integrated setup above.

The standalone notebooks use their own `02-mlflow/data/raw/` snapshot and tracking server. Stop the integrated UI with Ctrl+C before starting the notebook server on port 5000.

[Part 2 — Experiment management](01-tracking/README.md) covers local setup, tracking, comparison, final evaluation and replay. Use the same Python 3.12 kernel throughout. Follow the folders in order, starting with notebook 01 in each folder.

| Folder | Notebooks in execution order | Workflow |
| --- | --- | --- |
| `01-tracking` | [01 Experiment Tracking](01-tracking/01-experiment-tracking.ipynb) → [02 Experiment Comparison](01-tracking/02-experiment-comparison.ipynb) | Generate the demo snapshot and select a detector on validation data. |
| `02-models` | [01 MLflow Models](02-models/01-mlflow-models.ipynb) | Package the selected detector and verify its predictions. |
| `03-registry` | [01 Model Registry](03-registry/01-model-registry.ipynb) | Register the verified model on port 5000 and trace its training run. |
| `04-lifecycle` | [01 Data Drift and Retraining](04-lifecycle/01-data-drift-and-retraining.ipynb) → [02 Model Promotion and Rollback](04-lifecycle/02-model-promotion-and-rollback.ipynb) | Simulate drift, compare versions, rehearse rollback and export the bundle. |
| `05-collaboration` | [01 Tracking Server](05-collaboration/01-tracking-server.ipynb) → [02 Multi-client Tracking](05-collaboration/02-multi-client-tracking.ipynb) → [03 Collaborative Registry](05-collaboration/03-collaborative-registry.ipynb) | Track runs and review models on the shared server on port 5001. |

Use a fresh clone on a working branch. Keep Git history available and configure your Git identity. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) on PATH for the isolated package checks. The first notebook in `04-lifecycle` changes the demo data from V1 to V2 and asks you to commit the new DVC pointer locally. Keep this exercise commit on your working branch.

Before starting `05-collaboration`, start Docker with Compose available. From `02-mlflow/05-collaboration`, run the following commands once for a new checkout. The example credentials are for local practice only.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d
docker compose ps
```

Wait for the tracking server to respond at [port 5001](http://127.0.0.1:5001). Saved notebook outputs illustrate a previous execution. Your run IDs and timings will differ.

### Candidate Evaluation

Compare one, four, and eight shots where the training split permits. Hold the quantile at 0.95 and select a candidate using validation score stability and fit latency. Reserve the public test split for final evaluation. Record the false positive rate (`good_flag_rate`) and recall (`bad_flag_rate`) with the selection rationale.

### Restore a Standalone DVC Snapshot

The standalone [DVC exercises](../01-dvc/README.md#progressive-stages) track `raw.dvc`, `dvc.lock`, and `params.yaml` in Git. To recover a baseline for comparison, activate the DVC environment and run the following commands in a clean clone of the exercise workspace.

```powershell
$url = Read-Host "DVC remote URI"
dvc remote add --local -d upstream $url
dvc pull
dvc status
```

Confirm that DVC reports a clean snapshot. Compare the recovered manifest, metrics, and bundle with the corresponding run artifacts. The standalone workspace uses `raw/`, while the notebook workspace uses `data/raw/`. Keep both separate from the integrated workspace.
