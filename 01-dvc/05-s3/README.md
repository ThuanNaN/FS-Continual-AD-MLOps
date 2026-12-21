# Stage 05: Amazon S3 Remote Storage and Pipeline Automation

Automate snapshot ingestion, DVC pipeline execution, and artifact publishing to either a local filesystem remote or Amazon S3.

## Prerequisites

- Complete the [DVC environment installation](../../README.md#installation).
- Configure a Git author (`user.name` and `user.email`).
- For S3 publishing: an AWS IAM user or role with read/write permissions to your target bucket prefix (`s3:ListBucket`, `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject`).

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
Copy-Item ./01-dvc/05-s3 $workspace -Recurse
```

4. Enter the workspace directory:

```powershell
Push-Location $workspace
```

---

## Step 2: Run the Automated Local Pipeline

`run.ps1` initializes Git and DVC if absent, prepares `raw/` on the first run, updates `raw.dvc`, executes `dvc repro`, prints metrics, and optionally pushes to a configured remote (`-PushTo`).

1. Run the pipeline with synthetic data (or replace `demo` with an MVTec AD 2 category directory such as `D:\mvtecad2\can`):

```powershell
./run.ps1 -Source demo -Limit 64
```

2. Stage the generated metadata, lockfile, and metrics:

```powershell
git add .
```

3. Commit the recorded snapshot and pipeline results:

```powershell
git commit -m "Record detector snapshot and baseline metrics"
```

> **Manual Execution Alternative**: To execute each stage individually instead of using `run.ps1`, follow the step-by-step commands in [Stage 03](../03-fit/README.md).

---

## Step 3A: Publish to Local Filesystem Storage (Offline Option)

Skip to Step 3B if publishing directly to Amazon S3.

1. Define a local storage directory:

```powershell
$storage = "$workspace-store"
```

2. Register the local remote:

```powershell
dvc remote add --local -d disk $storage
```

3. Push artifacts using `run.ps1`:

```powershell
./run.ps1 -PushTo disk
```

4. Verify synchronization with the local remote:

```powershell
dvc status -c -r disk
```

---

## Step 3B: Publish to Amazon S3

Never commit AWS access keys into Git or `.dvc/config`. Configure credentials via an AWS CLI profile or shell environment variables, and always use `dvc remote add --local`.

### Configure AWS credentials (choose one option)

- **Option 1 — Named AWS CLI profile (recommended)**:

```powershell
$env:AWS_PROFILE = "your-aws-profile"
```

- **Option 2 — Session environment variables**:

```powershell
$env:AWS_ACCESS_KEY_ID = "<YOUR_AWS_ACCESS_KEY_ID>"
```

```powershell
$env:AWS_SECRET_ACCESS_KEY = "<YOUR_AWS_SECRET_ACCESS_KEY>"
```

```powershell
$env:AWS_DEFAULT_REGION = "<YOUR_AWS_REGION>"
```

### Add the S3 remote and push

1. Set your target S3 URI (bucket and prefix):

```powershell
$uri = "s3://<your-bucket-name>/mvtec/<category>"
```

2. Add the S3 remote locally (stored in `.dvc/config.local`, ignored by Git):

```powershell
dvc remote add --local cloud $uri
```

3. Run the pipeline and push tracked artifacts to S3:

```powershell
./run.ps1 -PushTo cloud
```

4. Verify that the S3 remote is in sync with the local cache:

```powershell
dvc status -c -r cloud
```

5. Record the exact Git commit SHA to share with downstream MLflow or monitoring consumers:

```powershell
git rev-parse HEAD
```

---

## Step 4: Reproduce from S3 in a Clean Clone

Share the Git repository/commit SHA and S3 URI separately from AWS credentials.

1. Clone the workspace into a clean directory:

```powershell
git clone $workspace "$workspace-s3-peer"
```

2. Enter the cloned directory:

```powershell
Push-Location "$workspace-s3-peer"
```

3. Configure the local S3 remote with the same URI:

```powershell
dvc remote add --local cloud $uri
```

4. Pull all versioned datasets and model bundles from S3:

```powershell
dvc pull -r cloud
```

5. Verify pipeline status against the locked hashes:

```powershell
dvc status
```

6. Inspect the recovered metrics:

```powershell
dvc metrics show
```

7. Return to the original workspace:

```powershell
Pop-Location
```

---

## Pipeline Outputs

| Output | Description |
| --- | --- |
| `bundle/model.json` | Detector prototype, calibrated threshold, parameters, and source identifiers |
| `bundle/reference.csv` | Normal validation `brightness,score` pairs for drift monitoring |
| `manifest.json` | SHA-256 digest of every file in `raw/` |
| `metrics.json` | Public test `good_flag_rate` and `bad_flag_rate` |
| `dvc.lock` | Locked hashes for reproducible recovery |

See the [MLflow integration specification](../../02-mlflow/README.md) for the downstream handoff contract.

---

## Cleanup

Return to the repository root (keep `$workspace` available if proceeding directly to `03-monitoring`):

```powershell
Pop-Location
```
