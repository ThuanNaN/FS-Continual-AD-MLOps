"""Prepare a bounded MVTec AD 2 category snapshot or a deterministic synthetic fixture."""
import argparse
import random
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
SPLITS = ("train/good", "validation/good", "test_public/good", "test_public/bad")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Import a bounded MVTec AD 2 category subset or generate synthetic images."
    )
    parser.add_argument("source", help="Path to an MVTec AD 2 category directory, or 'demo'")
    parser.add_argument("--limit", type=int, default=64, help="Maximum images per split (min: 50)")
    args = parser.parse_args()

    if args.limit < 50:
        parser.error("Use --limit >= 50 to satisfy the minimum reference sample size.")

    root = Path("raw")
    if root.exists():
        parser.error("raw/ already exists. Remove it or use a clean workspace to avoid mixing snapshots.")

    rng = random.Random(7)
    for split in SPLITS:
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
            paths = sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
            min_required = 50 if split == "validation/good" else 1
            if len(paths) < min_required:
                raise ValueError(f"Insufficient images in {src} (found {len(paths)}, need at least {min_required}).")
            dest.mkdir(parents=True)
            for i, path in enumerate(paths[: args.limit]):
                shutil.copyfile(path, dest / f"{i:04}{path.suffix.lower()}")
        print(split, len(list(dest.iterdir())))

    category = "demo" if args.source == "demo" else Path(args.source).resolve().name
    (root / "category.txt").write_text(category, encoding="utf8")


if __name__ == "__main__":
    main()
