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

from prometheus_client import Counter, Histogram, make_asgi_app

app.mount("/metrics", make_asgi_app())
requests = Counter("ad_requests", "Requests by outcome", ["outcome"])
latency = Histogram("ad_seconds", "Successful inference seconds")
score = Histogram("ad_score", "Absolute error", buckets=(.01, .03, .05, .1, .2, .4, .8, 1))
for label in ("ok", "flagged", "error"):
    requests.labels(label)

import httpx
from fastapi import BackgroundTasks

lost = Counter("ad_log_errors", "Failed Loki writes")


def publish(line):
    payload = {"streams": [{"stream": {"job": "detector"},
                            "values": [[str(time.time_ns()), line]]}]}
    try:
        httpx.post(os.getenv("LOKI", "http://localhost:3100") + "/loki/api/v1/push",
                   json=payload, timeout=2).raise_for_status()
    except httpx.HTTPError:
        lost.inc()

import pandas as pd
from collections import deque
from scipy.stats import ks_2samp
from prometheus_client import Gauge

ref = pd.read_csv(folder / "reference.csv")
if len(ref) < 50 or not np.isfinite(ref[["brightness", "score"]].values).all():
    raise ValueError("Need 50 finite normal reference rows")
window = deque(maxlen=50)
alarm = Gauge("ad_drift", "KS flag, -1 during warmup", ["feature"])
for key in ("brightness", "score"):
    alarm.labels(key).set(-1)


@app.get("/report")
def report():
    from fastapi.responses import HTMLResponse
    from evidently import Report
    from evidently.presets import DataDriftPreset

    current = pd.DataFrame(list(window))
    if len(current) < 50:
        raise HTTPException(409, "Send 50 valid images first")
    snapshot = Report([DataDriftPreset()]).run(reference_data=ref, current_data=current)
    return HTMLResponse(snapshot.get_html_str(as_iframe=False))

@app.get("/health")
def health():
    return identity


@app.post("/predict")
async def classify(request: Request, tasks: BackgroundTasks):
    start = time.perf_counter()
    body = await request.body()
    try:
        with Image.open(io.BytesIO(body)) as image:
            result = predict(image, center)
    except (OSError, ValueError):
        requests.labels("error").inc()
        raise HTTPException(400, "Invalid image")
    flagged = result["score"] > model["threshold"]
    event = dict(**identity, **result, flagged=flagged, request_id=uuid.uuid4().hex,
                 latency_ms=1000 * (time.perf_counter() - start))
    requests.labels("flagged" if flagged else "ok").inc()
    latency.observe(event["latency_ms"] / 1000)
    score.observe(event["score"])
    line = json.dumps(event)
    print(line, flush=True)
    tasks.add_task(publish, line)
    window.append(result)
    if len(window) == 50:
        for key in result:
            p = ks_2samp(ref[key], [row[key] for row in window]).pvalue
            alarm.labels(key).set(int(p < .01))
    return event
