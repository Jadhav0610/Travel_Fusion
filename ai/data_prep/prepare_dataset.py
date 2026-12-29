"""
Dataset preparation for the landmark CNN.

Sources (pooled together into one merged, deduped, re-split dataset — all three live under
datasets/, not scattered at the repo root):
  1. datasets/landmarks/india_landmarks_v4/{train,valid,test} — 24 monument classes, already
     normalized to match the class_label values seeded into MongoDB
     (backend/scripts/seed_data/landmarks.json).
  2. datasets/landmarks/india_landmarks_v1_legacy/{train,test} — an earlier Roboflow export of
     the same underlying "india landmarks" project (originally india.v1i.folder). Its class
     folder names use a few different spelling variants (e.g. "India gate pics" / "India_gate"
     both mean the india_gate class); V1_NAME_MAP below normalizes them onto the same canonical
     labels as v4 before pooling. Its images are byte-identical to files already in v4 (same
     Roboflow project, different export version) so the sha256 dedup step below removes the
     overlap automatically — only genuinely new images end up contributing extra training data.
  3. datasets/temples/indian_temples/ — a flat folder-per-class dataset of 10 major Indian
     temples with no train/valid/test split (originally archive (6)/indian_temples). "Golden
     Temple" is the same landmark as v4's existing "golden temple" class (Harmandir Sahib,
     Amritsar) so ARCHIVE_NAME_MAP merges it in rather than creating a duplicate class for the
     same physical place. The other 9 temples (Kedarnath, Kashi Vishwanath, Meenakshi Amman,
     Tirumala Tirupati, ...) are landmarks the model has never seen before, so this is what
     actually expands what it can recognize — matching seed entries for all 9 are added to
     backend/scripts/seed_data/landmarks.json so the predict -> retrieve-info flow still works.

Roboflow's provided train/valid/test split is uneven, so this script pools every image per class
across every split of every source and re-splits stratified 70/15/15, after validation/dedup.

Output: three manifest CSVs (image_path,label) under ai/data_prep/output/ — no images are
copied or resized here; that happens in the training data pipeline (torchvision transforms).
"""

import csv
import hashlib
import json
import random
from pathlib import Path

from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = False

REPO_ROOT = Path(__file__).resolve().parents[2]
V4_DIR = REPO_ROOT / "datasets" / "landmarks" / "india_landmarks_v4"
V1_DIR = REPO_ROOT / "datasets" / "landmarks" / "india_landmarks_v1_legacy"
ARCHIVE6_DIR = REPO_ROOT / "datasets" / "temples" / "indian_temples"
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
TRAIN_RATIO, VAL_RATIO, TEST_RATIO = 0.70, 0.15, 0.15
SEED = 42
IMAGE_EXTS = (".jpg", ".jpeg", ".png")

V1_NAME_MAP = {
    "India gate pics": "india_gate",
    "India_gate": "india_gate",
    "Hawa mahal": "hawa_mahal",
    "hawa mahal pics": "hawa_mahal",
}
ARCHIVE_NAME_MAP = {
    "Golden Temple": "golden temple",
}


def is_valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im.convert("RGB").load()
        return True
    except Exception:
        return False


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _add_images(by_class: dict[str, list[Path]], class_dir: Path, label: str):
    by_class.setdefault(label, [])
    for img_path in class_dir.iterdir():
        if img_path.is_file() and img_path.suffix.lower() in IMAGE_EXTS:
            by_class[label].append(img_path)


def collect_class_images() -> dict[str, list[Path]]:
    by_class: dict[str, list[Path]] = {}

    for split_dir in V4_DIR.iterdir():
        if not split_dir.is_dir() or split_dir.name not in ("train", "valid", "test"):
            continue
        for class_dir in sorted(split_dir.iterdir()):
            if class_dir.is_dir():
                _add_images(by_class, class_dir, class_dir.name)

    if V1_DIR.is_dir():
        for split_dir in V1_DIR.iterdir():
            if not split_dir.is_dir() or split_dir.name not in ("train", "valid", "test"):
                continue
            for class_dir in sorted(split_dir.iterdir()):
                if class_dir.is_dir():
                    label = V1_NAME_MAP.get(class_dir.name, class_dir.name)
                    _add_images(by_class, class_dir, label)

    if ARCHIVE6_DIR.is_dir():
        for class_dir in sorted(ARCHIVE6_DIR.iterdir()):
            if class_dir.is_dir():
                label = ARCHIVE_NAME_MAP.get(class_dir.name, class_dir.name)
                _add_images(by_class, class_dir, label)

    return by_class


def clean_and_dedup(by_class: dict[str, list[Path]]) -> tuple[dict[str, list[Path]], dict]:
    stats = {"total_seen": 0, "corrupted": 0, "duplicates": 0, "kept": 0}
    cleaned: dict[str, list[Path]] = {}
    for label, paths in by_class.items():
        seen_hashes: set[str] = set()
        kept: list[Path] = []
        for path in paths:
            stats["total_seen"] += 1
            if not is_valid_image(path):
                stats["corrupted"] += 1
                continue
            h = file_hash(path)
            if h in seen_hashes:
                stats["duplicates"] += 1
                continue
            seen_hashes.add(h)
            kept.append(path)
        cleaned[label] = kept
        stats["kept"] += len(kept)
    return cleaned, stats


def stratified_split(by_class: dict[str, list[Path]]) -> dict[str, list[tuple[Path, str]]]:
    rng = random.Random(SEED)
    splits: dict[str, list[tuple[Path, str]]] = {"train": [], "val": [], "test": []}
    for label, paths in by_class.items():
        shuffled = paths[:]
        rng.shuffle(shuffled)
        n = len(shuffled)
        n_train = max(1, round(n * TRAIN_RATIO))
        n_train = min(n_train, n - 2) if n >= 3 else n  # guarantee >=1 sample left for val/test when possible
        train_paths = shuffled[:n_train]
        remaining = shuffled[n_train:]
        n_val = max(1, round(len(remaining) * (VAL_RATIO / (VAL_RATIO + TEST_RATIO)))) if remaining else 0
        val_paths = remaining[:n_val]
        test_paths = remaining[n_val:]
        splits["train"].extend((p, label) for p in train_paths)
        splits["val"].extend((p, label) for p in val_paths)
        splits["test"].extend((p, label) for p in test_paths)
    for split_name in splits:
        rng.shuffle(splits[split_name])
    return splits


def write_manifest(rows: list[tuple[Path, str]], out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image_path", "label"])
        for path, label in rows:
            writer.writerow([str(path.resolve()), label])


def main():
    print(f"Scanning {V4_DIR} + {V1_DIR} + {ARCHIVE6_DIR} ...")
    raw = collect_class_images()
    print(f"Found {len(raw)} classes, {sum(len(v) for v in raw.values())} raw images (pre-dedup)")

    cleaned, stats = clean_and_dedup(raw)
    print(f"Validation: seen={stats['total_seen']} corrupted={stats['corrupted']} "
          f"duplicates={stats['duplicates']} kept={stats['kept']}")

    empty_classes = [label for label, paths in cleaned.items() if len(paths) < 3]
    if empty_classes:
        print(f"WARNING: classes with <3 usable images (may not split cleanly): {empty_classes}")

    splits = stratified_split(cleaned)
    for split_name, rows in splits.items():
        write_manifest(rows, OUTPUT_DIR / f"{split_name}.csv")
        print(f"{split_name}: {len(rows)} images")

    class_labels = sorted(cleaned.keys())
    class_map = {label: idx for idx, label in enumerate(class_labels)}
    with open(OUTPUT_DIR / "class_map.json", "w", encoding="utf-8") as f:
        json.dump(class_map, f, indent=2, ensure_ascii=False)

    per_class_counts = {label: len(paths) for label, paths in cleaned.items()}
    with open(OUTPUT_DIR / "dataset_report.json", "w", encoding="utf-8") as f:
        json.dump({"validation_stats": stats, "per_class_counts": per_class_counts,
                    "num_classes": len(class_labels)}, f, indent=2, ensure_ascii=False)

    print(f"\nWrote manifests + class_map.json + dataset_report.json to {OUTPUT_DIR}")
    print(f"Total classes: {len(class_labels)}")


if __name__ == "__main__":
    main()
