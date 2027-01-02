# Réponses aux retours de l'évaluation (EQ09)

Chaque remarque du tableau d'évaluation, ce qui a été changé, et où le vérifier.
Les chiffres finaux viennent de `results/protocol/summary/REPORT.md`, produit par le notebook
`notebooks/protocole_kaggle.ipynb` ; ce document ne contient aucun résultat inventé.

> **Statut** : expériences terminées sur Kaggle (GPU Tesla T4, commit `d3cd892`) : 3 graines
> (42, 123, 456), 4 catégories, 15 éclairages, ablations sur les 4 catégories. Résultats dans
> `results/protocol/` ; analyse complète : `results/protocol/summary/REPORT.md`.

## Ce que donnent les expériences (test, éclairages modifiés, 3 graines)

| Méthode | Rappel | FPR | F1 |
|---|---|---|---|
| Vanilla | 0,989 | 0,562 | 0,881 |
| B3 | 0,927 | 0,226 | 0,910 |
| B2-Instance Norm + B3 (retenue sur la validation) | 0,931 | 0,093 | 0,936 |

Gain de la méthode retenue sur B3 : ΔF1 = +0,026, intervalle apparié à 95 % [0,022 ; 0,030].
Les résultats défavorables (AdaBN, Flat-field, `transistor` sous gamma, rayures de `screw` sous ombrage,
limite de B3 quand la lumière continue de dériver) sont dans `REPORT.md`.

## Remarques sur la version rendue

| Remarque | Réponse | Où |
|---|---|---|
| La validation anomalib utilisait le même ensemble que le test pour fixer les seuils | Les seuils ne viennent plus d'anomalib. La limite source est calculée sur la partition `calibration` (images normales de `train/good`), qui n'a aucune image en commun avec le test. La disjonction est vérifiée par empreinte SHA-256 | `src/protocol/splits.py`, `--verify` |
| Recalibrer sur des images normales distinctes | B3 = calibration conforme sur la partition `calibration`, éclairée comme la condition cible. Jamais d'image de test dans le calcul | `src/protocol/conformal.py`, `docs/PROTOCOLE.md` §4 |
| Fournir la version B3 et ses résultats (le README ne décrit que la baseline) | B3 est évalué sur toutes les conditions, avec rappel, FPR, F1 et intervalles ; il est aussi une méthode de l'interface (même modèle, limite recalculée) | `REPORT.md` §2–3, `/study`, bouton « B3 » |
| F1 historique non indépendant | Il est conservé uniquement comme référence historique, signalé comme tel. Les F1 du protocole sont calculés sur un test jamais utilisé pour fixer une limite ni choisir une méthode | `docs/BASELINE.md`, `REPORT.md` |
| Seulement 3 catégories d'objets | Ajout d'une **texture**, carpet (4 catégories). Résultats par catégorie dans `summary_by_category.csv` ; extension à bottle, tile et wood avec la méthode figée : gain confirmé (H10) | `configs/protocol.yaml`, `REPORT.md` §17 |
| Répétitions, intervalles et résultats B3 à expliciter | 3 graines (42, 123, 456), moyenne ± écart-type, bootstrap apparié à 95 % (2000 tirages) sur les mêmes images pour toutes les méthodes | `REPORT.md` §2–4 |

## Prochaines étapes demandées

**1. Figer des ensembles distincts pour la mémoire, la validation, la calibration et le test,
avant l'augmentation.** Fait : `bank` / `adapt` / `calibration` (depuis `train/good`) et
`validation` / `test` (depuis `test`, stratifié par défaut), par image d'origine, avant toute
transformation, pour chaque graine, avec manifeste et empreintes. Voir `docs/PROTOCOLE.md` §1.

**2. Réévaluer Vanilla, B3, B2 et B2+B3 avec un protocole commun.** Fait, avec B1 en plus : un seul
extracteur (WRN50-2, 256 px), un seul calcul de limite, une seule fonction de métriques, les
mêmes images pour toutes les méthodes. B2 est décliné en Instance Norm, AdaBN, CORAL et
Flat-field, chacun avec et sans B3. Deux corrections par rapport à la première version de B2 :
AdaBN construit maintenant sa mémoire avec des statistiques BatchNorm estimées sur les images de
la mémoire (et non ImageNet), CORAL prend comme source tous les patchs normaux (et non le
coreset). La méthode finale est choisie sur la validation par une règle écrite à l'avance.

**3. Présenter rappel, FPR, AU-PRO et intervalles ; approfondir les échecs d'ombrage.** Fait :
le rappel n'est jamais affiché sans le FPR ; AU-PRO à FPR pixel 30 % ; intervalles bootstrap
appariés. Pour l'ombrage : tableau des défauts manqués par type de défaut et par intensité
(`REPORT.md` §5, `shading_missed_by_defect.csv`, `shading_missed_by_severity.csv`) et une variante Flat-field pensée pour les
gradients spatiaux, présentée comme exploratoire.

## Points tirés des retours aux autres groupes

| Point | Ce qui a été fait |
|---|---|
| Au moins 19 images de calibration pour α = 5 % | Calibration ≈ 43 à 64 images par catégorie ; `n_min` est calculé et affiché ; courbe QR4 pour n = 0 (limite d'origine) à 50 |
| Ne pas mélanger 224 et 256 px | Tout le protocole est en 256 px |
| CSV par image et manifestes | `scores.csv.gz`, `decisions_by_image.csv.gz`, `data/splits/seed_*/*.csv`, `manifest.json` |
| Exemple chiffré recalculable | `REPORT.md` §10 : limite, VP, FP, VN, FN, rappel, FPR, F1 recalculés à la main |
| Latence avec échauffement et répétitions | 5 passages d'échauffement, 30 mesures, p50 et p95, mémoire en Mo (`summary_costs.csv`) ; p50/p95 aussi dans `/metrics` |
| L'application doit vraiment exécuter les méthodes évaluées | En mode `MODEL_BACKEND=protocol`, l'API reconstruit les modèles de l'étude, applique l'alignement B2 et la lumière après redimensionnement comme l'expérience ; un test vérifie qu'elle renvoie **exactement** les scores et limites de l'expérience |
| Test d'intégration avec de vrais artefacts | `tests/protocol/test_end_to_end.py` : protocole complet sur un faux MVTec, puis l'app chargée sur ces artefacts |
| README racine avec statut, résultats et liens | Nouveau `README.md` ; l'ancien est dans `docs/BASELINE.md` |
| Reproductibilité Docker | `INSTALL_PROTOCOL=true MODEL_BACKEND=protocol docker compose up --build` pour le mode protocole ; CI : tests app, tests protocole, construction Docker |
| B1 comparé à budget mémoire égal (EQ04, EQ06, EQ11, EQ15) | B1 ajouté : banque construite sur les images + copies à éclairage aléatoire, coreset de **même taille** que Vanilla (vérifié par un test) ; seul, avec B3 et avec CORAL |
| Ablations : couches, coreset, nombre d'images cibles (EQ01, EQ14 ; sujet §4.5) | `src/protocol/ablations.py` sur la validation : couches 2 / 3 / 2+3, coreset 1-10-25 % avec et sans B1, n = 1 à toutes pour B2, familles de B1 une à une |
| B1 ne doit pas profiter d'avoir « vu » l'éclairage testé | Ablation « B1 sans la famille testée » (leave-one-family-out) |
| Hypothèses à formuler avant les expériences (sujet §5) | `docs/HYPOTHESES.md`, poussé **avant** l'exécution sur GPU, avec ce qui réfuterait chaque hypothèse |
| Échangeabilité de B3 (EQ03, EQ01 ; sujet §5) | Section du rapport : limite calibrée sous l'intensité 1, utilisée quand l'éclairage passe à 2 et 3, comparée à une limite recalibrée |
| Présenter les résultats négatifs (EQ03, EQ08) | Section « Résultats défavorables » générée automatiquement, avec les FPR pour juger le compromis |
| Comparer à rappel comparable (EQ02) | Colonne « FPR à rappel 90 % » ; AP ajoutée |
| QR1 et QR2 du sujet | Dérive des statistiques de canal par couche + corrélation de Spearman ; tableau AUROC contre F1 source / B3 / oracle |
| Mémoire totale, pas seulement la banque (EQ02) | Pic mémoire GPU par catégorie et pic de RAM du processus ; temps de calibration B3 |
| Démonstration accessible sans hébergement (EQ10) | Démo de 5 min 40 avec les vrais modèles et vidéo explicative de 3 min dans `docs/video/`, vérification 144/144 des scores de l'application, guide `docs/REPRODUIRE.md` (Colab, Kaggle, local) |
| Reproduction de PatchCore face aux valeurs publiées (GO/NO-GO 1 du sujet) | `results/protocol/summary/REPRODUCTION_PATCHCORE.md` : 3 catégories sur 4 à ± 1 point, screw à −3,9 points (banque réduite) |
| Validation externe sous vrais éclairages (sujet, semaine 11) | `docs/MVTEC_AD2.md` (protocole figé avant le calcul), `notebooks/mvtec_ad2_kaggle.ipynb`, résultats dans `results/mvtec_ad2/` : A1 à A3 réfutées, A4 en partie ; Vanilla reste le meilleur sous vrais éclairages |
| Suivi MLflow (livrables du sujet) | `python -m src.protocol.mlflow_log` : un run par méthode et par graine, avec réglages, métriques et commit du calcul |
| Journal d'expériences et documentation des données (livrables du sujet) | `docs/JOURNAL.md`, `docs/DONNEES.md` |
| Tests appariés et latence CPU/GPU (sujet §4.4) | Wilcoxon apparié + Holm sur 8 comparaisons (`REPORT.md` §3 bis) ; latence GPU T4 et processeur (`python -m src.protocol.latency_cpu`) |
| QR6 : où les méthodes échouent (sujet) | Anomalies logiques : rappel par type de défaut, H9 réfutée (§15) ; flou et perspective : classement fortement dégradé, Instance Norm aide sans rattraper, H8 réfutée (§16) |
| Application vérifiée avec les vrais modèles (EQ10) | `python -m src.protocol.verify_app` : scores de l'API comparés à `scores.csv.gz` |

## Limites qui restent

- Quatre catégories seulement (trois objets, une texture).
- Éclairages synthétiques dans l'étude principale. Sous éclairage réel (MVTec AD 2, 2 catégories, 1 graine), nos
  briques n'aident pas et B2-Instance Norm dégrade le F1 (−0,113) : résultat défavorable rapporté tel quel
  (`docs/MVTEC_AD2.md`).
- Comparaisons DUA (adaptation récente) et STFPM (autre nature de modèle) sur une seule graine : la méthode retenue les dépasse
  toutes les deux ; pas d'adaptateur B4 (optionnel).
- Les augmentations de B1 ressemblent aux éclairages testés : seule l'ablation sans la famille testée mesure une vraie invariance.
- Les graines font varier à la fois le découpage et le coreset.
- Les intervalles bootstrap gardent les limites fixes : la variabilité due à la calibration est
  étudiée à part (QR4).
- Les 15 conditions réutilisent les mêmes images d'origine : elles ne sont pas indépendantes.
