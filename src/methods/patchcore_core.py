from pathlib import Path
from typing import List, Tuple, Optional
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F
from torchvision import transforms
import timm

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


class ModularPatchCore:
    def __init__(
        self,
        backbone_name: str = "wide_resnet50_2",
        layers: Tuple[str, ...] = ("layer2", "layer3"),
        coreset_ratio: float = 0.1,
        num_neighbors: int = 9,
        image_size: int = 224,
        seed: int = 42,
        cache_dir: Optional[str] = "results/member2/cache",
    ):
        self.backbone_name = backbone_name
        self.layers = layers
        self.coreset_ratio = coreset_ratio
        self.num_neighbors = num_neighbors
        self.image_size = image_size
        self.seed = seed
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.model = timm.create_model(
            backbone_name,
            pretrained=True,
            features_only=True,
            out_indices=[2, 3] if layers == ("layer2", "layer3") else ([2] if layers == ("layer2",) else [3]),
        ).to(self.device)
        self.model.eval()

        self.transform = transforms.Compose([
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ])

        self.memory_bank: Optional[torch.Tensor] = None

    @torch.no_grad()
    def extract_patches(self, image_paths: List[Path], batch_size: int = 16) -> torch.Tensor:
        all_patches = []
        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i : i + batch_size]
            imgs = [self.transform(Image.open(p).convert("RGB")) for p in batch_paths]
            x = torch.stack(imgs).to(self.device)

            feats = self.model(x)
            # Local neighborhood averaging (patch size 3x3)
            smoothed = [F.avg_pool2d(f, kernel_size=3, stride=1, padding=1) for f in feats]

            if len(smoothed) > 1:
                target_h, target_w = smoothed[0].shape[-2:]
                resized = [smoothed[0]] + [
                    F.interpolate(f, size=(target_h, target_w), mode="bilinear", align_corners=False)
                    for f in smoothed[1:]
                ]
                merged = torch.cat(resized, dim=1)
            else:
                merged = smoothed[0]

            # (B, C, H, W) -> (B * H * W, C)
            b, c, h, w = merged.shape
            patches = merged.permute(0, 2, 3, 1).reshape(b * h * w, c).cpu()
            all_patches.append(patches)

        return torch.cat(all_patches, dim=0)

    def _greedy_coreset(self, features: torch.Tensor, target_k: int) -> torch.Tensor:
        """Fast approximate greedy coreset subsampling on CPU."""
        n = features.shape[0]
        if target_k >= n:
            return features

        rng = np.random.default_rng(self.seed)
        # Random projection to 128D for fast distance computation during coreset selection
        proj = torch.from_numpy(rng.standard_normal((features.shape[1], 128)).astype(np.float32))
        proj_feats = features @ proj

        first_idx = int(rng.integers(0, n))
        selected = [first_idx]
        min_dists = torch.cdist(proj_feats, proj_feats[first_idx : first_idx + 1]).squeeze(1)

        for _ in range(1, target_k):
            next_idx = int(torch.argmax(min_dists).item())
            selected.append(next_idx)
            new_dists = torch.cdist(proj_feats, proj_feats[next_idx : next_idx + 1]).squeeze(1)
            min_dists = torch.minimum(min_dists, new_dists)

        return features[selected]

    def fit(self, train_paths: List[Path], cache_tag: Optional[str] = None):
        layer_str = "_".join(self.layers)
        cache_file = None
        if self.cache_dir and cache_tag:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file = self.cache_dir / f"{cache_tag}_{layer_str}_r{self.coreset_ratio}.pt"
            if cache_file.exists():
                self.memory_bank = torch.load(cache_file, map_location=self.device)
                print(f"⚡ Mémoire chargée depuis le cache ({self.memory_bank.shape[0]} patchs) en 0.1s !")
                return

        patches = self.extract_patches(train_paths)
        target_k = max(1, int(len(patches) * self.coreset_ratio))
        coreset = self._greedy_coreset(patches, target_k)
        self.memory_bank = coreset.to(self.device)

        if cache_file:
            torch.save(coreset, cache_file)
            print(f"💾 Mémoire construite ({coreset.shape[0]} patchs) et sauvegardée dans {cache_file}")

    @torch.no_grad()
    def predict_batch(self, image_paths: List[Path], batch_size: int = 16) -> Tuple[np.ndarray, List[np.ndarray]]:
        """Score un lot complet d'images d'un seul coup (beaucoup plus rapide que image par image)."""
        scores = []
        maps = []
        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i : i + batch_size]
            imgs = [self.transform(Image.open(p).convert("RGB")) for p in batch_paths]
            x = torch.stack(imgs).to(self.device)

            feats = self.model(x)
            smoothed = [F.avg_pool2d(f, kernel_size=3, stride=1, padding=1) for f in feats]
            if len(smoothed) > 1:
                target_h, target_w = smoothed[0].shape[-2:]
                resized = [smoothed[0]] + [
                    F.interpolate(f, size=(target_h, target_w), mode="bilinear", align_corners=False)
                    for f in smoothed[1:]
                ]
                merged = torch.cat(resized, dim=1)
            else:
                merged = smoothed[0]

            b, c, h, w = merged.shape
            patches = merged.permute(0, 2, 3, 1).reshape(b * h * w, c)

            # Distance rapide vers toute la banque mémoire
            dists = torch.cdist(patches, self.memory_bank)
            knn_dists, _ = torch.topk(dists, k=self.num_neighbors, largest=False, dim=1)
            patch_scores = knn_dists[:, 0]  # Plus proche voisin (standard PatchCore)

            patch_maps = patch_scores.reshape(b, h, w).cpu().numpy()
            for m in patch_maps:
                scores.append(float(m.max()))
                maps.append(m)

        return np.array(scores), maps

    def predict_image(self, image_path: Path) -> Tuple[float, np.ndarray]:
        scores, maps = self.predict_batch([image_path], batch_size=1)
        return float(scores[0]), maps[0]