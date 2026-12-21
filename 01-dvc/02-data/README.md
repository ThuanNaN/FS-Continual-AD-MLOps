# Stage 02: MVTec AD 2 Dataset Snapshots

Ingest a bounded subset of one MVTec AD 2 product category (or a deterministic synthetic fixture) and version the `raw/` directory with DVC without mutating the original source data.

## Prerequisites

- Complete the [DVC environment installation](../../README.md#installation).
- Configure a Git author (`user.name` and `user.email`).
- If using real MVTec AD 2 data, ensure the category directory contains:
  - `train/good`
  - `validation/good` (at least 50 normal images)
  - `test_public/good`
  - `test_public/bad`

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
Copy-Item ./01-dvc/02-data $workspace -Recurse
```

4. Enter the workspace directory:

```powershell
Push-Location $workspace
```

5. Initialize a new Git repository:

```powershell
git init
```

6. Initialize DVC inside the repository:

```powershell
dvc init
```

---

## Step 2: Import and Version a Dataset Snapshot

1. Generate a deterministic synthetic snapshot of 64 images per split (or replace `demo` with a real category path such as `D:\mvtecad2\can`):

```powershell
python prepare.py demo --limit 64
```

2. Add the `raw/` directory to DVC tracking:

```powershell
dvc add raw
```

3. Inspect the generated `raw.dvc` metadata pointer:

```powershell
Get-Content raw.dvc
```

4. Stage all Git-tracked files (`raw.dvc`, `.gitignore`, and scripts):

```powershell
git add .
```

5. Verify that Git tracks `raw.dvc` and ignore rules rather than raw image binaries:

```powershell
git status --short
```

6. Commit the versioned snapshot metadata:

```powershell
git commit -m "Track image snapshot"
```

> **Snapshot Behavior**: `prepare.py` copies up to `--limit` images per split in deterministic sorted path order, writes the category identifier to `raw/category.txt`, and refuses to overwrite an existing `raw/` directory. Create a fresh workspace to switch data sources.

---

## Cleanup

Return to the repository root:

```powershell
Pop-Location
```
