import copy
import time
from pathlib import Path
from typing import List, Tuple, Dict, Optional
import numpy as np
import pandas as pd
from PIL import Image
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score, f1_score, recall_score

from src.methods.patchcore_core import ModularPatchCore
from src.methods.b3_threshold_calibration import (
    compute_split_conformal_threshold,
    load_split_list,
    CATEGORIES,
    RAW_ROOT,
    PROC_ROOT,
    RESULTS_DIR,
)


def apply_instance_norm_2d(feat: torch.Tensor, eps: float = 1e-5) -> torch.Tensor:
    """Normalise chaque carte (B, C, H, W) spatialement par image et par canal (gomme les ombres locales)."""
    mean = feat.mean(dim=(-2, -1), keepdim=True)
    std = feat.std(dim=(-2, -1), keepdim=True, unbiased=False)
    return (feat - mean) / (std + eps)


class CoralAligner:
    """Aligne la moyenne et la covariance des patchs cibles sur ceux de la banque mémoire source."""

    def __init__(self, reg: float = 1e-3):
        self.reg = reg
        self.mu_s: Optional[torch.Tensor] = None
        self.whiten_t: Optional[torch.Tensor] = None
        self.color_s: Optional[torch.Tensor] = None
        self.mu_t: Optional[torch.Tensor] = None

    def fit(self, source_patches: torch.Tensor, target_patches: torch.Tensor):
        device = source_patches.device
        d = source_patches.shape[1]
        eye = torch.eye(d, device=device, dtype=torch.float32)

        self.mu_s = source_patches.mean(dim=0, keepdim=True)
        self.mu_t = target_patches.mean(dim=0, keepdim=True)

        cs = torch.cov((source_patches - self.mu_s).T) + self.reg * eye
        ct = torch.cov((target_patches - self.mu_t).T) + self.reg * eye

        # Décomposition spectrale symétrique : Cs^(1/2) et Ct^(-1/2)
        eig_s, vec_s = torch.linalg.eigh(cs)
        eig_s = torch.clamp(eig_s, min=1e-6)
        self.color_s = vec_s @ torch.diag(torch.sqrt(eig_s)) @ vec_s.T

        eig_t, vec_t = torch.linalg.eigh(ct)
        eig_t = torch.clamp(eig_t, min=1e-6)
        self.whiten_t = vec_t @ torch.diag(1.0 / torch.sqrt(eig_t)) @ vec_t.T

    def transform(self, patches: torch.Tensor) -> torch.Tensor:
        centered = patches - self.mu_t
        return centered @ self.whiten_t @ self.color_s + self.mu_s


class AlignedPatchCore(ModularPatchCore):
    """Extension de ModularPatchCore supportant les 3 variantes de la Brique B2 : instance_norm, adabn, coral."""

    def __init__(self, align_mode: str = "instance_norm", **kwargs):
        super().__init__(**kwargs)
        assert align_mode in ("instance_norm", "adabn", "coral"), f"Mode inconnu: {align_mode}"
        self.align_mode = align_mode
        self.base_state_dict = copy.deepcopy(self.model.state_dict())
        self.coral: Optional[CoralAligner] = None

    def reset_backbone(self):
        self.model.load_state_dict(self.base_state_dict)
        self.model.eval()
        self.coral = None

    @torch.no_grad()
    def _forward_merged(self, x: torch.Tensor) -> torch.Tensor:
        feats = self.model(x)
        if self.align_mode == "instance_norm":
            feats = [apply_instance_norm_2d(f) for f in feats]

        smoothed = [F.avg_pool2d(f, kernel_size=3, stride=1, padding=1) for f in feats]
        if len(smoothed) > 1:
            target_h, target_w = smoothed[0].shape[-2:]
            resized = [smoothed[0]] + [
                F.interpolate(f, size=(target_h, target_w), mode="bilinear", align_corners=False)
                for f in smoothed[1:]
            ]
            return torch.cat(resized, dim=1)
        return smoothed[0]

    @torch.no_grad()
    def extract_patches(self, image_paths: List[Path], batch_size: int = 16) -> torch.Tensor:
        all_patches = []
        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i : i + batch_size]
            imgs = [self.transform(Image.open(p).convert("RGB")) for p in batch_paths]
            x = torch.stack(imgs).to(self.device)
            merged = self._forward_merged(x)
            b, c, h, w = merged.shape
            patches = merged.permute(0, 2, 3, 1).reshape(b * h * w, c).cpu()
            all_patches.append(patches)
        return torch.cat(all_patches, dim=0)

    def adapt_to_target(self, adapt_paths: List[Path], batch_size: int = 16):
        """Adapte B2 sur D_adapt (images saines non étiquetées du domaine cible)."""
        self.reset_backbone()
        if self.align_mode == "instance_norm":
            return  # Sans paramètre, appliqué dynamiquement à chaque image

        elif self.align_mode == "adabn":
            # Réinitialise et met à jour uniquement les statistiques BatchNorm sur D_adapt
            for m in self.model.modules():
                if isinstance(m, (nn.BatchNorm2d, nn.SyncBatchNorm)):
                    m.reset_running_stats()
                    m.momentum = None  # Moyenne cumulative exacte sur D_adapt
                    m.train()
            with torch.no_grad():
                for i in range(0, len(adapt_paths), batch_size):
                    imgs = [self.transform(Image.open(p).convert("RGB")) for p in adapt_paths[i : i + batch_size]]
                    x = torch.stack(imgs).to(self.device)
                    _ = self.model(x)
            self.model.eval()

        elif self.align_mode == "coral":
            target_patches = self.extract_patches(adapt_paths, batch_size=batch_size).to(self.device)
            self.coral = CoralAligner(reg=1e-2)
            self.coral.fit(self.memory_bank, target_patches)

    @torch.no_grad()
    def predict_batch(self, image_paths: List[Path], batch_size: int = 16) -> Tuple[np.ndarray, List[np.ndarray]]:
        scores = []
        maps = []
        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i : i + batch_size]
            imgs = [self.transform(Image.open(p).convert("RGB")) for p in batch_paths]
            x = torch.stack(imgs).to(self.device)
            merged = self._forward_merged(x)

            b, c, h, w = merged.shape
            patches = merged.permute(0, 2, 3, 1).reshape(b * h * w, c)

            if self.align_mode == "coral" and self.coral is not None:
                patches = self.coral.transform(patches)

            dists = torch.cdist(patches, self.memory_bank)
            knn_dists, _ = torch.topk(dists, k=self.num_neighbors, largest=False, dim=1)
            patch_scores = knn_dists[:, 0]

            patch_maps = patch_scores.reshape(b, h, w).cpu().numpy()
            for m in patch_maps:
                scores.append(float(m.max()))
                maps.append(m)

        return np.array(scores), maps


def run_b2_and_e4_experiments(
    modes: Tuple[str, ...] = ("instance_norm", "adabn", "coral"),
    shifts: Tuple[str, ...] = ("brightness", "contrast", "gamma", "color_temperature", "shading"),
    severity: int = 3,
    n_cal: int = 20,
    alpha: float = 0.10,
    seed: int = 42,
) -> pd.DataFrame:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    records = []
    rng = np.random.default_rng(seed)

    for mode in modes:
        print(f"\n==================== BRIQUE B2 : {mode.upper()} ====================")
        for category in CATEGORIES:
            t0 = time.time()
            d_model_files = load_split_list(category, "memory_train.txt")
            d_adapt_files = load_split_list(category, "target_adapt.txt")
            d_cal_files = load_split_list(category, "target_calibration.txt")
            test_manifest = load_split_list(category, "test_manifest.txt")

            train_paths = [RAW_ROOT / category / "train" / "good" / f for f in d_model_files]
            # Cache distinct uniquement pour instance_norm (car la mémoire source est aussi normalisée IN)
            cache_tag = f"{category}_clean_in" if mode == "instance_norm" else f"{category}_clean"

            model = AlignedPatchCore(align_mode=mode, layers=("layer2", "layer3"), coreset_ratio=0.1, seed=seed)
            model.fit(train_paths, cache_tag=cache_tag)

            # Seuil source sur D_cal propre (pour évaluer E2 : B2 seul sans B3)
            model.reset_backbone()
            clean_cal_paths = [RAW_ROOT / category / "train" / "good" / f for f in d_cal_files]
            clean_cal_scores, _ = model.predict_batch(clean_cal_paths)
            source_thresh = compute_split_conformal_threshold(clean_cal_scores, alpha=alpha)

            for shift in shifts:
                adapt_paths = [
                    PROC_ROOT / category / "train" / shift / f"severity_{severity}" / "good" / f
                    for f in d_adapt_files
                ]
                cal_paths = [
                    PROC_ROOT / category / "train" / shift / f"severity_{severity}" / "good" / f
                    for f in d_cal_files
                ]

                # 1. Adaptation B2 sur D_adapt
                model.adapt_to_target(adapt_paths)

                # 2. Évaluation sur D_test
                test_paths, y_true = [], []
                for rel_path in test_manifest:
                    defect_type, fname = rel_path.split("/")
                    y_true.append(0 if defect_type == "good" else 1)
                    test_paths.append(PROC_ROOT / category / "test" / shift / f"severity_{severity}" / defect_type / fname)

                y_true = np.array(y_true)
                y_scores, _ = model.predict_batch(test_paths)
                img_auroc = float(roc_auc_score(y_true, y_scores))

                # --- TEST 1 : E2 (PatchCore + B2 seul, seuil source) ---
                preds_e2 = (y_scores > source_thresh).astype(int)
                records.append({
                    "experiment": f"E2_B2_{mode}",
                    "b2_mode": mode,
                    "uses_b3": False,
                    "category": category,
                    "shift": shift,
                    "image_AUROC": round(img_auroc, 4),
                    "image_F1Score": round(float(f1_score(y_true, preds_e2, zero_division=0)), 4),
                    "normal_FPR": round(float(preds_e2[y_true == 0].mean()), 4),
                    "anomaly_recall": round(float(recall_score(y_true, preds_e2, zero_division=0)), 4),
                })

                # --- TEST 2 : E4 (PatchCore + B2 + B3, seuil calibré avec n=20) ---
                all_cal_scores, _ = model.predict_batch(cal_paths)
                sub_idx = rng.choice(len(all_cal_scores), size=min(n_cal, len(all_cal_scores)), replace=False)
                b3_thresh = compute_split_conformal_threshold(all_cal_scores[sub_idx], alpha=alpha)
                preds_e4 = (y_scores > b3_thresh).astype(int)

                records.append({
                    "experiment": f"E4_B2_{mode}_B3",
                    "b2_mode": mode,
                    "uses_b3": True,
                    "category": category,
                    "shift": shift,
                    "image_AUROC": round(img_auroc, 4),
                    "image_F1Score": round(float(f1_score(y_true, preds_e4, zero_division=0)), 4),
                    "normal_FPR": round(float(preds_e4[y_true == 0].mean()), 4),
                    "anomaly_recall": round(float(recall_score(y_true, preds_e4, zero_division=0)), 4),
                })

            print(f"  -> {category} ({mode}) terminé en {time.time() - t0:.1f}s")

    df = pd.DataFrame(records)
    out_path = RESULTS_DIR / "b2_and_e4_results.csv"
    df.to_csv(out_path, index=False)
    print(f"\n✅ Résultats E2(B2) et E4(B2+B3)sauvegardés dans : {out_path}")
    return df