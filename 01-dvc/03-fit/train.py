"""Fit the baseline anomaly detector, calibrate the threshold, and export the serving bundle."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from detector import features, predict


def write_json(path: Path, obj: dict) -> None:
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n")


def read_image(path: Path, fn, *args):
    with Image.open(path) as image:
        return fn(image, *args)


def list_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*") if p.is_file())


def main() -> None:
    raw = Path("raw")
    out = Path("bundle")
    out.mkdir(exist_ok=True)

    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf8"))
    shots = params["shots"]
    quantile = params["quantile"]

    train_files = list_files(raw / "train/good")
    if (
        not isinstance(shots, int)
        or isinstance(shots, bool)
        or not 1 <= shots <= len(train_files)
        or not isinstance(quantile, (int, float))
        or isinstance(quantile, bool)
        or not 0 < quantile < 1
    ):
        raise ValueError("Invalid shots or quantile in params.yaml.")

    center = np.mean([read_image(p, features) for p in train_files[:shots]], axis=0)

    val_files = list_files(raw / "validation/good")
    ref = [read_image(p, predict, center) for p in val_files]
    if len(ref) < 50:
        raise ValueError(f"Expected at least 50 validation/good images, found {len(ref)}.")

    threshold = float(np.quantile([r["score"] for r in ref], quantile))

    with (out / "reference.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=["brightness", "score"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(ref)

    manifest = {
        p.relative_to(raw).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(raw.rglob("*"))
        if p.is_file()
    }
    manifest_path = Path("manifest.json")
    write_json(manifest_path, manifest)

    category = (raw / "category.txt").read_text(encoding="utf8").strip()
    model_payload = {
        "schema": 1,
        "category": category,
        "data_id": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "run_id": "local",
        "center": center.tolist(),
        "threshold": threshold,
        "shots": shots,
        "quantile": float(quantile),
    }
    write_json(out / "model.json", model_payload)

    metrics = {}
    for label in ("good", "bad"):
        test_files = list_files(raw / "test_public" / label)
        if not test_files:
            raise ValueError(f"No evaluation images found in {raw / 'test_public' / label}.")
        scores = [read_image(p, predict, center)["score"] for p in test_files]
        metrics[f"{label}_flag_rate"] = sum(s > threshold for s in scores) / len(scores)

    write_json(Path("metrics.json"), metrics)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
