# Stage 04: Local Filesystem Remote Storage

Publish versioned datasets and model bundles to a local filesystem DVC remote and verify full artifact recovery from a clean Git clone.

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
Copy-Item ./01-dvc/04-local $workspace -Recurse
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

## Step 2: Prepare Snapshot and Run Pipeline

1. Prepare the dataset snapshot (replace `demo` with an MVTec AD 2 category path if desired):

```powershell
python prepare.py demo --limit 64
```

2. Track `raw/` with DVC:

```powershell
dvc add raw
```

3. Stage snapshot files:

```powershell
git add .
```

4. Commit the snapshot metadata:

```powershell
git commit -m "Track image snapshot"
```

5. Run the DVC pipeline:

```powershell
dvc repro
```

6. Inspect the metrics:

```powershell
dvc metrics show
```

7. Stage the pipeline lockfile and metrics:

```powershell
git add .
```

8. Commit the pipeline results:

```powershell
git commit -m "Record detector configuration and metrics"
```

---

## Step 3: Push Artifacts to a Local Filesystem Remote

Use an absolute directory path accessible to both the source workspace and peer clone. Using `--local` keeps machine-specific storage paths out of Git (written to `.dvc/config.local`).

1. Define the local remote storage path:

```powershell
$storage = "$workspace-store"
```

2. Register the local filesystem remote as default:

```powershell
dvc remote add --local -d disk $storage
```

3. Push cached data and model artifacts to the remote:

```powershell
dvc push -r disk
```

4. Confirm that all local artifacts are synchronized with the remote:

```powershell
dvc status -c -r disk
```

---

## Step 4: Recover Artifacts in a Clean Clone

1. Clone the workspace into a fresh peer directory:

```powershell
git clone $workspace "$workspace-peer"
```

2. Switch into the peer clone:

```powershell
Push-Location "$workspace-peer"
```

3. Point the peer clone to the same filesystem remote:

```powershell
dvc remote add --local -d disk $storage
```

4. Pull all DVC-tracked data and bundles from the remote:

```powershell
dvc pull -r disk
```

5. Run `dvc repro` to confirm DVC recognizes the pulled artifacts without refitting:

```powershell
dvc repro
```

6. Verify that the recovered metrics match the original workspace:

```powershell
dvc metrics show
```

7. Return from the peer clone to the source workspace:

```powershell
Pop-Location
```

---

## Cleanup

Return to the repository root:

```powershell
Pop-Location
```
