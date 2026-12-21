# MVTec AD 2 dataset snapshots

Import a bounded subset of one product category without modifying the source files.

## Setup

Install the [DVC environment](../../README.md#installation). From the repository root, create a fresh workspace to isolate generated files and Git history. Configure a Git author before committing.

```powershell
./.venv-dvc/Scripts/Activate.ps1
$workspace = Join-Path $env:TEMP ("mvtec-" + [guid]::NewGuid())
Copy-Item ./01-dvc/02-data $workspace -Recurse
Push-Location $workspace
git init
dvc init
```

## Prepare a snapshot

Use `demo` for deterministic synthetic images or replace it with a category path such as `D:\mvtecad2\can`. The source must contain `train/good`, `validation/good`, `test_public/good` and `test_public/bad`. Supply at least 50 normal validation images and enough training images for the configured shot count.

```powershell
python prepare.py demo --limit 64
dvc add raw
Get-Content raw.dvc
git add .
git status --short
git commit -m "Track image snapshot"
```

The importer copies up to the specified limit per split in sorted path order. It records the category in `raw/category.txt` and refuses to overwrite `raw/`. Use a new workspace to change sources. Verify that Git tracks `raw.dvc` and the ignore rules while DVC stores the images.

Run `Pop-Location` to return to the source repository. Keep `$workspace` for subsequent operations.
