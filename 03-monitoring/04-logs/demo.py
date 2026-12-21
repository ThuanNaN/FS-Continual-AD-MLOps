import csv
import json
import random
from pathlib import Path

folder = Path("bundle")
folder.mkdir(exist_ok=False)
model = dict(schema=1, category="demo", data_id="fixture", run_id="offline",
             center=[100/255]*256, threshold=0.055, shots=4, quantile=.95)
(folder / "model.json").write_text(json.dumps(model))
rng = random.Random(11)
with (folder / "reference.csv").open("w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["brightness", "score"])
    for _ in range(100):
        x = rng.randint(85, 115) / 255
        writer.writerow([x, abs(x - 100/255)])
