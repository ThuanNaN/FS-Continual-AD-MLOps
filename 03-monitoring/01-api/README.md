# Image inference API

Serve a single detector bundle with FastAPI.

## Setup

Install the [monitoring environment](../../README.md#installation). From the repository root, run the following in PowerShell. Use exactly one bundle source. Skip `demo.py` when reusing an existing bundle. Set `BUNDLE` to an absolute bundle path to override the default directory.

```powershell
./.venv-monitor/Scripts/Activate.ps1
Push-Location ./03-monitoring/01-api
python demo.py
# Alternative to demo.py for an existing export
# Copy-Item -Recurse "D:\exports\bundle" ./bundle
python -m uvicorn app:app --port 8000
```

The [bundle contract](../../02-mlflow/README.md#bundle-schema) defines the model and reference format. This service reads only model.json. Restart the API after replacing a bundle.

## Inference

Use a second terminal in this directory for requests if Uvicorn is running in the foreground. Activate the monitoring environment in that terminal as well.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
python send.py --count 1
python send.py --count 1 --factor 1.8
```

`GET /health` returns the category, data ID and run ID. `POST /predict` accepts raw image bytes and returns those identifiers plus `request_id`, `latency_ms`, `brightness`, `score` and `flagged`. Invalid image data returns HTTP 400. Use [OpenAPI](http://127.0.0.1:8000/docs) to inspect routes.

For a real bundle, append `--source "D:\images\can\good"` to the client commands. The client cycles through files if the count exceeds the directory size. Use distinct images for distribution analysis.

## Shutdown

Press Ctrl+C in the Uvicorn terminal. Run `Pop-Location` to return to the repository root.
