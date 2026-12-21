# Stage 03: Reproducible Detector Pipeline

Define a parameterized DVC pipeline (`dvc.yaml` + `params.yaml`) that fits the baseline anomaly detector, records SHA-256 input manifests, tracks evaluation metrics, and exports a serving-ready `bundle/`.

## Prerequisites

- Complete the [DVC environment installation](../../README.md#installation).
- Configure a Git author (`user.name` and `user.email`).

---

## Step 1: Initialize an Isolated Workspace

Run each command from the repository root.

1. Activate the DVC virtual environment:

```powershell
./.venv-dvc/Scripts/Activate.ps1
```

2. Generate a unique temporary workspace path:

```powershell
$workspace = Join-Path $env:TEMP ("mvtec-" + [guid]::NewGuid())
```

3. Copy this stage into the workspace:

```powershell
Copy-Item ./01-dvc/03-fit $workspace -Recurse
```

4. Enter the workspace directory:

```powershell
Push-Location $workspace
```

5. Initialize Git:

```powershell
git init
```

6. Initialize DVC:

```powershell
dvc init
```

---

## Step 2: Prepare and Commit the Dataset Snapshot

1. Prepare a snapshot (replace `demo` with a real MVTec AD 2 category path such as `D:\mvtecad2\can` if available):

```powershell
python prepare.py demo --limit 64
```

2. Track `raw/` with DVC:

```powershell
dvc add raw
```

3. Inspect the generated pointer file:

```powershell
Get-Content raw.dvc
```

4. Stage files for Git:

```powershell
git add .
```

5. Verify staged files:

```powershell
git status --short
```

6. Commit the dataset snapshot:

```powershell
git commit -m "Track image snapshot"
```

---

## Step 3: Run and Track the DVC Pipeline

1. Execute the `fit` stage defined in `dvc.yaml`:

```powershell
dvc repro
```

2. Display the recorded evaluation metrics:

```powershell
dvc metrics show
```

3. Inspect the pipeline dependency graph:

```powershell
dvc dag
```

4. Stage the generated lockfile (`dvc.lock`) and metrics (`metrics.json`):

```powershell
git add .
```

5. Commit the baseline run:

```powershell
git commit -m "Record detector configuration and metrics"
```

---

## Step 4: Verify Caching and Parameter Changes

1. Re-run `dvc repro` without modifying inputs or parameters (DVC skips execution because all hashes match `dvc.lock`):

```powershell
dvc repro
```

2. Edit `params.yaml` (for example, change `shots: 4` to `shots: 8` or adjust `quantile: 0.95`), then check which stages are invalidated:

```powershell
dvc status
```

3. Re-execute only the invalidated stages:

```powershell
dvc repro
```

4. Compare the new metrics against the last committed run:

```powershell
dvc metrics diff
```

5. Review parameter changes against the last commit:

```powershell
dvc params diff
```

---

## Pipeline Outputs

| Output | Description |
| --- | --- |
| `bundle/model.json` | Grayscale prototype (`center`), calibrated `threshold`, hyperparameters, and dataset/run identifiers |
| `bundle/reference.csv` | Validation `brightness,score` distribution used by drift detection |
| `manifest.json` | Relative path to SHA-256 digest map for every file inside `raw/` |
| `metrics.json` | False positive rate (`good_flag_rate`) and recall (`bad_flag_rate`) on `test_public/` |
| `dvc.lock` | Locked input, parameter, and output hashes for exact reproduction |

See the [bundle schema](../../02-mlflow/README.md#bundle-schema) for the exact serving contract.

---

## Cleanup

Return to the repository root:

```powershell
Pop-Location
```
