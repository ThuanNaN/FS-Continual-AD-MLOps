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

app = FastAPI()
folder = Path(os.getenv("BUNDLE", "bundle"))
model = json.loads((folder / "model.json").read_text(encoding="utf8"))
center = np.asarray(model["center"])
if (model["schema"] != 1 or center.shape != (256,) or not np.isfinite(center).all()
        or not 0 <= model["threshold"] <= 1):
    raise ValueError("Expected a schema 1 detector")
identity = {k: model[k] for k in ("category", "run_id", "data_id")}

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
    event = dict(**identity, **result, flagged=flagged, request_id=uuid.uuid4().hex,
                 latency_ms=1000 * (time.perf_counter() - start))

    return event
