# Stage 01: Image Inference API

Serve a single-category anomaly detection bundle via FastAPI with schema validation, health metadata, and raw-image prediction.

## Prerequisites

- Complete the [monitoring environment installation](../../README.md#installation).

---

## Step 1: Prepare the Bundle and Start the API

Run each command from the repository root.

1. Activate the monitoring virtual environment:

```powershell
./.venv-monitor/Scripts/Activate.ps1
```

2. Enter the stage directory:

```powershell
Push-Location ./03-monitoring/01-api
```

3. Provide a model bundle using **one** of the following options:

   - **Option A — Generate a synthetic local fixture**:

```powershell
python demo.py
```

   - **Option B — Copy an existing bundle exported by DVC or MLflow**:

```powershell
Copy-Item -Recurse "D:\exports\bundle" ./bundle
```

   *(Alternatively, set `$env:BUNDLE = "D:\exports\bundle"` to load a bundle without copying it. To regenerate an existing synthetic fixture, run `python demo.py --force`.)*

4. Start the FastAPI server with Uvicorn:

```powershell
python -m uvicorn app:app --port 8000
```

> **Contract Note**: This stage reads `bundle/model.json` according to the [bundle schema](../../02-mlflow/README.md#bundle-schema). Restart Uvicorn whenever you replace the bundle.

---

## Step 2: Send Inference Requests

Open a **second PowerShell terminal** at the repository root and run each step:

1. Activate the monitoring virtual environment:

```powershell
./.venv-monitor/Scripts/Activate.ps1
```

2. Enter the stage directory:

```powershell
Push-Location ./03-monitoring/01-api
```

3. Check `/health` to verify loaded `category`, `data_id`, and `run_id`:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

4. Send one normal synthetic image to `POST /predict`:

```powershell
python send.py --count 1
```

5. Send one brightness-shifted image (`--factor 1.8`) to observe an elevated anomaly score:

```powershell
python send.py --count 1 --factor 1.8
```

6. Test invalid payload handling (expected HTTP `400`):

```powershell
curl.exe -i -X POST --data-binary invalid http://127.0.0.1:8000/predict
```

- Inspect interactive API documentation at `http://127.0.0.1:8000/docs`.
- To test against real MVTec AD 2 images, pass `--source "D:\images\can\good"` to `send.py`.

---

## Step 3: Shutdown

1. Press `Ctrl+C` in the Uvicorn terminal to stop the server.
2. Return to the repository root in both terminals:

```powershell
Pop-Location
```
