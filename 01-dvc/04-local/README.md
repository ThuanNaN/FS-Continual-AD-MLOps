# Filesystem artifact storage

Publish a snapshot and detector bundle to a filesystem remote and verify recovery from a clean clone.

## Setup

Install the [DVC environment](../../README.md#installation). From the repository root, create a fresh workspace to isolate generated files and Git history. Configure a Git author before committing.

```powershell
./.venv-dvc/Scripts/Activate.ps1
$workspace = Join-Path $env:TEMP ("mvtec-" + [guid]::NewGuid())
Copy-Item ./01-dvc/04-local $workspace -Recurse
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

## Fit and evaluate

```powershell
dvc repro
dvc metrics show
git add .
git commit -m "Record detector configuration and metrics"
```

The `fit` stage reads `params.yaml`. The default `shots: 4` selects the first four normal training images. The `quantile: 0.95` setting determines the threshold from normal validation scores. Change either parameter and run `dvc status`, `dvc repro` and `dvc metrics diff` to compare against the committed run. Unchanged inputs allow DVC to skip fitting.

| Output | Contents |
| --- | --- |
| `bundle/model.json` | Prototype, threshold, parameters and source identifiers |
| `bundle/reference.csv` | Validation brightness and score for drift detection |
| `manifest.json` | SHA-256 digest of each input file |
| `metrics.json` | False positive rate (`good_flag_rate`) and recall (`bad_flag_rate`) on public test images |
| `dvc.lock` | Resolved dependencies, parameters and output hashes |

Commit updated metadata after reviewing changes. See the [bundle schema](../../02-mlflow/README.md#bundle-schema) for the serving contract.

## Filesystem storage

Use an absolute path accessible to both working copies. The local configuration stays out of Git.

```powershell
$storage = "$workspace-store"
dvc remote add --local -d disk $storage
dvc push -r disk
dvc status -c -r disk
git clone $workspace "$workspace-peer"
Push-Location "$workspace-peer"
dvc remote add --local -d disk $storage
dvc pull -r disk
dvc repro
dvc metrics show
Pop-Location
```

The clone should reproduce the recorded metrics without refitting. If an object is missing, verify that the source pushed the same revision and that both paths resolve to the same storage directory.

Run `Pop-Location` to return to the source repository. Keep `$workspace` for subsequent operations.
