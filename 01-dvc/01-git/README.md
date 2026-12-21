# Git and DVC synchronization

Version a file with Git metadata and restore its contents from the DVC cache.

## Setup

Install the [DVC environment](../../README.md#installation). From the repository root, create a fresh workspace to isolate generated files and Git history. Configure a Git author before committing.

```powershell
./.venv-dvc/Scripts/Activate.ps1
$workspace = Join-Path $env:TEMP ("mvtec-" + [guid]::NewGuid())
Copy-Item ./01-dvc/01-git $workspace -Recurse
Push-Location $workspace
git init
dvc init
```

## Record and restore a revision

```powershell
python seed.py v1
dvc add sample.txt
git add .
git commit -m "Track initial sample"
git tag sample-v1
python seed.py v2
dvc add sample.txt
git diff sample.txt.dvc
git add sample.txt.dvc
git commit -m "Update sample"
git switch --detach sample-v1
dvc checkout
Get-Content sample.txt
git switch -
dvc checkout
Get-Content sample.txt
```

The two reads should return `v1` and `v2` respectively. Git selects the pointer in `sample.txt.dvc`. DVC resolves that pointer against its cache. A fresh clone needs a [remote](../04-local/README.md) to recover uncached content.

Run `Pop-Location` to return to the source repository. Keep `$workspace` for subsequent operations.
