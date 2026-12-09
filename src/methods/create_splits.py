import os
import random
from pathlib import Path

CATEGORIES = ["metal_nut", "screw", "transistor"]
RAW_ROOT = Path("data/raw/mvtec_anomaly_detection")
SPLITS_ROOT = Path("data/splits")
SEED = 42

# Ratios for train/good partitioning (60% model, 20% adapt, 20% calibration)
RATIOS = (0.60, 0.20, 0.20)

def create_category_splits(category: str):
    rng = random.Random(SEED)
    good_dir = RAW_ROOT / category / "train" / "good"
    test_dir = RAW_ROOT / category / "test"

    # Collect sorted original filenames to ensure deterministic splits
    good_files = sorted([f.name for f in good_dir.iterdir() if f.is_file()])
    rng.shuffle(good_files)

    n_total = len(good_files)
    n_model = int(n_total * RATIOS[0])
    n_adapt = int(n_total * RATIOS[1])

    d_model = sorted(good_files[:n_model])
    d_adapt = sorted(good_files[n_model : n_model + n_adapt])
    d_cal = sorted(good_files[n_model + n_adapt :])

    # Collect official test manifest (defect_type/filename)
    test_files = []
    for defect_folder in sorted(test_dir.iterdir()):
        if defect_folder.is_dir():
            for img in sorted(defect_folder.iterdir()):
                if img.is_file():
                    test_files.append(f"{defect_folder.name}/{img.name}")

    # Save manifests
    cat_split_dir = SPLITS_ROOT / category
    cat_split_dir.mkdir(parents=True, exist_ok=True)

    (cat_split_dir / "memory_train.txt").write_text("\n".join(d_model) + "\n")
    (cat_split_dir / "target_adapt.txt").write_text("\n".join(d_adapt) + "\n")
    (cat_split_dir / "target_calibration.txt").write_text("\n".join(d_cal) + "\n")
    (cat_split_dir / "test_manifest.txt").write_text("\n".join(test_files) + "\n")

    # Strict disjointness check (zero data leakage)
    assert len(set(d_model) & set(d_adapt)) == 0, "Leakage between D_model and D_adapt!"
    assert len(set(d_model) & set(d_cal)) == 0, "Leakage between D_model and D_cal!"
    assert len(set(d_adapt) & set(d_cal)) == 0, "Leakage between D_adapt and D_cal!"

    print(
        f"[{category}] Total good={n_total} -> "
        f"D_model={len(d_model)}, D_adapt={len(d_adapt)}, D_cal={len(d_cal)} | "
        f"D_test={len(test_files)} (0 overlap verified)"
    )

if __name__ == "__main__":
    for cat in CATEGORIES:
        create_category_splits(cat)