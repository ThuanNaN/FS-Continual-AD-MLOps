"""Inference API serving a single-category anomaly detection bundle."""
import io
import json
import os
import time
import uuid
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from PIL import Image

from detector import predict


def load_bundle(folder: Path) -> tuple[dict, np.ndarray, dict]:
    model = json.loads((folder / "model.json").read_text(encoding="utf8"))
    schema = model.get("schema")
    threshold = model.get("threshold")
    center = np.asarray(model.get("center", []), dtype=float)
    if (
        isinstance(schema, bool)
        or schema != 1
        or center.shape != (256,)
        or not np.isfinite(center).all()
        or not np.all((center >= 0.0) & (center <= 1.0))
        or isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not np.isfinite(threshold)
        or not 0.0 <= threshold <= 1.0
    ):
        raise ValueError("Expected a valid schema 1 detector bundle.")
    identity = {k: str(model[k]) for k in ("category", "run_id", "data_id")}
    return model, center, identity


app = FastAPI(title="FS-Continual-AD Inference API")
folder = Path(os.getenv("BUNDLE", "bundle"))
model, center, identity = load_bundle(folder)


@app.get("/health")
def health():
    return identity


@app.post("/predict")
async def classify(request: Request):
    start = time.perf_counter()
    body = await request.body()
    try:
        with Image.open(io.BytesIO(body)) as image:
            result = predict(image, center)
    except (OSError, ValueError):
        raise HTTPException(400, "Invalid image")

    flagged = result["score"] > model["threshold"]
    return {
        **identity,
        **result,
        "flagged": flagged,
        "request_id": uuid.uuid4().hex,
        "latency_ms": 1000.0 * (time.perf_counter() - start),
    }
