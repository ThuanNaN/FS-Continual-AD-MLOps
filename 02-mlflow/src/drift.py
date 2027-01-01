"""Deterministic lighting probes and DVC snapshot preparation for 04-lifecycle/01-data-drift-and-retraining.ipynb."""
import base64
import hashlib
import random
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

import yaml
from PIL import Image, ImageDraw, ImageEnhance

from .train import snapshot


def make_probes(v1_manifest, seed=51, per_class=32):
    rng = random.Random(seed)
    used = set(v1_manifest.values() if isinstance(v1_manifest, dict) else v1_manifest)
    samples = []
    for label in (0, 1):
        for _ in range(10000):
            if len(samples) == per_class * (label + 1):
                break
            im = Image.new("L", (96, 96), rng.randint(75, 100))
            pen = ImageDraw.Draw(im)
            pen.ellipse((18, 18, 78, 78), fill=rng.randint(135, 155))
            if label:
                pen.rectangle((30, 30, 60, 60), fill=255)
            fingerprint = hashlib.sha256(base64.b64decode(encode(im))).hexdigest()
            if fingerprint not in used:
                used.add(fingerprint)
                samples.append((im, label))
        else:
            raise ValueError("Not enough distinct synthetic images.")
    return samples


def dim(image, factor):
    return ImageEnhance.Brightness(image).enhance(factor)


def encode(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def evaluation_pairs(v1_manifest, v2_manifest, *, per_class=64):
    """Reserve disjoint pairs for selection and testing, including transformed PNGs."""
    def fingerprint(image):
        return hashlib.sha256(base64.b64decode(encode(image))).hexdigest()

    used = set(v1_manifest.values()) | set(v2_manifest.values())
    for image, _ in make_probes(v1_manifest):
        used.update(fingerprint(dim(image, f)) for f in (1, .95, .9, .85, .8))

    rows = []
    for split, seed in (("selection", 61), ("test", 62)):
        rng = random.Random(seed + 100)
        counts = [0, 0]
        # Generate a larger pool so rounded pixel values can collide safely.
        for image, label in make_probes(used, seed, per_class * 2):
            if counts[label] == per_class:
                continue
            factor = rng.uniform(.80, .90)
            shifted = dim(image, factor)
            keys = {fingerprint(image), fingerprint(shifted)}
            if keys & used:
                continue
            used.update(keys)
            counts[label] += 1
            rows.append(dict(split=split, label=label, factor=factor,
                             original=encode(image), dimmed=encode(shifted)))
        if counts != [per_class, per_class]:
            raise ValueError("Insufficient distinct image pairs for evaluation.")
    return rows


def replacement_pairs(v1_manifest, v2_manifest):
    """Reserve three disjoint sets after the first v1/v2 comparison."""
    def key(encoded):
        return hashlib.sha256(base64.b64decode(encoded)).hexdigest()

    used = set(v1_manifest.values()) | set(v2_manifest.values())
    for im, _ in make_probes(v1_manifest):
        used.update(key(encode(dim(im, f))) for f in (1, .95, .90, .85, .80))
    for pair in evaluation_pairs(v1_manifest, v2_manifest):
        used.update(key(pair[k]) for k in ("original", "dimmed"))

    # Enumerate the finite synthetic source space before shuffling.
    pools = [[], []]
    for label in (0, 1):
        for bg in range(75, 101):
            for fg in range(135, 156):
                im = Image.new("L", (96, 96), bg)
                draw = ImageDraw.Draw(im)
                draw.ellipse((18, 18, 78, 78), fill=fg)
                if label:
                    draw.rectangle((30, 30, 60, 60), fill=255)
                if key(encode(im)) not in used:
                    pools[label].append(im)

    rng = random.Random(71)
    rows = []
    for label, pool in enumerate(pools):
        rng.shuffle(pool)
        count = 0
        for im in pool:
            original = encode(im)
            if key(original) in used:
                continue
            # Retry only PNG collisions from rounding, before any model is scored.
            for _ in range(100):
                factor = rng.uniform(.80, .90)
                shifted = encode(dim(im, factor))
                if key(shifted) not in used:
                    break
            else:
                continue
            used.update((key(original), key(shifted)))
            rows.append(dict(split=("dev", "gate", "test")[count % 3], label=label,
                             factor=factor, original=original, dimmed=shifted))
            count += 1
            if count == 192:
                break
        if count != 192:
            raise ValueError("Insufficient independent pairs.")
    return rows


def data_revision(root, digest):
    """Find the commit introducing this DVC hash, even after restoring an older pointer."""
    commits = subprocess.check_output(
        ["git", "log", "--format=%H", "-S" + digest, "--", "data/raw.dvc"], cwd=root, text=True
    )
    for commit in commits.splitlines():
        content = subprocess.run(
            ["git", "show", f"{commit}:./data/raw.dvc"], cwd=root, capture_output=True, text=True
        )
        if content.returncode == 0 and yaml.safe_load(content.stdout)["outs"][0]["md5"] == digest:
            return commit
    return None


def prepare_v2(root, training, recipe, expected_v1):
    """Keep V1 recoverable and replace the working directory only after checking the split."""
    raw = root / "data/raw"
    pointer = root / "data/raw.dvc"
    committed = pointer.read_bytes()
    v1_digest = training.data.tags["raw_dvc_hash"]
    if not data_revision(root, v1_digest):
        raise ValueError("Commit the V1 pointer before replacing the working data.")
    v1_manifest, original = snapshot(root)
    if v1_manifest != expected_v1 or yaml.safe_load(committed)["outs"][0]["md5"] != v1_digest:
        raise ValueError("Restore V1 before dimming. Do not transform V2 twice.")
    factors = {}
    shots = int(training.data.params["shots"])
    def dvc(*args):
        subprocess.run([sys.executable, "-m", "dvc", *args], cwd=root, check=True)

    dvc("add", "data/raw")
    if yaml.safe_load(pointer.read_text())["outs"][0]["md5"] != v1_digest:
        raise ValueError("Unexpected V1 hash.")
    rng = random.Random(recipe["seed"])
    with TemporaryDirectory(dir=root / "data") as tmp:
        stage = Path(tmp)
        target = stage / "data/raw"
        for split in ("validation/good", "train/good"):
            (target / split).mkdir(parents=True)
            for path in original[split]:
                factors[path] = rng.uniform(recipe["low"], recipe["high"])
                with Image.open(raw / path) as image:
                    dim(image, factors[path]).save(target / path)
        copy2(raw / "category.txt", target)
        expected, splits = snapshot(stage)
        if len(splits["validation/good"]) < 50 or len(splits["train/good"]) < shots:
            raise ValueError("Not enough unique images after dimming.")

        backup = stage / "original"
        raw.rename(backup)
        try:
            target.rename(raw)
            dvc("add", "data/raw")
            digest = yaml.safe_load(pointer.read_text())["outs"][0]["md5"]
            assert digest != v1_digest and snapshot(root)[0] == expected
        except BaseException:
            if raw.exists():
                raw.rename(target)
            backup.rename(raw)
            pointer.write_bytes(committed)
            raise
    return factors
