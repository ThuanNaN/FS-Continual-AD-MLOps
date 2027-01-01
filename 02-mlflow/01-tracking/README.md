# Experiment management

Run the commands below in PowerShell. Both notebooks use the same Python modules as the CLI.

![Experiment tracking, comparison, selection, and replay](assets/pipeline.png)

## 2.1 Start the tracking server

From the repository root, create the environment with Python 3.12. Use a full clone so DVC can track `../shared/detector.py` from `02-mlflow/`. Skip this step if the notebook environment already has the dependencies below.

```powershell
python -m venv .venv-mlflow
.\.venv-mlflow\Scripts\python.exe -m pip install -r 02-mlflow/requirements.txt
```

If `python pipeline.py ui` is running, stop it first. It uses port 5000 with a different tracking database. Open two terminals at the repository root. Run these commands in both.

```powershell
.\.venv-mlflow\Scripts\Activate.ps1
Set-Location 02-mlflow
$env:PYTHONUTF8 = "1"
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
```

In **Terminal 1**, start the server and leave it running.

```powershell
New-Item -ItemType Directory -Force .mlflow/artifacts | Out-Null
mlflow server --host 127.0.0.1 --port 5000 --workers 1 --backend-store-uri sqlite:///.mlflow/mlflow.db --artifacts-destination ./.mlflow/artifacts
```

Open the [Tracking UI](http://127.0.0.1:5000). SQLite stores run metadata. The server writes files to `.mlflow/artifacts/`. If you change the URL, set `MLFLOW_TRACKING_URI` in the notebook kernel before connecting.

In **Terminal 2**, check the DVC snapshot with `dvc status data/raw.dvc`. If `data/raw/` is missing, run `dvc pull data/raw.dvc` with your configured remote. For the synthetic demo without a remote, run `python -m src.prepare demo` only when `data/raw/` is absent. Verify the snapshot before training.

## 2.2 Track a training run

In VS Code, select the Python interpreter from `.venv-mlflow` as the kernel. Run [01 Experiment Tracking](01-experiment-tracking.ipynb) and open `tracking-demo` in the UI.

Run the full pipeline in Terminal 2.

```powershell
dvc repro
dvc metrics show
dvc repro
```

When DVC executes `fit`, [train.py](../src/train.py) creates a run in the category experiment (`mvtec-demo` for synthetic data). DVC updates `outputs/bundle/`, `outputs/manifest.json`, `outputs/metrics.json`, and `dvc.lock`. Fit timing is logged separately in MLflow. If DVC skips the unchanged stage, no new run appears. Use `dvc repro --force --no-run-cache fit` to force execution.

To try one configuration without overwriting DVC outputs, run `python -m src.train --workspace . --shots 4 --quantile 0.95`. Use `--shots 0` to inspect a failed run.

## 2.3 Compare candidates and evaluate the selected run

Run [02 Experiment Comparison](02-experiment-comparison.ipynb) or start a new sweep from the CLI.

```powershell
python -m src.compare --workspace .
```

1. Inspect `splits.json` and `selected_images.json`. The loader keeps one copy per image hash, prioritizing validation, training, normal test images, then anomalous test images. The raw snapshot stays intact.
2. Filter by `tags.sweep_id = '...'` using the printed ID. [compare.py](../src/compare.py) tests 1, 4, and 8 shots at a fixed quantile of 0.95.
3. Check `selection.csv`. Candidates qualify if their validation score standard deviation is within 5% of the minimum. The fastest median fit wins, with fewer shots as the tie-breaker. Timing covers image loading, feature extraction, and prototype construction over five measurements after one warm-up.
4. Open the run tagged `final=true`. Inspect `test_predictions.csv`, `good_flag_rate` (false positive rate), and `bad_flag_rate` (recall). Only this run receives test metrics.

## 2.4 Replay a run

The comparison notebook ends with a replay. To repeat it from the CLI, use the selected run ID and its experiment name.

```powershell
$runId = Read-Host "Selected Run ID"
mlflow run . --env-manager local --experiment-name mvtec-demo -P replay=$runId
```

On another machine, connect to the same server and restore the code, DVC snapshot, and dependencies first. Check `git_sha`, `source_dirty`, `raw_dvc_hash`, and `data_id`. If the source tree had uncommitted changes, inspect the logged source files.

[MLproject](../MLproject) runs training in the active environment. The new run records `replay_of` and receives `verified=true` when the snapshot, parameters, threshold, and validation statistics match. Replay excludes fit timing and skips test evaluation.

## Windows troubleshooting

If DVC cannot write to its system cache, set `$env:DVC_SITE_CACHE_DIR = "$env:TEMP/dvc-site"`. For long cache paths, run `dvc cache dir --local "$env:TEMP/dvc-mlflow"` in a fresh demo workspace before pulling data.
