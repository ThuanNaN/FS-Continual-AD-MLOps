import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml
from PIL import Image
from detector import features, predict


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")


def read_image(path, fn, *args):
    with Image.open(path) as image:
        return fn(image, *args)


raw = Path("raw")
out = Path("bundle")
out.mkdir(exist_ok=True)
params = yaml.safe_load(Path("params.yaml").read_text())
files = sorted((raw / "train/good").glob("*"))
k = params["shots"]
if not 1 <= k <= len(files) or not 0 < params["quantile"] < 1:
    raise ValueError("Invalid shots or quantile")
center = np.mean([read_image(p, features) for p in files[:k]], axis=0)
ref = [read_image(p, predict, center) for p in sorted((raw / "validation/good").glob("*"))]
threshold = float(np.quantile([r["score"] for r in ref], params["quantile"]))
with (out / "reference.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["brightness", "score"])
    writer.writeheader()
    writer.writerows(ref)
manifest = {p.relative_to(raw).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(raw.rglob("*")) if p.is_file()}
write(Path("manifest.json"), manifest)
write(out / "model.json", dict(schema=1, category=(raw / "category.txt").read_text(encoding="utf8"),
      data_id=hashlib.sha256(Path("manifest.json").read_bytes()).hexdigest(),
      run_id="local", center=center.tolist(), threshold=threshold, **params))
metrics = {}
for label in ("good", "bad"):
    scores = [read_image(p, predict, center)["score"]
              for p in sorted((raw / "test_public" / label).glob("*"))]
    metrics[label + "_flag_rate"] = sum(s > threshold for s in scores) / len(scores)
write(Path("metrics.json"), metrics)
print(metrics)
