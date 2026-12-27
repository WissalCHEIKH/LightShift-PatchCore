# Protocole commun d'évaluation

Ce document décrit comment Vanilla PatchCore, B3, B2 et B2+B3 sont réévalués **sur les mêmes
images, avec le même extracteur et le même calcul de seuil et de métriques**. Tous les réglages
sont dans [`configs/protocol.yaml`](../configs/protocol.yaml) ; le code est dans
[`src/protocol/`](../src/protocol).

## 1. Partitions figées avant toute augmentation

Les partitions sont faites **par image d'origine**, avant toute transformation de lumière. Une
même image ne peut donc jamais se retrouver, sous deux éclairages différents, dans deux rôles.

| Rôle | Source MVTec | Part | Sert à |
|---|---|---|---|
| `bank` | `train/good` | 60 % | Mémoire de patchs de PatchCore (coreset 10 %) |
| `adapt` | `train/good` | 20 % | Statistiques cibles de B2 (AdaBN, CORAL), sans étiquette |
| `calibration` | `train/good` | 20 % | Limite de décision B3 (images normales uniquement) |
| `validation` | `test` | 30 % | Choix de la méthode, **seul** endroit où l'on compare les méthodes |
| `test` | `test` | 70 % | Résultats finaux, consulté une seule fois |

- Le découpage `test` → `validation`/`test` est stratifié par type de défaut (et `good`).
- Trois graines (42, 123, 456) donnent trois partitions différentes. La graine change à la fois
  la partition et le coreset ; les écarts-types entre graines mélangent donc ces deux sources.
- Chaque fichier est identifié par son **SHA-256** ; `manifest.json` donne une empreinte par
  partition. `python -m src.protocol.splits --verify` relit les fichiers et échoue si une image
  apparaît dans deux rôles ou si un fichier a changé.
- Taille de calibration : environ 44 (metal_nut), 64 (screw), 43 (transistor) et 56 (carpet) images, au-dessus
  du minimum de 19 images qu'exige α = 5 % et des 9 qu'exige α = 10 %.

```bash
python -m src.protocol.splits                # écrit data/splits/seed_<s>/<catégorie>.csv
python -m src.protocol.splits --verify       # contrôle disjonction + empreintes
```

## 2. Éclairages

Les 5 transformations du membre 1 (`src/augmentation/lighting_shifts.py`) × 3 intensités, plus
la lumière d'origine : 16 conditions. Elles sont appliquées **à la volée, après le
redimensionnement à 256 px**, de façon déterministe. Les images de `bank` ne sont jamais
transformées. Toutes les images sont en 256 px : on ne mélange plus 224 et 256 px.

## 3. Un seul extracteur : Vanilla, B2 (quatre variantes) et B1

PatchCore : WideResNet50-2 (poids torchvision `wide_resnet50_2.tv_in1k`, comme PatchCore et
anomalib), couches 2 et 3, moyenne 3×3, coreset glouton à 10 % (projection aléatoire 128),
score image = distance maximale au plus proche voisin, carte lissée (σ = 4).

| Variante | Ce qui change | Adaptation |
|---|---|---|
| `vanilla` | rien | aucune |
| `instance_norm` | normalisation par instance des caractéristiques | aucune |
| `adabn` | la mémoire est construite avec des statistiques de BatchNorm **estimées sur les images de `bank`** ; sous une nouvelle lumière, ces statistiques sont réestimées sur `adapt` | `adapt` éclairé |
| `coral` | les patchs cibles sont recolorés vers les moments source (moyenne, covariance) **de tous les patchs de `bank`, avant coreset** | `adapt` éclairé |
| `flatfield` | image divisée par sa version très floue (exploratoire, pensé pour l'ombrage) | aucune |
| `b1` | **B1** : la banque est construite sur les images de `bank` **et** 2 copies de chacune à éclairage aléatoire (5 familles, paramètres continus, ombrage dans une direction quelconque) ; le coreset garde **exactement autant de patchs que Vanilla** | aucune |
| `b1_coral` | B1 puis CORAL : les patchs cibles sont alignés sur les moments de la banque B1 | `adapt` éclairé |

Différences avec la première version de B2 (`src/methods/b2_feature_alignment.py`) : AdaBN y
construisait la mémoire avec les statistiques ImageNet et réestimait des statistiques MVTec sous
la lumière cible, ce qui mélange changement de domaine et changement de lumière. CORAL y prenait
le coreset comme source, qui ne représente pas la distribution des patchs normaux.

## 4. Méthodes comparées et décision

Pour chaque variante `X` : `B2-X` garde la limite apprise sous la lumière d'origine, `B2-X+B3`
recalcule la limite sous la lumière cible. De même `B1`, `B1+B3`, `B1+B2-CORAL`, `B1+B2-CORAL+B3`.
`Vanilla` et `B3` utilisent le même modèle Vanilla.

**Budget égal pour B1** : B1 voit 3 fois plus de patchs à la construction, mais n'en garde pas plus que
Vanilla. Un gain de B1 ne peut donc pas venir d'une mémoire plus grande (sujet §5). Les augmentations
ressemblent aux éclairages testés : l'ablation `b1_lofo` refait B1 **sans la famille testée** pour
mesurer ce qu'il apporte sur un éclairage jamais vu.

Limite B3 (calibration conforme scindée) : avec `n` scores de calibration normaux,
`k = ⌈(n+1)(1−α)⌉`, limite = k-ième plus petit score ; décision « anomalie » si score > limite.
α = 0,10. Sans changement de lumière, cela garantit un taux de fausses alertes ≤ α en moyenne.

**Choix de la méthode, fixé avant de regarder le test** : sur la validation, sous éclairage
modifié, la méthode de F1 moyen maximal parmi celles dont le FPR moyen est ≤ α + 0,05.
L'« Oracle » (meilleure limite a posteriori sur le test) n'est qu'un diagnostic, jamais choisi.

## 5. Métriques et intervalles

- Image : **rappel** et **FPR toujours ensemble**, précision, F1, AUROC, **AP**, F1 oracle (diagnostic),
  **écart de calibration** FPR − α, **FPR à rappel 90 %** (comparaison à rappel égal, diagnostic).
- Pixel : **AU-PRO** jusqu'à un FPR pixel de 30 % (par région connexe), AUROC pixel.
- Moyenne par (catégorie, éclairage), puis par graine, puis moyenne ± écart-type sur 3 graines.
- Intervalles à 95 % : bootstrap **apparié** (2000 tirages) qui rééchantillonne les mêmes images
  pour toutes les méthodes, normales et défauts séparément, limites fixes. Écarts appariés entre
  la méthode retenue, B3 et Vanilla.
- Tests appariés : Wilcoxon signé sur les écarts bloc par bloc (graine × catégorie × éclairage modifié),
  8 comparaisons fixées à l'avance, correction de Holm (`paired_tests.csv`). Ils complètent le bootstrap.
- QR4 : effet de `n` (0, 1, 5, 10, 20, 30, 40, 50) sur la limite B3 ; n = 0 garde la limite d'origine ;
  les grands n ne sont possibles que pour les catégories qui ont assez d'images de calibration.
- QR5 : latence p50/p95 par image (5 passages d'échauffement, 30 mesures), taille de la banque,
  temps d'adaptation B2 et de calibration B3, pic mémoire GPU par catégorie et pic de RAM du processus ;
  même mesure sur processeur avec les artefacts (`python -m src.protocol.latency_cpu`, `costs_cpu.csv`).
- QR6 : rappel par type de défaut, avec les anomalies logiques marquées (`metal_nut/flip`,
  `transistor/misplaced`, hypothèse H9) ; décalages non photométriques flou et perspective (3 intensités,
  graine 42, `results/protocol_qr6`, hypothèse H8), analysés par le même script.
- QR1 : dérive des statistiques de canal (moyenne, écart-type) de chaque couche entre l'éclairage
  d'origine et la condition (`feature_drift.csv`), corrélée (Spearman) à la baisse d'AUROC, de F1 et d'AU-PRO.
- QR2 : AUROC (classement) contre F1 au seuil source, F1 de B3 et F1 oracle (calibration), par éclairage.
- Limite de B3 (échangeabilité) : limite calibrée sous l'intensité 1, appliquée aux intensités 2 et 3.
- Résultats défavorables : liste automatique des cas où la méthode retenue fait moins bien que Vanilla ou B3.
- Un exemple est recalculé à la main dans le rapport (limite, VP, FP, VN, FN, rappel, F1).

## 6. Ablations du sujet (§4.5)

`python -m src.protocol.ablations`, sur la **validation** (graine 42, intensité 3), jamais sur le test :

| Ablation | Réglages |
|---|---|
| Couches | layer2 seule, layer3 seule, layer2 + layer3 |
| Coreset | 1 %, 10 %, 25 %, chacun avec et sans B1, à budget égal |
| Images cibles pour B2 | n = 1, 5, 10, 20, toutes (AdaBN et CORAL) |
| Augmentations de B1 | une famille à la fois |
| B1 sans la famille testée | 5 banques, chacune évaluée sur la famille retirée |

## 7. Lancer

Le notebook [`notebooks/protocole_kaggle.ipynb`](../notebooks/protocole_kaggle.ipynb) fait tout
sur Kaggle (GPU + Internet + dataset MVTec AD) : partitions, expériences, analyse, archives.

```bash
pip install -r requirements-protocol.txt
python -m src.protocol.splits --verify
python -m src.protocol.run_protocol --artifacts          # --quick : graine 42, intensité 3
python -m src.protocol.analyze_protocol                  # → results/protocol/summary/REPORT.md
python -m src.protocol.ablations                         # → results/protocol/ablations/ABLATIONS.md
python -m src.protocol.ablations_summary                 # → résumé sur toutes les catégories (ABLATIONS_TOUTES_CATEGORIES.md)
python -m src.protocol.reproduction                      # → GO/NO-GO 1 : Vanilla d'origine contre les valeurs publiées
python -m src.protocol.mlflow_log                        # → suivi MLflow (mlruns/), puis mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db
python -m src.protocol.run_protocol --seeds 42 --variants dua --b1-variants --out results/protocol_dua   # DUA (CVPR 2022)
python -m src.protocol.stfpm --seed 42                   # STFPM : modèle de nature différente (§4.3 du sujet)
python -m src.protocol.comparisons                       # → results/comparaisons/COMPARAISONS.md
python -m src.protocol.run_protocol --seeds 42 --shifts blur perspective --variants instance_norm --b1-variants --out results/protocol_qr6   # QR6
python -m src.protocol.analyze_protocol --results results/protocol_qr6 && python -m src.protocol.analyze_protocol
python -m src.protocol.latency_cpu --data-root data/raw/mvtec_anomaly_detection   # QR5 sur processeur
python -m src.protocol.run_protocol --seeds 42 --categories bottle tile wood --variants instance_norm --b1-variants --out results/protocol_extra
python -m src.protocol.analyze_protocol --results results/protocol_extra --fixed-method "B2-Instance Norm+B3"   # H10, méthode figée
```

Sorties : `scores.csv.gz` (un score par image, méthode et éclairage), `pixel_metrics.csv`,
`costs.csv`, `run_info.json` (configuration, empreintes, versions, commit, GPU) et, dans
`summary/`, les tableaux, les figures, `study_summary.json` (lu par l'interface) et `REPORT.md`.

## 8. Garde-fous testés (`tests/protocol/`)

Sur un faux MVTec généré : partitions disjointes et reproductibles, empreintes stables, mêmes
images pour toutes les méthodes, Vanilla et B3 de même AUROC (même modèle), limite Vanilla prise
sur la calibration source, comptes recalculables, sélection qui ne lit jamais le test, et
**l'application en mode `protocol` qui retrouve exactement les scores et les limites de
l'expérience**, y compris pour B1 et B1+B2-CORAL ; B1 garde autant de patchs que Vanilla ; chaque
ablation produit ses lignes ; augmentations B1 reproductibles.
