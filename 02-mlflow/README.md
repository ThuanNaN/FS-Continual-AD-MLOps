# MLflow integration specification

**Status** — Proposed. This directory contains the interface specification only. The [DVC pipeline](../01-dvc/05-s3/README.md) already produces a bundle compatible with the [monitoring service](../03-monitoring/05-drift/README.md).

## Input requirements

Start from a clean Git revision of a populated DVC workspace. The source repository provides the pipeline code. The generated workspace contains the snapshot metadata and lockfile. Obtain the remote URI and read access from the artifact owner.

```powershell
# In a clean clone of the populated workspace with the DVC environment active
$url = Read-Host "DVC remote URI"
dvc remote add --local -d upstream $url
dvc pull
dvc status
dvc repro
dvc metrics show
```

Stop if the retrieved snapshot differs from the recorded revision. Preserve the original workspace and use a separate working copy per configuration.

| Input | Required use |
| --- | --- |
| `raw.dvc`, `dvc.lock` | Record the raw directory hash and resolved stage dependencies |
| `raw/category.txt`, `raw/` | Identify the category and separate training, calibration and public evaluation data |
| `manifest.json` | Map relative paths to content hashes. Hash the exact manifest bytes with SHA-256 to derive `data_id` |
| `params.yaml`, `detector.py`, `train.py` | Reproduce parameters, preprocessing and scoring |
| `metrics.json`, `bundle/` | Establish a baseline for comparison and export verification |

## Tracking and model selection

1. Pin MLflow in a separate environment. Configure a local tracking server on port 5000 with persistent SQLite metadata and artifact storage. Read `MLFLOW_TRACKING_URI` from the environment and group runs by category.
2. Provide a command accepting workspace path, `shots` and `quantile`. Record the source Git SHA, DVC hash, category, `data_id`, dependency versions, actual parameters, threshold, sample counts and fit duration. Attach the manifest, lockfile, parameter file and detector code. Mark failed executions as failed and prevent registration.
3. Compare 1, 4 and 8 shots where available at a fixed quantile of 0.95. Define selection criteria using normal validation score stability and runtime before inspecting test results. The current baseline computes public metrics during fitting. Separate evaluation from candidate fitting in the integration and reserve the public test split for the selected model.
4. Record `good_flag_rate` (false positive rate) and `bad_flag_rate` (recall) for the selected run. Store the selection rationale and tag the run `final=true`.

## Registry and export

Package the detector as a PyFunc model accepting a column named `image` containing base64-encoded PNG data. Return `brightness`, `score` and `flagged`. Register a model per category, assign `candidate` and promote to `champion` after validation. Retain the previous version for rollback.

The exporter must resolve an alias to a concrete version, download artifacts from the corresponding run, validate the bundle and write to a new directory. Replace the local run identifier only in the exported copy. Store the model URI, version, source revision and file checksums alongside the bundle. Keep credentials and image data out of tracking metadata.

## Bundle schema

| File | Contract |
| --- | --- |
| `bundle/model.json` | UTF-8 JSON object. Integer `schema` equal to 1, string `category`, SHA-256 hex `data_id`, string `run_id`, positive integer `shots`, `quantile` in (0, 1), finite `threshold` in [0, 1] and `center` containing 256 finite values in [0, 1] |
| `bundle/reference.csv` | Header `brightness,score` and at least 50 finite numeric pairs from normal validation images scored by the same category and model |

The DVC baseline uses `run_id="local"`. A registry export must use the actual MLflow run ID. Convert images to grayscale, resize to 16 by 16 with bilinear interpolation, flatten in row order and divide by 255. Brightness is the mean pixel value. Score is the mean absolute difference from the center. Flag only when `score > threshold`.

## Acceptance criteria

- Retrieve a run after restarting the tracking service and reproduce its configuration from a clean workspace.
- Compare PyFunc predictions with raw image requests to `POST /predict`. Require absolute score differences of at most 1e-6 and identical flags.
- Confirm that `GET /health` identifies the promoted run and that serving continues with the tracking server offline.
- Reject unsupported schemas and missing reference files. Submit 50 valid images, retrieve `GET /report` and locate events in Loki by run ID.
- Restore the previous champion, export it again and verify the restored identity after restarting the API.
