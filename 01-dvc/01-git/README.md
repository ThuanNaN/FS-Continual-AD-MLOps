# Stage 01: Git and DVC Synchronization

Track a data file via lightweight Git metadata pointers (`.dvc`) and switch between revisions using the local DVC cache.

## Prerequisites

- Complete the [DVC environment installation](../../README.md#installation).
- Configure a Git author (`git config --global user.name` and `user.email`) if not already set.

---

## Step 1: Initialize an Isolated Workspace

Run each command from the repository root to isolate generated files and Git history from the source tree.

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
Copy-Item ./01-dvc/01-git $workspace -Recurse
```

4. Enter the workspace directory:

```powershell
Push-Location $workspace
```

5. Initialize a new Git repository:

```powershell
git init
```

6. Initialize DVC inside the Git repository:

```powershell
dvc init
```

---

## Step 2: Track the First Revision (`v1`)

1. Generate `sample.txt` containing `v1`:

```powershell
python seed.py v1
```

2. Put `sample.txt` under DVC tracking (creates `sample.txt.dvc` and updates `.gitignore`):

```powershell
dvc add sample.txt
```

3. Stage the DVC pointer and repository files in Git:

```powershell
git add .
```

4. Commit the initial revision:

```powershell
git commit -m "Track initial sample"
```

5. Tag this commit as `sample-v1`:

```powershell
git tag sample-v1
```

---

## Step 3: Record an Updated Revision (`v2`)

1. Overwrite `sample.txt` with `v2`:

```powershell
python seed.py v2
```

2. Re-hash `sample.txt` in DVC and update `sample.txt.dvc`:

```powershell
dvc add sample.txt
```

3. Inspect the hash diff recorded in Git metadata:

```powershell
git diff sample.txt.dvc
```

4. Stage the updated `.dvc` pointer:

```powershell
git add sample.txt.dvc
```

5. Commit the updated revision:

```powershell
git commit -m "Update sample"
```

---

## Step 4: Switch Revisions and Verify Restoration

1. Check out the tagged `sample-v1` commit in Git:

```powershell
git switch --detach sample-v1
```

2. Restore the corresponding file contents from the DVC cache:

```powershell
dvc checkout
```

3. Verify that `sample.txt` now reads `v1`:

```powershell
Get-Content sample.txt
```

4. Return to the latest branch commit in Git:

```powershell
git switch -
```

5. Sync the working file back to `v2` from the DVC cache:

```powershell
dvc checkout
```

6. Verify that `sample.txt` now reads `v2`:

```powershell
Get-Content sample.txt
```

> **How it works**: Git tracks only the tiny `sample.txt.dvc` hash pointer, while DVC stores the actual file content in `.dvc/cache/`. To recover data in a fresh clone without a shared local cache, configure a [DVC remote](../04-local/README.md).

---

## Cleanup

Return to the repository root:

```powershell
Pop-Location
```
