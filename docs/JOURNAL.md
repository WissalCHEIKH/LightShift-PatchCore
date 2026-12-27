# Journal d'expériences

Ce qui a été lancé, quand, par qui, et où lire le résultat. Reconstruit à partir de l'historique Git
du dépôt et des fichiers `run_info.json` écrits par chaque calcul ; les chiffres viennent des fichiers
cités, pas de mémoire. Les entrées les plus récentes sont en bas.

## 21 novembre 2026 : baseline exploratoire (Wissal Cheikh)

- PatchCore avec anomalib sur `metal_nut`, `screw`, `transistor`, puis évaluation sous éclairages modifiés.
- Résultat : AUROC image 0,996 / 0,969 / 0,991 sous l'éclairage d'origine (`results/baseline_metrics.csv`).
- Limite connue, relevée ensuite par l'évaluation : seuils calibrés sur le test. Gardé comme document
  historique (`docs/BASELINE.md`) ; remplacé par le protocole commun du 26 décembre.

## 22 novembre 2026 : application, première version (Salma Bouziane Ouaritini)

- API FastAPI (`/predict`, `/calibrate`, `/health`, `/metrics`), interface « banc d'inspection », comparaison
  côte à côte, vue de dérive, latence p50 / p95, Docker, CI GitHub Actions.
- Testée sur un mini-PatchCore de démonstration : pas encore de résultat scientifique.

## 9 décembre 2026 : méthodes (Radwa Tourabi)

- PatchCore accéléré, baseline E0, calibration conforme E3 (B3) et alignement B2 (branche `member2-methods`).

## 26 décembre 2026 : protocole commun (Salma Bouziane Ouaritini)

Réponse à l'évaluation : tout est fixé avant de regarder le test (`configs/protocol.yaml`, `docs/PROTOCOLE.md`).

- Partitions figées **avant** toute augmentation, par image d'origine, avec empreinte SHA-256
  (`data/splits/manifest.json`) ; validation et test séparés.
- B1 à mémoire égale, quatre variantes B2, B3, leurs combinaisons ; ablations du sujet.
- Hypothèses H1 à H7 écrites et datées avant le premier calcul (`docs/HYPOTHESES.md`).
- Vérifié sur un faux MVTec (tests), pas encore sur les vraies images.

## 27 décembre 2026 : calculs du protocole sur Kaggle (3 graines, 4 catégories)

Même code pour les trois calculs (commit `d3cd892`), GPU Tesla T4, 16 éclairages (origine + 5 familles × 3 intensités).

| Graine | Lancé par | Durée (évaluation) | Ablations faites dans le même calcul | Fichier |
|---|---|---|---|---|
| 42 | Salma | 129 min | carpet | `protocol_seed_42/run_info.json` |
| 456 | Salma (graine prévue pour Radwa) | 123 min | screw, transistor | `protocol_seed_456/run_info.json` |
| 123 | Wissal | 124 min | metal_nut | `protocol_seed_123/run_info.json` |

- Les trois graines ont été réunies dans `results/protocol/` puis analysées
  (`python -m src.protocol.analyze_protocol`) → `results/protocol/summary/REPORT.md`.
- Méthode retenue **sur la validation** par la règle fixée à l'avance : B2-Instance Norm + B3.
- Test, 15 éclairages modifiés : FPR 0,562 (Vanilla) → 0,226 (B3) → 0,093 (méthode retenue) ;
  F1 0,881 → 0,910 → 0,936 ; écart avec B3 : ΔF1 = +0,026 [0,022 ; 0,030].
- Incident : une première tentative sur Colab a été coupée (limite de GPU gratuit) ; rien n'en a été gardé.
  Les calculs sont passés sur Kaggle (sessions « Save & Run All », qui continuent navigateur fermé).

## 27 décembre 2026 : analyses complémentaires

- Verdict des hypothèses ajouté sous le tableau d'origine, qui n'a pas été modifié : 4 confirmées,
  2 confirmées ou réfutées en partie, 3 réfutées, 1 non tranchée (`docs/HYPOTHESES.md`).
- Ablations réunies sur les 4 catégories (`results/protocol/ablations/ABLATIONS_TOUTES_CATEGORIES.md`).
- GO/NO-GO 1 : Vanilla d'origine contre PatchCore-10 % publié, sur le test officiel MVTec AD : 3 catégories
  sur 4 à ± 1 point ; screw à −3,9 points (banque réduite à 60 % des images)
  (`results/protocol/summary/REPRODUCTION_PATCHCORE.md`).
- Suivi MLflow : les 42 runs (14 méthodes × 3 graines) et leur synthèse importés depuis `results/protocol`
  (`python -m src.protocol.mlflow_log`).

## 27 décembre 2026 : validation externe MVTec AD 2

- Protocole et hypothèses A1 à A4 écrits **avant** le calcul (`docs/MVTEC_AD2.md`) ; sheet_metal et fruit_jelly,
  graine 42, modèle inchangé.
- Calcul fait sur Kaggle (GPU T4, `notebooks/mvtec_ad2_kaggle.ipynb`) ; résultats dans `results/mvtec_ad2/`.
- Verdicts : A1, A2, A3 réfutées, A4 réfutée en partie. Résultat défavorable : sous vrais éclairages, Vanilla reste
  le meilleur ; B2-Instance Norm (ΔF1 −0,113) et B1 (−0,045) dégradent, surtout par des défauts manqués.

## 27 décembre 2026 (soir) : points du sujet encore ouverts, ajoutés à l'analyse existante

- Hypothèses H8 (flou, perspective) et H9 (anomalies logiques) écrites **avant** le calcul (`docs/HYPOTHESES.md`).
- `analyze_protocol` : tests de Wilcoxon appariés avec correction de Holm (§3 bis), QR4 étendu à n = 0 et 50,
  rappel par type de défaut avec verdict H9 (§15), section flou et perspective (§16). Les chiffres déjà publiés
  sont inchangés (vérifié en comparant `study_summary.json` avant et après).
- H9 réfutée : `metal_nut/flip` 100 % contre 99,4 % ; `transistor/misplaced` 91,4 % contre 93,4 %.
- Flou et perspective ajoutés aux décalages (`--shifts blur perspective`) ; calcul à lancer avec
  `notebooks/qr6_kaggle.ipynb`.
- `src.protocol.latency_cpu` : latence sur processeur avec les artefacts de l'étude, ajoutée au tableau des coûts.

## 27 décembre 2026 (soir) : généralisation à bottle, tile et wood

- Calcul sur Kaggle (GPU T4, graine 42, méthode figée) ; résultats dans `results/protocol_extra/`, partitions dans
  `data/splits/seed_42/{bottle,tile,wood}.csv`, repris en section 17 de `REPORT.md`.
- H10 non réfutée : F1 0,978 (B3 seul 0,953, Vanilla 0,897), FPR 0,090 (Vanilla 0,701) ; ΔF1 face à B3 +0,025 [+0,019 ; +0,031].

## 27 décembre 2026 (soir) : QR6, flou et perspective

- Calcul sur Kaggle (GPU T4, graine 42) ; résultats dans `results/protocol_qr6/`, repris en section 16 de `REPORT.md`.
- H8 réfutée : Instance Norm gagne +0,066 (flou) et +0,076 (perspective) d'AUROC à l'intensité 3. Mais ces décalages font
  chuter le classement de tous les modèles (AUROC de Vanilla 0,774 sous flou) : la recalibration ne suffit plus.

## 27 décembre 2026 (soir) : comparaisons DUA et STFPM

- Calcul sur Kaggle (GPU T4) : DUA 34 min, STFPM 12 min (100 époques) ; résultats dans `results/protocol_dua/`, `results/stfpm/` et
  `results/comparaisons/`.
- La méthode retenue dépasse DUA (ΔF1 −0,054 pour DUA, −0,118 pour DUA + B3, face à elle) et STFPM (−0,153 ; −0,283 avec B3),
  intervalles bootstrap hors de 0.

## 27 décembre 2026 (soir) : extension à 3 nouvelles catégories

- Hypothèse H10 écrite **avant** le calcul (`docs/HYPOTHESES.md`) : bottle, tile, wood, graine 42, méthode figée
  (B2-Instance Norm + B3), aucun nouveau réglage.
- `analyze_protocol --fixed-method` impose la méthode au lieu de la rechoisir ; résultats repris en section 17.
- Calcul : `notebooks/categories_kaggle.ipynb`.

## Application, état au 27 décembre 2026

- Branchée sur les modèles réels de l'étude (graine 42, `results/protocol/artifacts/`).
- Ajouts : contour du vrai défaut, comparaison avant / après, vignettes de la pièce sous chaque éclairage,
  onglet « Résultats de l'étude » lu dans les fichiers de résultats, explication de la règle B3 après chaque
  recalibration, script de vérification application ↔ étude (`python -m src.protocol.verify_app`, à lancer
  avec les vrais modèles).
