# 02 — Experiment Tracking & Model Registry (MLflow)

**Status**: Interface Specification (implementation pending).

This document defines the exact integration contract between [`01-dvc`](../01-dvc/README.md) (upstream data and pipeline versioning) and [`03-monitoring`](../03-monitoring/README.md) (downstream serving and observability). Until this module is implemented, `01-dvc` produces a schema-compatible `bundle/` that can be served directly by `03-monitoring`.

---

## 1. Upstream Contract (Outputs Produced by `01-dvc`)

Start from a clean Git commit of a populated DVC workspace (produced by `01-dvc/03-fit`, `01-dvc/04-local`, or `01-dvc/05-s3`) together with read access to its DVC remote URI.

### Required upstream files

| Artifact | Contract / Usage in MLflow |
| --- | --- |
| `raw.dvc` | DVC hash pointer identifying the exact dataset snapshot |
| `dvc.lock` | Locked dependency, parameter, and output hashes from the DVC pipeline |
| `raw/category.txt` | Product category name (single UTF-8 string, whitespace-trimmed) |
| `raw/` | Image splits: `train/good`, `validation/good` (>= 50 images), `test_public/good`, `test_public/bad` |
| `manifest.json` | Relative path to SHA-256 hash map of every file in `raw/`. Hashing the exact bytes of `manifest.json` with SHA-256 produces `data_id` |
| `params.yaml` | Hyperparameters (`shots`, `quantile`) |
| `detector.py`, `train.py` | Reference preprocessing, feature extraction, and scoring logic |
| `metrics.json`, `bundle/` | Baseline evaluation metrics (`good_flag_rate`, `bad_flag_rate`) and reference bundle for parity verification |

### Retrieving an upstream DVC snapshot (step by step)

Run each command inside a clean clone of the populated DVC workspace with the DVC virtual environment active:

1. Store the shared DVC remote URI in a shell variable:

```powershell
$url = Read-Host "DVC remote URI"
```

2. Configure the remote locally (keeps credentials and machine paths out of Git):

```powershell
dvc remote add --local -d upstream $url
```

3. Pull the tracked dataset snapshot and artifacts from the remote:

```powershell
dvc pull
```

4. Confirm that all local files match the committed `raw.dvc` and `dvc.lock` hashes:

```powershell
dvc status
```

5. Verify pipeline cache consistency without overwriting the snapshot:

```powershell
dvc repro
```

6. Inspect the baseline metrics recorded by DVC:

```powershell
dvc metrics show
```

Stop if the retrieved snapshot differs from the committed revision. Keep the source workspace unmodified and run each experiment configuration in an isolated working copy.

---

## 2. MLflow Implementation Scope

The `02-mlflow/` module should implement the following four components:

### A. Tracking server and environment

- Maintain a dedicated virtual environment with pinned `mlflow` dependencies (separate from `.venv-dvc` and `.venv-monitor`).
- Run a local MLflow tracking server on port `5000` backed by a persistent SQLite metadata store and local artifact directory.
- Read `MLFLOW_TRACKING_URI` from the environment and organize experiments by product category (for example, `mvtec-<category>`).

### B. Experiment runner

- Provide a CLI command accepting the DVC workspace path, `shots`, and `quantile`.
- Log the following metadata on every run:
  - **Tags**: source Git SHA, `raw.dvc` hash, `category`, `data_id`, dependency versions.
  - **Parameters**: actual `shots`, `quantile`.
  - **Metrics**: calibrated `threshold`, sample counts per split, fit duration (seconds), validation score summary statistics.
  - **Artifacts**: `manifest.json`, `dvc.lock`, `params.yaml`, `detector.py`, and the exported candidate `bundle/`.
- Mark failed runs with status `FAILED` and block model registration on failure.

### C. Candidate comparison and evaluation discipline

- Sweep `shots` across `1`, `4`, and `8` (where available in `train/good`) at a fixed `quantile = 0.95`.
- Separate candidate selection from public test evaluation: select the candidate using normal validation score stability and fit latency **before** evaluating on `test_public/`.
- For the selected run only, compute and log `good_flag_rate` (false positive rate) and `bad_flag_rate` (recall), record the selection rationale, and tag the run with `final=true`.

### D. Model Registry and bundle export

- Package the detector as an MLflow `pyfunc` model accepting a DataFrame column named `image` containing base64-encoded PNG bytes and returning `brightness`, `score`, and `flagged`.
- Register one Registered Model per product category. Assign alias `candidate` on registration and promote to `champion` after verification. Retain previous versions for rollback.
- Provide an exporter CLI that:
  1. Resolves a model alias (for example, `champion`) to its concrete registered version and MLflow `run_id`.
  2. Downloads the run's bundle artifacts into a fresh output directory.
  3. Writes the actual MLflow `run_id` into the exported `bundle/model.json` (replacing the `"local"` placeholder from DVC).
  4. Validates the exported bundle against the [Bundle Schema](#3-downstream-contract-inputs-required-by-03-monitoring) below.
  5. Writes export provenance metadata (model URI, version, source Git SHA, and file SHA-256 checksums) alongside the bundle.
- Never store raw image datasets or AWS credentials inside MLflow tracking metadata.

---

## 3. Downstream Contract (Inputs Required by `03-monitoring`)

`03-monitoring` mounts or loads a single directory (`bundle/`) containing two files that must strictly conform to the schema below.

### Bundle Schema

| File | Required Format and Constraints |
| --- | --- |
| `bundle/model.json` | UTF-8 JSON object containing: `schema` (integer `1`), `category` (non-empty string), `data_id` (64-char SHA-256 hex string of `manifest.json`), `run_id` (non-empty string — `"local"` for DVC, actual MLflow run ID for exported models), `shots` (positive integer), `quantile` (float in `(0, 1)`), `threshold` (finite float in `[0, 1]`), and `center` (array of exactly 256 finite floats in `[0, 1]`). |
| `bundle/reference.csv` | UTF-8 CSV with header `brightness,score` and at least `50` finite numeric rows computed from `validation/good` images using the exact same category and model weights. |

### Preprocessing and Scoring Contract

Both MLflow `pyfunc` inference and `03-monitoring` (`detector.py`) must implement identical preprocessing and scoring:

1. Convert the input image to 8-bit grayscale (`PIL.Image.convert("L")`).
2. Resize to `16 x 16` using bilinear resampling (`Image.Resampling.BILINEAR`).
3. Flatten in row-major order to a length-256 float vector and normalize to `[0, 1]` by dividing by `255.0`.
4. Compute `brightness = float(x.mean())`.
5. Compute `score = float(np.mean(np.abs(x - center)))`.
6. Compute `flagged = score > threshold` (strict greater-than).

---

## 4. Acceptance Criteria

Verify all five checks before promoting the MLflow integration:

1. **Persistence & Reproducibility**: Restart the MLflow tracking server, retrieve a logged run, and reproduce its exact metrics from a clean DVC workspace.
2. **Inference Parity**: Compare MLflow `pyfunc` predictions against `POST /predict` on the same images; require absolute score differences `<= 1e-6` and identical `flagged` outputs.
3. **Decoupled Serving**: Confirm `GET /health` in `03-monitoring` returns the promoted MLflow `run_id`, and verify serving continues normally with the MLflow tracking server stopped.
4. **Validation & Observability**: Confirm invalid schemas and missing `reference.csv` files are rejected at startup; submit 50 valid images, retrieve `GET /report`, and query the corresponding prediction logs in Loki by `run_id`.
5. **Rollback**: Re-assign the `champion` alias to the previous model version, re-export `bundle/`, restart the monitoring API, and confirm `GET /health` reports the restored `run_id`.
