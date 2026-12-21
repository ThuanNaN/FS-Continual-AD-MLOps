"""Copy a bounded subset, or generate a deterministic classroom fixture."""
import argparse
import random
import shutil
from pathlib import Path
from PIL import Image, ImageDraw

parser = argparse.ArgumentParser()
parser.add_argument("source", help="category directory or demo")
parser.add_argument("--limit", type=int, default=64)
args = parser.parse_args()
if args.limit < 50:
    parser.error("Use at least 50 images per normal split")
root = Path("raw")
if root.exists():
    parser.error("raw exists. Use a fresh lab to avoid mixing versions.")
rng = random.Random(7)
for split in ("train/good", "validation/good", "test_public/good", "test_public/bad"):
    dest = root / split
    if args.source == "demo":
        dest.mkdir(parents=True)
        for i in range(args.limit):
            im = Image.new("L", (96, 96), rng.randint(75, 100))
            pen = ImageDraw.Draw(im)
            pen.ellipse((18, 18, 78, 78), fill=rng.randint(135, 155))
            if split.endswith("bad"):
                pen.rectangle((30, 30, 60, 60), fill=255)
            im.save(dest / f"{i:03}.png")
    else:
        src = Path(args.source) / split
        paths = sorted(p for p in src.rglob("*")
                       if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"})
        if len(paths) < (50 if split == "validation/good" else 1):
            raise ValueError(f"Insufficient images in {src}. Check split or use demo.")
        dest.mkdir(parents=True)
        for i, path in enumerate(paths[:args.limit]):
            shutil.copyfile(path, dest / f"{i:04}{path.suffix.lower()}")
    print(split, len(list(dest.iterdir())))
(root / "category.txt").write_text(Path(args.source).name, encoding="utf8")
