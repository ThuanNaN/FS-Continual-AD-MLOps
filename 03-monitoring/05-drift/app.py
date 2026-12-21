"""Inference API with Prometheus metrics, Loki logs, KS drift gauges, and Evidently reports."""
from collections import deque
import io
import json
import os
import time
import uuid
from pathlib import Path

import httpx
import numpy as np
import pandas as pd
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from PIL import Image
from prometheus_client import Counter, Gauge, Histogram, make_asgi_app
from scipy.stats import ks_2samp

from detector import predict

REQUIRED_COLUMNS = ("brightness", "score")
WINDOW_SIZE = 50


def load_bundle(folder: Path) -> tuple[dict, np.ndarray, dict, pd.DataFrame]:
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

    raw_ref = pd.read_csv(folder / "reference.csv")
    if not set(REQUIRED_COLUMNS).issubset(raw_ref.columns):
        raise ValueError("reference.csv must contain 'brightness' and 'score' columns.")
    ref = raw_ref[list(REQUIRED_COLUMNS)].copy()
    if len(ref) < WINDOW_SIZE or not np.isfinite(ref.to_numpy(dtype=float)).all():
        raise ValueError(f"Need at least {WINDOW_SIZE} finite normal reference rows.")

    identity = {k: str(model[k]) for k in ("category", "run_id", "data_id")}
    return model, center, identity, ref


app = FastAPI(title="FS-Continual-AD Inference API")
folder = Path(os.getenv("BUNDLE", "bundle"))
model, center, identity, ref = load_bundle(folder)

app.mount("/metrics", make_asgi_app())
requests = Counter("ad_requests", "Requests by outcome", ["outcome"])
latency = Histogram("ad_seconds", "Successful inference seconds")
score = Histogram("ad_score", "Absolute error", buckets=(0.01, 0.03, 0.05, 0.1, 0.2, 0.4, 0.8, 1.0))
lost = Counter("ad_log_errors", "Failed Loki writes")
alarm = Gauge("ad_drift", "KS drift flag (-1 during warmup, 0 normal, 1 drifted)", ["feature"])
for label in ("ok", "flagged", "error"):
    requests.labels(label)
for key in REQUIRED_COLUMNS:
    alarm.labels(key).set(-1)

window: deque[dict[str, float]] = deque(maxlen=WINDOW_SIZE)


def publish(line: str) -> None:
    loki_url = os.getenv("LOKI", "http://localhost:3100").rstrip("/")
    payload = {
        "streams": [
            {
                "stream": {"job": "detector"},
                "values": [[str(time.time_ns()), line]],
            }
        ]
    }
    try:
        httpx.post(f"{loki_url}/loki/api/v1/push", json=payload, timeout=2.0).raise_for_status()
    except httpx.HTTPError:
        lost.inc()


@app.get("/health")
def health():
    return identity


@app.get("/report")
def report():
    # Lazy-import Evidently to keep service cold-start latency low.
    from evidently import Report
    from evidently.presets import DataDriftPreset

    current = pd.DataFrame(list(window))
    if len(current) < WINDOW_SIZE:
        raise HTTPException(409, f"Send {WINDOW_SIZE} valid images first")
    snapshot = Report([DataDriftPreset()]).run(reference_data=ref, current_data=current)
    return HTMLResponse(snapshot.get_html_str(as_iframe=False))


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
    event = {
        **identity,
        **result,
        "flagged": flagged,
        "request_id": uuid.uuid4().hex,
        "latency_ms": 1000.0 * (time.perf_counter() - start),
    }
    requests.labels("flagged" if flagged else "ok").inc()
    latency.observe(event["latency_ms"] / 1000.0)
    score.observe(event["score"])

    line = json.dumps(event)
    print(line, flush=True)
    tasks.add_task(publish, line)

    window.append(result)
    if len(window) == WINDOW_SIZE:
        for key in REQUIRED_COLUMNS:
            p_value = ks_2samp(ref[key], [row[key] for row in window]).pvalue
            alarm.labels(key).set(int(p_value < 0.01))
    return event
