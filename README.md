<p align="center"><img src="docs/images/logo_lightshift_complet.svg" alt="LightShift-PatchCore" width="420"></p>

# LightShift-PatchCore

Détection d'anomalies industrielles (PatchCore, MVTec AD) **robuste aux changements d'éclairage**.
Groupe EQ09 — Tourabi Radwa, Wissal Cheikh, Salma Bouziane Ouaritini — module ML, S9.

Sous une nouvelle lumière, PatchCore voit des pièces saines comme suspectes : le score monte,
la limite apprise sous l'ancienne lumière ne convient plus, et les fausses alertes explosent.
Le projet compare deux leviers et leur combinaison :

- **B3** : garder le modèle et recalculer la limite pour la nouvelle lumière, à partir de
  quelques pièces saines (calibration conforme) ;
- **B2** : aligner les caractéristiques pour que le score dérive moins (Instance Norm, AdaBN,
  CORAL, Flat-field) ;
- **B2+B3** : les deux ;
- **B1** : construire la mémoire avec des images saines déjà éclairées de plusieurs façons, **à mémoire égale** ;
  seul et combiné avec B2 et B3.

![Démo avec les vrais modèles : un écrou sain rejeté par le modèle d'origine sous lumière jaune, conforme avec B3 et LightShift](docs/images/demo.gif)

🎥 **Démo de l'application avec les vrais modèles (5 min 40)** : [`docs/video/LightShift-PatchCore-demo-vrais-modeles.mp4`](docs/video/LightShift-PatchCore-demo-vrais-modeles.mp4).
Écrou, vis et transistor sur de vraies photos MVTec AD : fausse alerte du modèle d'origine, correction par B3 et LightShift, vrais défauts,
envoi d'une photo, recalibration, dérive, historique, surveillance et résultats. Enregistrée automatiquement par `scripts/enregistrer_demo.py`.

✅ **L'application redonne les scores de l'étude** : `python -m src.protocol.verify_app` envoie de vraies photos à l'API et compare avec le
protocole ; 144 analyses sur 144 identiques (écrou, vis, transistor), écart relatif maximal 9,1 × 10⁻⁶.

🎬 **Vidéo explicative (3 min)** : [`docs/video/LightShift-PatchCore-explication.mp4`](docs/video/LightShift-PatchCore-explication.mp4),
le projet de la chaîne d'usine jusqu'aux métriques.

## Statut

| Partie | État |
|---|---|
| Baseline exploratoire (anomalib, 45 configurations) | Fait — [`docs/BASELINE.md`](docs/BASELINE.md). Ses F1 ne sont pas indépendants : la validation anomalib utilisait le test |
| Protocole commun (partitions figées, mêmes images pour toutes les méthodes) | Fait — [`docs/PROTOCOLE.md`](docs/PROTOCOLE.md) |
| Hypothèses écrites **avant** les expériences | [`docs/HYPOTHESES.md`](docs/HYPOTHESES.md) |
| Réévaluation Vanilla, B3, B1, B2 et leurs combinaisons sur MVTec AD (3 graines, 4 catégories) + ablations du sujet | **Fait** sur Kaggle (GPU Tesla T4, commit `d3cd892`) — résultats : [`results/protocol/summary/REPORT.md`](results/protocol/summary/REPORT.md) ; guide : [`docs/REPRODUIRE.md`](docs/REPRODUIRE.md) |
| Application (API + interface) branchée sur les modèles de l'étude | Prête — [`app/README.md`](app/README.md) |
| Réponses aux retours de l'évaluation | [`docs/REPONSES_EVALUATION.md`](docs/REPONSES_EVALUATION.md) |

## Résultats

Test, 15 éclairages modifiés, **3 graines (42, 123, 456)**, 4 catégories, α = 0,10. Intervalles
bootstrap appariés à 95 %. Méthode retenue **sur la validation** avant de lire le test :
**B2-Instance Norm + B3** (appelée LightShift dans l'application). Tableau complet, moyennes ± écart-type
entre graines et toutes les analyses : [`results/protocol/summary/REPORT.md`](results/protocol/summary/REPORT.md).

| Méthode | Rappel | Fausses alertes (FPR) | F1 | ΔF1 vs Vanilla |
|---|---|---|---|---|
| Vanilla | 0,989 [0,987 ; 0,991] | 0,562 [0,552 ; 0,573] | 0,881 [0,878 ; 0,883] | – |
| B3 | 0,927 [0,923 ; 0,931] | 0,226 [0,215 ; 0,238] | 0,910 [0,906 ; 0,913] | +0,029 [0,025 ; 0,032] |
| **B2-Instance Norm + B3** | 0,931 [0,926 ; 0,935] | **0,093** [0,084 ; 0,102] | **0,936** [0,932 ; 0,940] | +0,056 [0,051 ; 0,059] |
| B2-CORAL + B3 | 0,931 [0,927 ; 0,935] | 0,210 [0,199 ; 0,222] | 0,917 [0,914 ; 0,921] | +0,037 [0,033 ; 0,040] |
| B1 + B3 | 0,926 [0,922 ; 0,930] | 0,223 [0,212 ; 0,235] | 0,907 [0,903 ; 0,911] | +0,026 [0,022 ; 0,029] |
| B2-AdaBN + B3 | 0,844 [0,839 ; 0,850] | 0,236 [0,227 ; 0,245] | 0,851 [0,846 ; 0,856] | −0,029 [−0,035 ; −0,025] |

![Rappel contre fausses alertes, toutes les méthodes](results/protocol/summary/fig_recall_vs_fpr.png)

**Jalons GO/NO-GO du sujet**

| Jalon | Critère du sujet | Verdict |
|---|---|---|
| GO/NO-GO 1 | PatchCore reproduit sur 3 catégories à ± 1 point des valeurs publiées | **GO** : carpet +0,1, metal_nut −0,3, transistor −0,2 point ; screw −3,9 (banque réduite à 60 % des images) — [`REPRODUCTION_PATCHCORE.md`](results/protocol/summary/REPRODUCTION_PATCHCORE.md) |
| GO/NO-GO 2 | Au moins une brique améliore la métrique cible | **GO** : B2-Instance Norm + B3, ΔF1 = +0,056 face à Vanilla et +0,026 face à B3 seul, intervalles au-dessus de 0 |
| GO/NO-GO 3 | Reproduction par une équipe paire | **Pas fait** : le guide est prêt ([`docs/REPRODUIRE.md`](docs/REPRODUIRE.md)) |

Ce qu'il faut retenir :

- **Le problème est surtout la limite (QR2).** L'AUROC de Vanilla ne baisse que de 0,003 à 0,029 selon la
  famille d'éclairage (0,980 → 0,959 en moyenne), mais sa limite d'origine donne 56 % de fausses alertes
  (20 % sous la lumière d'origine).
- **B3 aide mais ne tient pas α** (22,6 % de FPR) ; la méthode retenue descend à **9,3 %**, pour un rappel de
  93,1 % (−5,8 points face à Vanilla). Son gain sur B3 seul est établi : ΔF1 = +0,026 [0,022 ; 0,030].
- **QR1** : la dérive des statistiques de canal est corrélée à la baisse (ρ = 0,53 pour le F1, 0,41 pour l'AUROC).
- **Localisation** : AU-PRO de Vanilla 0,946 → 0,920 sous éclairage modifié ; CORAL et B1 + CORAL gardent 0,943 à 0,945.
- **QR4** : sans recalibrer (n = 0), la méthode retenue garde 38 % de FPR ; 1 à 5 images donnent une limite
  infinie ; à n = 20, le 90ᵉ centile du FPR reste à 0,50 pour B3 seul, 0,21 pour la méthode retenue.
- **Tests appariés** (Wilcoxon sur les 180 blocs, correction de Holm) : les 8 écarts testés, dont le gain de la
  méthode retenue sur B3 (F1 meilleur dans 71 % des blocs, FPR plus bas dans 86 %), ont p < 0,001.
- **Comparaisons du sujet (§4.3)**, graine 42 : la méthode retenue (F1 0,938) dépasse DUA, méthode d'adaptation
  récente (0,885 ; 0,820 avec B3), et STFPM, modèle élève-professeur (0,785 ; 0,655 avec B3), intervalles hors de 0
  (`results/comparaisons/COMPARAISONS.md`).
- **Généralisation** (méthode figée, sans nouveau réglage) sur bottle, tile et wood, jamais utilisées : FPR 0,701 → 0,090,
  F1 0,978 contre 0,953 pour B3 seul (ΔF1 +0,025 [+0,019 ; +0,031]) ; H10 non réfutée.
- **QR6, anomalies logiques** : l'hypothèse H9 est réfutée ; l'écrou retourné reste trouvé à 100 %, le transistor
  déplacé à 91,4 % contre 93,4 % pour les autres défauts du transistor. **Flou et perspective** (graine 42) : ces
  décalages cassent le classement (AUROC de Vanilla 0,989 → 0,774 sous flou, 0,893 sous perspective) ; Instance Norm aide quand
  même (+0,066 et +0,076 d'AUROC à l'intensité 3 : H8 réfutée) mais ne rattrape pas la perte (rappel 0,650 sous flou).
- **Limite de B3** : calibrée sous l'intensité 1 puis utilisée sous l'intensité 3, B3 atteint 0,87 de FPR (0,23 si
  on recalibre) : il faut recalibrer à chaque changement de lumière.
- **Résultats défavorables** : AdaBN dégrade les résultats ; Flat-field n'aide pas et coûte +24 % de latence ;
  la méthode retenue manque plus de défauts que B3 sur `transistor` (gamma) ; les rayures de `screw` restent
  mal détectées sous ombrage.
- **B1** à mémoire égale : +0,008 d'AUROC sur le test ; sans la famille testée dans ses augmentations, son
  gain sur la validation diminue (+0,023 → +0,013) mais reste positif.
- **Coûts** : environ 38 ms par image (p95 40 ms) pour toutes les variantes sauf Flat-field ; B1 coûte
  ×3 à la construction (184 s contre 62 s), rien à l'inférence.
- **Hypothèses écrites avant** : verdict à la fin de [`docs/HYPOTHESES.md`](docs/HYPOTHESES.md) — 4 confirmées,
  2 confirmées ou réfutées en partie, 3 réfutées (par exemple B3 seul ne tient pas α, et 20 images de calibration ne
  suffisent pas à le stabiliser), 1 non tranchée. Le tableau d'origine n'a pas été modifié.
- **Ablations** (validation, 4 catégories) : [`results/protocol/ablations/ABLATIONS_TOUTES_CATEGORIES.md`](results/protocol/ablations/ABLATIONS_TOUTES_CATEGORIES.md).
  Les couches 2 + 3 réunies classent mieux que chacune seule ; la taille du coreset change peu Vanilla, alors que B1
  gagne 2 à 3 points d'AUROC à 10 et 25 % ; CORAL a besoin d'environ 20 images cibles pour dépasser Vanilla.

Référence historique (baseline anomalib, seuils non indépendants) : AUROC image moyenne
0,951 sous ombrage et 0,951 sous température de couleur, contre 0,983 sous variation de
luminosité ; `screw` est la catégorie la plus touchée. Détails dans [`docs/BASELINE.md`](docs/BASELINE.md).

## Protocole en bref

1. **Partitions figées avant augmentation**, par image d'origine : `train/good` → mémoire 60 % /
   adaptation 20 % / calibration 20 % ; `test` → validation 30 % / test 70 % (stratifié par défaut).
   SHA-256 par fichier, manifeste, vérification automatique qu'aucune image n'a deux rôles.
2. **Même modèle pour tous** : WRN50-2 (couches 2 et 3), 256 px, coreset 10 % ; B1 garde autant de patchs que Vanilla.
3. **15 éclairages** (5 transformations × 3 intensités) appliqués après redimensionnement, plus la lumière d'origine.
4. **Limite conforme** avec α = 0,10 sur 43 à 64 images normales de calibration (minimum 9 pour α = 10 %, 19 pour α = 5 %).
   Catégories : metal_nut, screw, transistor (objets) et carpet (texture).
5. **Choix de la méthode sur la validation**, par une règle écrite avant : meilleur F1 parmi les méthodes dont le FPR ≤ α + 0,05. Le test n'est lu qu'à la fin.

## Lancer

```bash
# Application avec les vrais modèles (artefacts du protocole dans results/protocol/artifacts, processeur suffisant)
pip install -r requirements-app.txt -r requirements-protocol.txt
MODEL_BACKEND=protocol MVTEC_ROOT=data/raw/mvtec_anomaly_detection python -m uvicorn app.api.main:app   # http://localhost:8000
python -m src.protocol.verify_app --data-root data/raw/mvtec_anomaly_detection     # mêmes scores que l'étude ?
python scripts/enregistrer_demo.py --long --no-captions --url http://localhost:8000 # vidéo de démo + captures

# Sans les artefacts ni le dataset, la même application démarre en mode démonstration (pièces dessinées)
python -m uvicorn app.api.main:app

# Protocole commun (GPU conseillé ; le notebook Kaggle fait tout)
pip install -r requirements-protocol.txt
python -m src.protocol.splits --verify
python -m src.protocol.run_protocol --artifacts
python -m src.protocol.analyze_protocol
python -m src.protocol.ablations

# QR6 : flou et perspective (même protocole), repris dans la section 16 du rapport principal
python -m src.protocol.run_protocol --seeds 42 --shifts blur perspective --variants instance_norm --b1-variants --out results/protocol_qr6
python -m src.protocol.analyze_protocol --results results/protocol_qr6 && python -m src.protocol.analyze_protocol

# 3 nouvelles catégories (bottle, tile, wood), méthode figée, section 17 du rapport principal (hypothèse H10)
python -m src.protocol.run_protocol --seeds 42 --categories bottle tile wood --variants instance_norm --b1-variants --out results/protocol_extra
python -m src.protocol.analyze_protocol --results results/protocol_extra --fixed-method "B2-Instance Norm+B3" && python -m src.protocol.analyze_protocol

# QR5 sur processeur, avec les vrais modèles (repris dans le tableau des coûts)
python -m src.protocol.latency_cpu --data-root data/raw/mvtec_anomaly_detection

# Suivi MLflow : un run par méthode et par graine (réglages, métriques, figures, commit du calcul)
pip install mlflow
python -m src.protocol.mlflow_log                          # → mlruns/ (refait depuis results/ à chaque lancement)
mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db   # http://localhost:5000

# Application sur les modèles de l'étude
MODEL_BACKEND=protocol MVTEC_ROOT=data/raw/mvtec_anomaly_detection python -m uvicorn app.api.main:app

# Tests (les tests du protocole sont ignorés si torch n'est pas installé)
python -m pytest -q
```

Docker : `docker compose up --build` (démo) ; `INSTALL_PROTOCOL=true MODEL_BACKEND=protocol docker compose up --build` pour les modèles de l'étude.
Sans rien installer : bouton **Code → Codespaces** sur GitHub.

## L'interface

Un banc d'inspection : on pose une pièce (ou on glisse une photo), on change la lumière de
l'atelier et on lit le verdict. Les **trois méthodes sont comparées sur la même pièce**
(modèle d'origine, B3, LightShift), la **vue de dérive** montre score ÷ limite pour les 15
lumières, et la section **« Ce que montre l'étude »** affiche les vrais résultats du protocole
(rien tant qu'ils n'existent pas).

| | |
|---|---|
| ![Les trois méthodes sur la même pièce](docs/images/04-comparaison-cote-a-cote.jpg) | ![Vue de dérive](docs/images/05-derive-des-scores.jpg) |

| Historique des inspections | Surveillance du service |
|---|---|
| ![Historique des inspections](docs/images/06-historique.jpg) | ![Surveillance du service](docs/images/07-surveillance.jpg) |

| Recalibration B3 (11 pièces saines) | Résultats de l'étude |
|---|---|
| ![Recalibration B3](docs/images/03b-recalibration.jpg) | ![Résultats de l'étude](docs/images/08-resultats-etude.jpg) |


## Organisation du dépôt

```text
configs/protocol.yaml        réglages du protocole commun
src/augmentation/            transformations de lumière (membre 1)
src/methods/                 premières versions de B2/B3 (membre 2)
src/protocol/                protocole commun : partitions, PatchCore, B1/B2/B3, métriques, rapport, ablations
notebooks/protocole_colab.ipynb    exécution complète sur Google Colab (GPU gratuit)
notebooks/protocole_kaggle.ipynb   exécution complète sur Kaggle
app/                         API FastAPI + interface web (membre 3)
tests/                       tests de l'application et du protocole
docs/                        protocole, données (DONNEES.md), journal d'expériences (JOURNAL.md), hypothèses,
                             MVTec AD 2, reproduction, réponses à l'évaluation, baseline, contrat d'API, vidéo
notebooks/mvtec_ad2_kaggle.ipynb   validation sous vrais éclairages (MVTec AD 2) sur Kaggle
```

## Limites

Quatre catégories (trois objets, une texture) ; éclairages synthétiques dans l'étude principale ; sous
**éclairage réel (MVTec AD 2, 2 catégories, 1 graine), aucune de nos briques n'aide** : B2-Instance Norm fait
perdre des défauts (ΔF1 = −0,113 [−0,190 ; −0,039]), B1 aussi (−0,045), Vanilla reste le meilleur ; nos gains
valent pour des changements de lumière globaux (`docs/MVTEC_AD2.md`) ; les graines font varier à la fois le découpage et le
coreset ; les 15 éclairages réutilisent les mêmes images d'origine ; les augmentations de B1
ressemblent aux éclairages testés (d'où l'ablation « sans la famille testée ») ; pas encore de
comparaison avec un autre type de modèle (EfficientAD, Reverse Distillation) ni d'adaptateur B4.

## Références

- Roth et al., *Towards Total Recall in Industrial Anomaly Detection* (PatchCore), CVPR 2022.
- Bergmann et al., *MVTec AD*, CVPR 2019.
- Angelopoulos & Bates, *A Gentle Introduction to Conformal Prediction*, 2021.
- Li et al., *Revisiting Batch Normalization for Practical Domain Adaptation* (AdaBN), 2016.
- Sun & Saenko, *Deep CORAL*, ECCV 2016.
- Heckler-Kram et al., *The MVTec AD 2 Dataset*, IJCV 2026.

## Rapport

L'article demandé par le sujet ([`docs/rapport/article_LightShift_PatchCore.pdf`](docs/rapport/article_LightShift_PatchCore.pdf), 7 pages en deux colonnes) et le rapport détaillé (57 pages), avec leurs sources LaTeX, sont dans [`docs/rapport/`](docs/rapport/).
