"""
Data preparation utilities for the Indian Currency Counterfeit Detector.

Expected raw data layout (after downloading from Kaggle/Mendeley):

    data/raw/
        real/
            10/   *.jpg
            20/   *.jpg
            50/   *.jpg
            100/  *.jpg
            200/  *.jpg
            500/  *.jpg
            2000/ *.jpg
        fake/
            10/   *.jpg
            ...

If your downloaded dataset is just split into real/ and fake/ without
denomination subfolders, that's fine too -- set DENOMINATION_AWARE=False
below and it will train a flat binary classifier instead.

This script:
  1. Validates images (drops corrupt files)
  2. Splits into train/val/test (70/15/15) with stratification
  3. Writes a manifest CSV used by the training notebook
"""

import os
import csv
import random
from pathlib import Path
from PIL import Image, UnidentifiedImageError

# NOTE: This file is superseded by the Colab notebook (train_denomination_classifier.ipynb)
# which uses ImageFolder directly on the pre-split dataset. Kept for reference only.

# Rs 2000 notes withdrawn from circulation by RBI in May 2023 — excluded
DENOMINATION_AWARE = True
DENOMINATIONS = ["10", "20", "50", "100", "200", "500"]
SPLIT_RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}
SEED = 42

random.seed(SEED)


def is_valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as img:
            img.verify()
        return True
    except (UnidentifiedImageError, OSError):
        return False


def collect_samples(raw_dir: Path):
    """
    Walks data/raw/{real,fake}/[denomination]/*.jpg and returns a list of
    dicts: {path, label, denomination}
    """
    samples = []
    for label in ["real", "fake"]:
        label_dir = raw_dir / label
        if not label_dir.exists():
            print(f"WARNING: {label_dir} does not exist, skipping.")
            continue

        if DENOMINATION_AWARE:
            for denom in DENOMINATIONS:
                denom_dir = label_dir / denom
                if not denom_dir.exists():
                    continue
                for f in denom_dir.glob("*"):
                    if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp"]:
                        samples.append({"path": str(f), "label": label, "denomination": denom})
        else:
            for f in label_dir.rglob("*"):
                if f.suffix.lower() in [".jpg", ".jpeg", ".png", ".bmp"]:
                    samples.append({"path": str(f), "label": label, "denomination": "unknown"})

    return samples


def filter_corrupt(samples):
    valid = []
    dropped = 0
    for s in samples:
        if is_valid_image(Path(s["path"])):
            valid.append(s)
        else:
            dropped += 1
    print(f"Dropped {dropped} corrupt/unreadable images out of {len(samples)}")
    return valid


def stratified_split(samples):
    """
    Stratifies by (label, denomination) so each split has a representative
    mix of real/fake notes per denomination.
    """
    from collections import defaultdict

    groups = defaultdict(list)
    for s in samples:
        key = (s["label"], s["denomination"])
        groups[key].append(s)

    train, val, test = [], [], []
    for key, items in groups.items():
        random.shuffle(items)
        n = len(items)
        n_train = int(n * SPLIT_RATIOS["train"])
        n_val = int(n * SPLIT_RATIOS["val"])
        train += items[:n_train]
        val += items[n_train:n_train + n_val]
        test += items[n_train + n_val:]
        print(f"  {key}: {n} total -> train={n_train}, val={n_val}, test={n - n_train - n_val}")

    return train, val, test


def write_manifest(samples, out_path: Path):
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["path", "label", "denomination"])
        writer.writeheader()
        writer.writerows(samples)
    print(f"Wrote {len(samples)} rows to {out_path}")


def main():
    base = Path(__file__).resolve().parent.parent / "data"
    raw_dir = base / "raw"
    out_dir = base / "manifests"
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Scanning {raw_dir} ...")
    samples = collect_samples(raw_dir)
    print(f"Found {len(samples)} raw samples")

    if len(samples) == 0:
        print(
            "\nNo samples found. Download a dataset first, e.g.:\n"
            "  Kaggle: 'indian currency note images dataset' (search on kaggle.com)\n"
            "  Mendeley: 'Indian Currency Notes Dataset'\n"
            f"and place files under {raw_dir}/real/<denom>/ and {raw_dir}/fake/<denom>/\n"
        )
        return

    samples = filter_corrupt(samples)
    print("\nStratified split by (label, denomination):")
    train, val, test = stratified_split(samples)

    write_manifest(train, out_dir / "train.csv")
    write_manifest(val, out_dir / "val.csv")
    write_manifest(test, out_dir / "test.csv")

    print(f"\nDone. Total: train={len(train)} val={len(val)} test={len(test)}")


if __name__ == "__main__":
    main()
