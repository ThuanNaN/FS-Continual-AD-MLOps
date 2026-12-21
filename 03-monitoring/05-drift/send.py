import argparse
import io
from pathlib import Path
import random
import httpx
from PIL import Image, ImageEnhance

parser = argparse.ArgumentParser()
parser.add_argument("--source", type=Path)
parser.add_argument("--factor", type=float, default=1)
parser.add_argument("--count", type=int, default=60)
args = parser.parse_args()
paths = sorted(args.source.glob("*")) if args.source else []
if args.source and not paths:
    parser.error("Empty image folder")
rng = random.Random(7)
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=30) as client:
    for i in range(args.count):
        if paths:
            with Image.open(paths[i % len(paths)]) as im:
                image = im.convert("L")
        else:
            image = Image.new("L", (96, 96), rng.randint(85, 115))
        buf = io.BytesIO()
        ImageEnhance.Brightness(image).enhance(args.factor).save(buf, "PNG")
        response = client.post("/predict", content=buf.getvalue())
        response.raise_for_status()
        if i == 0 or i == args.count - 1:
            print(response.json())
