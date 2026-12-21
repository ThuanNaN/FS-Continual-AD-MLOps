"""Generate a deterministic synthetic model bundle for offline verification."""
import argparse
import csv
import json
import random
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a synthetic bundle/ directory for local testing.")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing bundle/ directory.")
    args = parser.parse_args()

    folder = Path("bundle")
    if folder.exists() and not args.force:
        parser.error("bundle/ already exists. Pass --force to overwrite it.")
    folder.mkdir(exist_ok=True)

    model = {
        "schema": 1,
        "category": "demo",
        "data_id": "fixture",
        "run_id": "offline",
        "center": [100 / 255] * 256,
        "threshold": 0.055,
        "shots": 4,
        "quantile": 0.95,
    }
    (folder / "model.json").write_text(json.dumps(model, indent=2) + "\n", encoding="utf8", newline="\n")

    rng = random.Random(11)
    with (folder / "reference.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["brightness", "score"])
        for _ in range(100):
            x = rng.randint(85, 115) / 255
            writer.writerow([x, abs(x - 100 / 255)])


if __name__ == "__main__":
    main()
