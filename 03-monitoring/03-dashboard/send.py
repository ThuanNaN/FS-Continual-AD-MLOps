"""Send synthetic or real image requests to the inference API."""
import argparse
import io
import random
from pathlib import Path

import httpx
from PIL import Image, ImageEnhance

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Send image requests to POST /predict.")
    parser.add_argument("--source", type=Path, help="Optional directory of images to send.")
    parser.add_argument("--factor", type=float, default=1.0, help="Brightness multiplier (default: 1.0).")
    parser.add_argument("--count", type=int, default=60, help="Number of requests to send (default: 60).")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Base URL of the inference API.")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be at least 1.")

    paths = []
    if args.source:
        paths = sorted(p for p in args.source.glob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
        if not paths:
            parser.error(f"No supported image files found in {args.source}.")

    rng = random.Random(7)
    with httpx.Client(base_url=args.url.rstrip("/"), timeout=30.0) as client:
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


if __name__ == "__main__":
    main()
