# Hypothèses écrites avant les expériences

Rédigées le **26 décembre 2026**, avant l'exécution du protocole commun sur MVTec AD (GPU).
La date du commit qui ajoute ce fichier fait foi : ces prédictions ne seront **pas modifiées** après
les résultats. Chaque hypothèse dit ce qui la **réfuterait** ; un résultat qui la réfute sera rapporté
tel quel dans `REPORT.md` et dans le rapport final (sujet §5 : « hypothèse jamais falsifiée »).

Cadre : catégories metal_nut, screw, transistor et carpet ; 5 familles d'éclairage × 3 intensités ;
graines 42, 123, 456 ; α = 0,10 ; résultats lus sur le **test**, méthode choisie sur la **validation**.

| # | Question | Hypothèse (prédiction) | Elle est réfutée si… | Où le lire |
|---|---|---|---|---|
| H1 | QR1 : d'où vient la dégradation ? | La dérive des statistiques de canal de la couche 2 est corrélée à la baisse d'AUROC de Vanilla : ρ de Spearman ≥ 0,5. La couche 2 dérive plus que la couche 3 | ρ < 0,3, ou la couche 3 dérive plus que la couche 2 | `REPORT.md` §11 |
| H2 | QR2 : classement ou calibration ? | Sous éclairage modifié, l'AUROC moyenne de Vanilla baisse de moins de 0,05, alors que le FPR au seuil source dépasse 0,5 : le problème est surtout le seuil. Exception attendue : l'ombrage, où l'AUROC baisse davantage | La baisse d'AUROC dépasse 0,05 pour la plupart des familles, ou le FPR au seuil source reste sous 0,3 | §12 |
| H3a | QR3 : B3 | B3 ramène le FPR moyen du test à α + 0,05 au plus (≤ 0,15) pour chaque famille d'éclairage | FPR moyen de B3 > 0,15 pour au moins une famille | §2, §4 |
| H3b | QR3 : B2 | AdaBN ou CORAL augmente l'AUROC moyenne par rapport à Vanilla sous la lumière jaune et sous l'ombrage ; Instance Norm aide moins | Aucune variante B2 n'augmente l'AUROC sous ces deux familles | §2, §4 |
| H3c | QR3 : B1 | À budget mémoire égal, B1 augmente l'AUROC sous les familles qu'il a vues, mais le gain diminue nettement quand la famille testée est retirée des augmentations | B1 n'améliore pas l'AUROC, ou le gain reste identique sans la famille testée | §2, `ABLATIONS.md` (b1_lofo) |
| H3d | QR3 : combinaison | La méthode retenue (B2 + B3 ou B1 + B2 + B3) dépasse B3 seul en F1 sur le test, avec un intervalle apparié qui exclut 0 | L'intervalle de l'écart de F1 avec B3 contient 0 | §3 |
| H4 | QR4 : combien d'images ? | Avec n ≥ 20 images de calibration, le FPR au 90ᵉ centile reste ≤ 0,20 ; avec n = 5, le seuil est infini (aucune détection) | FPR 90ᵉ centile > 0,20 à n = 20, ou seuil fini à n = 5 | §6 |
| H5 | QR5 : quel coût ? | B2 et B3 ajoutent moins de 5 % à la latence p95 ; B1 a la même latence que Vanilla (même nombre de patchs) mais une construction environ 3 fois plus longue | Surcoût p95 de B2 > 5 %, ou latence de B1 différente de plus de 5 % | §8 |
| H6 | Limite de B3 | Une limite calibrée sous l'intensité 1 d'un éclairage ne tient plus quand l'éclairage passe à l'intensité 3 : FPR > α | FPR ≤ α dans ce cas pour la plupart des familles | §13 |
| H7 | Texture | Sur carpet, le gain de B2 est plus faible que sur les objets, et l'ombrage reste le cas le plus difficile | Gain de B2 sur carpet au moins égal à celui des objets | §4 par catégorie (`summary_by_category.csv`) |

## Ce qui n'est pas testé ici

- Éclairages réels (MVTec AD 2) : le protocole est prêt à être étendu, mais aucun résultat n'est annoncé.
- Changements non photométriques (flou, perspective, QR6) et anomalies logiques.
- Adaptateur appris B4 et comparaison avec un autre type de modèle (EfficientAD, Reverse Distillation).

## Verdict après les expériences (ajouté le 27 décembre 2026)

Le tableau ci-dessus n'a pas été modifié. Verdicts établis sur les résultats finaux
(3 graines, 4 catégories, test sous éclairage modifié ; ablations sur la validation, graine 42),
avec la règle de réfutation écrite pour chaque hypothèse. Chiffres : `results/protocol/summary/REPORT.md`.

| # | Verdict | Ce que disent les données |
|---|---|---|
| H1 | **Non tranchée** | ρ = 0,41 entre la dérive de la couche 2 et la baisse d'AUROC (prédit ≥ 0,5, réfuté sous 0,3) ; ρ = 0,53 avec la baisse de F1. La couche 2 dérive bien plus que la couche 3 (0,99 contre 0,20) |
| H2 | **Confirmée** | Baisse d'AUROC de Vanilla entre 0,003 et 0,029 selon la famille ; FPR au seuil source 0,56. L'exception attendue pour l'ombrage ne se vérifie pas nettement : sa baisse (0,029) est la plus forte, mais reste sous 0,05 |
| H3a | **Réfutée** | FPR moyen de B3 entre 0,19 et 0,25 : au-dessus de 0,15 pour les cinq familles |
| H3b | **Réfutée** | Lumière jaune : Vanilla 0,977, CORAL 0,971, AdaBN 0,942 (aucun gain). Ombrage : CORAL 0,970 contre 0,951 pour Vanilla. C'est Instance Norm qui aide le plus (0,983 sous ombrage), à l'inverse de la prédiction |
| H3c | **Confirmée** | Test : AUROC de B1 0,967 contre 0,959 pour Vanilla. Ablation sans la famille testée (4 catégories) : l'écart à Vanilla passe de +0,023 à +0,013 |
| H3d | **Confirmée** | Méthode retenue (B2-Instance Norm + B3) face à B3 : ΔF1 = +0,026, intervalle apparié à 95 % [0,022 ; 0,030] |
| H4 | **Réfutée** | À n = 20, le 90ᵉ centile du FPR est 0,50 pour B3 (0,21 pour la méthode retenue) ; à n = 5, le seuil est bien infini |
| H5 | **Réfutée en partie** | Surcoût p95 : Instance Norm +1,4 %, AdaBN +0,4 %, CORAL −0,1 %, mais Flat-field +24,1 %. B1 : même latence (−0,2 %), construction × 3,0 |
| H6 | **Confirmée** | B3 calibré sous l'intensité 1 et utilisé sous l'intensité 3 : FPR 0,87 (0,23 si on recalibre sous l'intensité 3) |
| H7 | **Confirmée en partie** | Meilleur gain d'AUROC de B2 : +0,014 sur carpet contre +0,021 en moyenne sur les objets. Mais sur carpet, l'ombrage n'est pas le cas le plus difficile (AUROC de Vanilla 0,989 sous ombrage, la plus haute des cinq familles) |

Bilan : 4 confirmées, 2 confirmées ou réfutées en partie, 3 réfutées, 1 non tranchée.

## Hypothèses ajoutées pour QR6 (écrites le 27 décembre 2026 vers 18 h 45, avant le calcul)

QR6 du sujet : « Les méthodes échouent sur décalages non photométriques (flou, perspective) et sur anomalies
logiques ». Ces deux hypothèses sont écrites avant tout calcul de ces cas. Pour H9, les scores existaient déjà (ce sont
ceux de l'étude), mais le rappel par type de défaut n'avait encore été calculé pour aucune catégorie hors ombrage.

| # | Question | Hypothèse (prédiction) | Elle est réfutée si… | Où le lire |
|---|---|---|---|---|
| H8 | QR6 : flou et perspective | Sous le flou et la perspective (intensité 3, graine 42), B2-Instance Norm n'améliore pas l'AUROC de Vanilla (gain ≤ +0,005), alors qu'il l'améliore sous les éclairages ; B3 réduit encore le FPR de Vanilla | Gain d'AUROC de B2-Instance Norm > +0,005 sous les deux décalages | `REPORT.md`, section QR6 (2/2) |
| H9 | QR6 : anomalies logiques | Sous éclairage modifié, la méthode retenue détecte moins bien les anomalies logiques (écrou retourné `metal_nut/flip`, transistor déplacé ou absent `transistor/misplaced`) que les défauts d'aspect de la même catégorie : rappel plus bas d'au moins 0,05 | Rappel sur l'anomalie logique ≥ rappel moyen des autres défauts de la catégorie − 0,05, pour les deux catégories | `REPORT.md`, section QR6 (1/2) |

## Hypothèse ajoutée pour l'extension à d'autres catégories (écrite le 27 décembre 2026 vers 19 h 30, avant le calcul)

Trois catégories MVTec AD jamais utilisées dans l'étude : `bottle` (objet), `tile` et `wood` (textures colorées).
Méthode **figée** : celle retenue sur la validation de l'étude principale (B2-Instance Norm + B3), aucun réglage
nouveau ; graine 42 ; mêmes 15 éclairages modifiés ; mêmes règles de découpage.

| # | Question | Hypothèse (prédiction) | Elle est réfutée si… | Où le lire |
|---|---|---|---|---|
| H10 | Généralisation à d'autres catégories | Sur bottle, tile et wood réunis, la méthode retenue garde un FPR plus bas que B3 seul et un F1 au moins égal ; elle fait mieux que Vanilla en F1 | F1 de B2-Instance Norm + B3 < F1 de B3 sur les trois catégories réunies, ou ≤ F1 de Vanilla | `REPORT.md`, section 17 |
