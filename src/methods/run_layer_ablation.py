from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import roc_auc_score, f1_score

from patchcore_core import ModularPatchCore, MASK_TRANSFORM

CATEGORIES = ["metal_nut", "screw", "transistor"]
RAW_ROOT = Path("data/raw/mvtec_anomaly_detection")
PROC_ROOT = Path("data/processed")
SPLITS_ROOT = Path("data/splits")
RESULTS_DIR = Path("results/member2")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

LAYER_CONFIGS = {
    "layer2_only": ("layer2",),
    "layer3_only": ("layer3",),
    "layer2_layer3": ("layer2", "layer3"),
}

# Evaluate clean test + the two hardest lighting shifts at severity 3
EVAL_CONDITIONS = [
    ("clean", 0),
    ("color_temperature", 3),
    ("shading", 3),
    ("brightness", 3),
    ("contrast", 3),
    ("gamma", 3),
]


def load_split_list(category: str, filename: str):
    lines = (SPLITS_ROOT / category / filename).read_text().strip().splitlines()
    return [line.strip() for line in lines if line.strip()]


def evaluate_condition(model: ModularPatchCore, category: str, shift: str, severity: int, test_manifest):
    y_true_img, y_score_img = [], []
    y_true_pix, y_score_pix = [], []

    for rel_path in test_manifest:
        defect_type, fname = rel_path.split("/")
        is_anomaly = 0 if defect_type == "good" else 1

        if shift == "clean":
            img_path = RAW_ROOT / category / "test" / defect_type / fname
            mask_path = RAW_ROOT / category / "ground_truth" / defect_type / f"{Path(fname).stem}_mask.png"
        else:
            img_path = PROC_ROOT / category / "test" / shift / f"severity_{severity}" / defect_type / fname
            mask_path = PROC_ROOT / category / "masks" / shift / f"severity_{severity}" / defect_type / fname

        img_score, anom_map = model.predict_image(img_path)
        y_true_img.append(is_anomaly)
        y_score_img.append(img_score)

        if is_anomaly == 1 and mask_path.exists():
            mask = MASK_TRANSFORM(Image.open(mask_path).convert("L")).squeeze().numpy()
            mask_bin = (mask > 0.5).astype(np.uint8)
        else:
            mask_bin = np.zeros_like(anom_map, dtype=np.uint8)

        y_true_pix.append(mask_bin.flatten())
        y_score_pix.append(anom_map.flatten())

    y_true_img = np.array(y_true_img)
    y_score_img = np.array(y_score_img)
    y_true_pix = np.concatenate(y_true_pix)
    y_score_pix = np.concatenate(y_score_pix)

    img_auroc = roc_auc_score(y_true_img, y_score_img)
    pix_auroc = roc_auc_score(y_true_pix, y_score_pix)
    return img_auroc, pix_auroc, y_true_img, y_score_img


def main():
    records = []

    for category in CATEGORIES:
        d_model_files = load_split_list(category, "memory_train.txt")
        test_manifest = load_split_list(category, "test_manifest.txt")
        train_paths = [RAW_ROOT / category / "train" / "good" / f for f in d_model_files]

        for cfg_name, layers in LAYER_CONFIGS.items():
            print(f"\n--- Running {category} | {cfg_name} ---")
            model = ModularPatchCore(layers=layers, coreset_ratio=0.1, num_neighbors=9, seed=42)
            fit_time = model.fit(train_paths)
            k_size = model.memory_bank.shape[0]
            print(f"Memory bank K={k_size} built in {fit_time:.2f}s")

            # Calibrate a source image threshold using D_cal (95th percentile of clean normal scores)
            d_cal_files = load_split_list(category, "target_calibration.txt")
            cal_scores = [
                model.predict_image(RAW_ROOT / category / "train" / "good" / f)[0]
                for f in d_cal_files
            ]
            source_thresh = float(np.quantile(cal_scores, 0.95))

            for shift, severity in EVAL_CONDITIONS:
                img_auroc, pix_auroc, y_true_img, y_score_img = evaluate_condition(
                    model, category, shift, severity, test_manifest
                )
                preds = (y_score_img > source_thresh).astype(int)
                img_f1 = f1_score(y_true_img, preds, zero_division=0)
                normal_fpr = float(preds[y_true_img == 0].mean())

                records.append({
                    "layer_config": cfg_name,
                    "category": category,
                    "shift": shift,
                    "severity": severity,
                    "memory_bank_K": k_size,
                    "image_AUROC": round(img_auroc, 4),
                    "image_F1_source_thresh": round(img_f1, 4),
                    "normal_FPR_source_thresh": round(normal_fpr, 4),
                    "pixel_AUROC": round(pix_auroc, 4),
                    "fit_time_s": round(fit_time, 2),
                })
                print(
                    f"  {shift:18s} (sev {severity}) -> ImgAUROC={img_auroc:.4f} | "
                    f"ImgF1={img_f1:.4f} | FPR={normal_fpr:.2%} | PixAUROC={pix_auroc:.4f}"
                )

    df = pd.DataFrame(records)
    out_csv = RESULTS_DIR / "clean_baseline_and_layer_ablation.csv"
    df.to_csv(out_csv, index=False)
    print(f"\nSaved results to {out_csv}")


if __name__ == "__main__":
    main()