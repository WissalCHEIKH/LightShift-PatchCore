import math
import time
from pathlib import Path
from typing import List, Tuple
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, f1_score, recall_score

from src.methods.patchcore_core import ModularPatchCore

CATEGORIES = ["metal_nut", "screw", "transistor"]
RAW_ROOT = Path("data/raw/mvtec_anomaly_detection")
PROC_ROOT = Path("data/processed")
SPLITS_ROOT = Path("data/splits")
RESULTS_DIR = Path("results/member2")


def compute_split_conformal_threshold(cal_scores: List[float], alpha: float) -> float:
    scores_sorted = np.sort(np.asarray(cal_scores, dtype=float))
    n = len(scores_sorted)
    k = math.ceil((n + 1) * (1.0 - alpha))
    if k > n:
        return float("inf")
    return float(scores_sorted[k - 1])


def load_split_list(category: str, filename: str) -> List[str]:
    lines = (SPLITS_ROOT / category / filename).read_text().strip().splitlines()
    return [line.strip() for line in lines if line.strip()]


def run_b3_experiment(
    alphas: Tuple[float, ...] = (0.05, 0.10),
    sample_sizes: Tuple[int, ...] = (5, 10, 20, 44),
    shifts: Tuple[str, ...] = ("brightness", "contrast", "gamma", "color_temperature", "shading"),
    severities: Tuple[int, ...] = (3,),
    seed: int = 42,
) -> pd.DataFrame:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    records = []
    rng = np.random.default_rng(seed)

    for category in CATEGORIES:
        t0 = time.time()
        print(f"\n=== [E3 : PatchCore + B3] Catégorie : {category} ===")
        d_model_files = load_split_list(category, "memory_train.txt")
        d_cal_files = load_split_list(category, "target_calibration.txt")
        test_manifest = load_split_list(category, "test_manifest.txt")

        # 1. Entraîner ou charger la mémoire PatchCore depuis le cache disque
        train_paths = [RAW_ROOT / category / "train" / "good" / f for f in d_model_files]
        model = ModularPatchCore(layers=("layer2", "layer3"), coreset_ratio=0.1, num_neighbors=9, seed=seed)
        model.fit(train_paths, cache_tag=f"{category}_clean")
        k_size = model.memory_bank.shape[0]

        for shift in shifts:
            for severity in severities:
                # 2. Scorer D_cal par lot rapide
                cal_paths = [
                    PROC_ROOT / category / "train" / shift / f"severity_{severity}" / "good" / f
                    for f in d_cal_files
                ]
                all_cal_scores, _ = model.predict_batch(cal_paths)

                # 3. Scorer D_test par lot rapide
                test_paths = []
                y_true = []
                for rel_path in test_manifest:
                    defect_type, fname = rel_path.split("/")
                    y_true.append(0 if defect_type == "good" else 1)
                    test_paths.append(PROC_ROOT / category / "test" / shift / f"severity_{severity}" / defect_type / fname)

                y_true = np.array(y_true)
                y_scores, _ = model.predict_batch(test_paths)
                img_auroc = roc_auc_score(y_true, y_scores)

                # 4. Tester les tailles n et budgets alpha
                for n_cal in sample_sizes:
                    if n_cal > len(all_cal_scores):
                        continue
                    sub_idx = rng.choice(len(all_cal_scores), size=n_cal, replace=False)
                    sub_cal_scores = all_cal_scores[sub_idx]

                    for alpha in alphas:
                        thresh = compute_split_conformal_threshold(sub_cal_scores, alpha)
                        preds = (y_scores > thresh).astype(int)

                        normal_fpr = float(preds[y_true == 0].mean())
                        anom_recall = float(recall_score(y_true, preds, zero_division=0))
                        img_f1 = float(f1_score(y_true, preds, zero_division=0))

                        records.append({
                            "method": "E3_PatchCore_B3",
                            "category": category,
                            "shift": shift,
                            "severity": severity,
                            "memory_bank_size": k_size,
                            "calibration_samples": n_cal,
                            "alpha": alpha,
                            "threshold_image": round(thresh, 4),
                            "image_AUROC": round(img_auroc, 4),
                            "image_F1Score": round(img_f1, 4),
                            "normal_FPR": round(normal_fpr, 4),
                            "anomaly_recall": round(anom_recall, 4),
                        })
        print(f"⏱️ Catégorie {category} terminée en {time.time() - t0:.1f}s")

    df = pd.DataFrame(records)
    out_path = RESULTS_DIR / "b3_results.csv"
    df.to_csv(out_path, index=False)
    print(f"\n✅ Résultats E3 (B3) sauvegardés dans : {out_path}")
    return df


if __name__ == "__main__":
    run_b3_experiment()