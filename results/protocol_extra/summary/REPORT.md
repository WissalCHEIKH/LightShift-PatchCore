# Résultats du protocole commun (généré automatiquement)

Graines : [42] · catégories : bottle, tile, wood · α = 0.1 (au moins 9 images de calibration) · commit 0d796e21

Tous les chiffres sont recalculables depuis `results/protocol/scores.csv.gz` (`python -m src.protocol.analyze_protocol`).

## 1. Choix de la méthode, sur la validation uniquement

Règle fixée avant le test : F1 moyen maximal sur la validation, parmi les méthodes de FPR moyen ≤ 0.1 + 0.05. **Méthode retenue : B2-Instance Norm+B3.**

| Méthode | F1 | FPR | Rappel | FPR admissible |
|---|---|---|---|---|
| B2-Instance Norm+B3 | 0.961 | 0.185 | 0.986 | False |
| B3 | 0.948 | 0.252 | 0.981 | False |
| B2-Instance Norm | 0.946 | 0.296 | 0.987 | False |
| Vanilla | 0.893 | 0.699 | 1.000 | False |

## 2. Test, éclairages modifiés (15 conditions), intervalles bootstrap appariés à 95 %

Rappel et FPR sont présentés ensemble : une baisse des fausses alertes ne doit pas masquer des défauts manqués.

| Méthode | Rappel | FPR | F1 | Δ F1 vs Vanilla |
|---|---|---|---|---|
| Vanilla | 0.999 [0.997 ; 1.000] | 0.701 [0.676 ; 0.724] | 0.897 [0.894 ; 0.901] | – |
| B3 | 0.975 [0.969 ; 0.980] | 0.205 [0.177 ; 0.233] | 0.953 [0.947 ; 0.958] | 0.056 [0.050 ; 0.061] |
| B2-Instance Norm | 0.984 [0.979 ; 0.990] | 0.229 [0.204 ; 0.255] | 0.959 [0.954 ; 0.964] | 0.062 [0.056 ; 0.066] |
| B2-Instance Norm+B3 | 0.984 [0.977 ; 0.989] | 0.090 [0.069 ; 0.112] | 0.978 [0.973 ; 0.982] | 0.081 [0.076 ; 0.085] |

Moyenne ± écart-type entre graines, avec le nombre moyen de défauts manqués et de fausses alertes par bloc :

| Méthode | Rappel | FPR | F1 | AUROC | AP | FPR à rappel 90 % | FPR − α | Défauts manqués | Fausses alertes |
|---|---|---|---|---|---|---|---|---|---|
| B2-Instance Norm | 0.984 ± – | 0.229 ± – | 0.959 ± – | 0.990 | 0.997 | 0.021 | 0.129 | 0.7 | 3.2 |
| B2-Instance Norm+B3 | 0.984 ± – | 0.090 ± – | 0.978 ± – | 0.990 | 0.997 | 0.021 | -0.010 | 0.7 | 1.3 |
| B3 | 0.975 ± – | 0.205 ± – | 0.953 ± – | 0.985 | 0.996 | 0.034 | 0.105 | 1.1 | 3.1 |
| Oracle (diagnostic) | – ± – | – ± – | 0.984 ± – | 0.985 | 0.996 | – | – | – | – |
| Vanilla | 0.999 ± – | 0.701 ± – | 0.897 ± – | 0.985 | 0.996 | 0.034 | 0.601 | 0.0 | 11.5 |

« FPR à rappel 90 % » compare les méthodes à rappel égal (seuil choisi sur les données évaluées : diagnostic de classement, comme l'AUROC). « FPR − α » est l'écart de calibration : proche de 0 ou négatif, la promesse du seuil conforme est tenue.


## 3. Méthode retenue face à B3

| Méthode | Rappel | FPR | F1 | Δ F1 vs B3 |
|---|---|---|---|---|
| B3 | 0.975 [0.969 ; 0.980] | 0.205 [0.177 ; 0.233] | 0.953 [0.947 ; 0.958] | – |
| B2-Instance Norm+B3 | 0.984 [0.977 ; 0.989] | 0.090 [0.069 ; 0.112] | 0.978 [0.973 ; 0.982] | 0.025 [0.019 ; 0.031] |

Un intervalle de différence qui contient 0 signifie que le gain n'est **pas établi**.

## 3 bis. Tests appariés (Wilcoxon signé, correction de Holm)

Mêmes blocs que plus haut (graine × catégorie × éclairage modifié, test) ; pour chaque paire, l'écart A − B bloc par bloc. « Part des blocs où A fait mieux » : pour le FPR, mieux veut dire plus bas, donc l'écart négatif. Les blocs partagent les mêmes images d'origine : ces p-valeurs complètent les intervalles bootstrap, elles ne les remplacent pas.

| A | B | Mesure | Blocs | Écart moyen | Écart médian | Part des blocs où A fait mieux | p | p (Holm) |
|---|---|---|---|---|---|---|---|---|
| B2-Instance Norm+B3 | Vanilla | f1 | 45 | +0.081 | +0.077 | 0.96 | 5.7e-09 | 4.0e-08 |
| B2-Instance Norm+B3 | B3 | f1 | 45 | +0.025 | +0.016 | 0.76 | 6.3e-06 | 2.5e-05 |
| B3 | Vanilla | f1 | 45 | +0.056 | +0.044 | 0.78 | 8.2e-06 | 2.5e-05 |
| B3 | Vanilla | fpr | 45 | -0.496 | -0.462 | 0.89 | 1.2e-07 | 7.4e-07 |
| B2-Instance Norm+B3 | B3 | fpr | 45 | -0.114 | -0.130 | 0.96 | 7.8e-07 | 3.9e-06 |
| B2-Instance Norm+B3 | B2-Instance Norm | f1 | 45 | +0.019 | +0.000 | 0.40 | 2.6e-04 | 5.1e-04 |
| B2-Instance Norm | Vanilla | auroc | 45 | +0.004 | +0.000 | 0.16 | 2.5e-01 | 2.5e-01 |

## 3 ter. QR3 : quelle brique aide quoi ?

Chaque brique **seule**, face à Vanilla, sur le test (éclairages modifiés, 3 graines). Classement : écart d'AUROC, qui ne dépend d'aucune limite. Calibration : écart de FPR avec la limite propre à la méthode, et distance à α. B3 ne touche pas aux scores : son écart d'AUROC est nul par construction.

| Brique | Δ AUROC (classement) | Δ FPR (calibration) | FPR − α | Δ rappel | Patchs en banque | Construction (s) |
|---|---|---|---|---|---|---|
| B3 : limite conforme | +0.000 | -0.496 | +0.105 | -0.024 | 14029 | 49 |
| B2 (b) : Instance Norm | +0.004 | -0.472 | +0.129 | -0.014 | 14029 | 46 |

Construction de Vanilla : 49 s ; CORAL réutilise la banque de Vanilla, son temps ne compte que le calcul des moments. B1 garde le même nombre de patchs (budget égal) mais coûte plus à la construction. Hypothèses H3a à H3d et leur verdict : `docs/HYPOTHESES.md`.

## 4. Par type d'éclairage (test)

| Méthode | Éclairage | Rappel | FPR | F1 | AUROC |
|---|---|---|---|---|---|
| B2-Instance Norm+B3 | brightness | 0.984 | 0.107 | 0.976 | 0.989 |
| B2-Instance Norm+B3 | color_temperature | 0.984 | 0.116 | 0.974 | 0.988 |
| B2-Instance Norm+B3 | contrast | 0.980 | 0.073 | 0.979 | 0.990 |
| B2-Instance Norm+B3 | gamma | 0.984 | 0.082 | 0.980 | 0.990 |
| B2-Instance Norm+B3 | shading | 0.984 | 0.073 | 0.981 | 0.989 |
| B3 | brightness | 0.992 | 0.260 | 0.957 | 0.991 |
| B3 | color_temperature | 0.992 | 0.173 | 0.970 | 0.993 |
| B3 | contrast | 0.997 | 0.219 | 0.966 | 0.992 |
| B3 | gamma | 0.997 | 0.215 | 0.967 | 0.996 |
| B3 | shading | 0.894 | 0.156 | 0.905 | 0.955 |
| Vanilla | brightness | 1.000 | 0.796 | 0.885 | 0.991 |
| Vanilla | color_temperature | 1.000 | 0.803 | 0.882 | 0.993 |
| Vanilla | contrast | 0.997 | 0.671 | 0.902 | 0.992 |
| Vanilla | gamma | 0.997 | 0.526 | 0.920 | 0.996 |
| Vanilla | shading | 1.000 | 0.709 | 0.897 | 0.955 |

## 5. Échecs sous ombrage : défauts manqués par type (test, sévérités 1 à 3, toutes graines)

| Méthode | Catégorie | Défaut | Défauts | Manqués | Rappel |
|---|---|---|---|---|---|
| B3 | bottle | contamination | 45 | 18 | 0.600 |
| B3 | bottle | broken_small | 45 | 16 | 0.644 |
| B3 | bottle | broken_large | 42 | 7 | 0.833 |
| B2-Instance Norm+B3 | bottle | broken_large | 42 | 0 | 1.000 |
| B2-Instance Norm+B3 | bottle | broken_small | 45 | 0 | 1.000 |
| B2-Instance Norm+B3 | bottle | contamination | 45 | 0 | 1.000 |
| B2-Instance Norm+B3 | tile | crack | 36 | 0 | 1.000 |
| B2-Instance Norm+B3 | tile | glue_strip | 39 | 0 | 1.000 |
| B2-Instance Norm+B3 | tile | gray_stroke | 33 | 0 | 1.000 |
| B2-Instance Norm+B3 | tile | oil | 39 | 0 | 1.000 |
| B2-Instance Norm+B3 | tile | rough | 33 | 0 | 1.000 |
| B3 | tile | crack | 36 | 0 | 1.000 |
| B3 | tile | glue_strip | 39 | 0 | 1.000 |
| B3 | tile | gray_stroke | 33 | 0 | 1.000 |
| B3 | tile | oil | 39 | 0 | 1.000 |
| B3 | tile | rough | 33 | 0 | 1.000 |
| B2-Instance Norm+B3 | wood | scratch | 45 | 6 | 0.867 |
| B3 | wood | scratch | 45 | 1 | 0.978 |
| B2-Instance Norm+B3 | wood | color | 18 | 0 | 1.000 |
| B2-Instance Norm+B3 | wood | combined | 24 | 0 | 1.000 |
| B2-Instance Norm+B3 | wood | hole | 21 | 0 | 1.000 |
| B2-Instance Norm+B3 | wood | liquid | 21 | 0 | 1.000 |
| B3 | wood | color | 18 | 0 | 1.000 |
| B3 | wood | combined | 24 | 0 | 1.000 |
| B3 | wood | hole | 21 | 0 | 1.000 |
| B3 | wood | liquid | 21 | 0 | 1.000 |

Par intensité de l'ombrage (toutes catégories) :

| Méthode | Intensité | Défauts | Manqués | Rappel |
|---|---|---|---|---|
| B2-Instance Norm+B3 | 1 | 147 | 2 | 0.986 |
| B2-Instance Norm+B3 | 2 | 147 | 2 | 0.986 |
| B2-Instance Norm+B3 | 3 | 147 | 2 | 0.986 |
| B3 | 1 | 147 | 2 | 0.986 |
| B3 | 2 | 147 | 13 | 0.912 |
| B3 | 3 | 147 | 27 | 0.816 |
| Vanilla | 1 | 147 | 0 | 1.000 |
| Vanilla | 2 | 147 | 0 | 1.000 |
| Vanilla | 3 | 147 | 0 | 1.000 |

## 6. QR4 : nombre d'images de calibration

Avec α = 0.1, un seuil fini exige n ≥ 9 ; en dessous, le seuil est infini et aucun défaut n'est signalé.

| Méthode | n | FPR moyen | FPR (90ᵉ centile) | Rappel | F1 | Part de seuils finis | Tirages | Catégories |
|---|---|---|---|---|---|---|---|---|
| B3 | 0 | 0.701 | 1.000 | 0.999 | 0.897 | 1.000 | 45 | 3 |
| B3 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 2250 | 3 |
| B3 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 2250 | 3 |
| B3 | 10 | 0.171 | 0.462 | 0.970 | 0.956 | 1.000 | 2250 | 3 |
| B3 | 20 | 0.188 | 0.504 | 0.973 | 0.954 | 1.000 | 2250 | 3 |
| B3 | 30 | 0.197 | 0.462 | 0.974 | 0.954 | 1.000 | 2250 | 3 |
| B3 | 40 | 0.207 | 0.462 | 0.974 | 0.952 | 1.000 | 2250 | 3 |
| B3 | 50 | 0.436 | 0.538 | 0.991 | 0.934 | 1.000 | 750 | 1 |
| B2-Instance Norm+B3 | 0 | 0.229 | 0.538 | 0.984 | 0.959 | 1.000 | 45 | 3 |
| B2-Instance Norm+B3 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 2250 | 3 |
| B2-Instance Norm+B3 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 2250 | 3 |
| B2-Instance Norm+B3 | 10 | 0.094 | 0.286 | 0.970 | 0.970 | 1.000 | 2250 | 3 |
| B2-Instance Norm+B3 | 20 | 0.091 | 0.231 | 0.981 | 0.976 | 1.000 | 2250 | 3 |
| B2-Instance Norm+B3 | 30 | 0.091 | 0.231 | 0.983 | 0.978 | 1.000 | 2250 | 3 |
| B2-Instance Norm+B3 | 40 | 0.089 | 0.231 | 0.983 | 0.978 | 1.000 | 2250 | 3 |
| B2-Instance Norm+B3 | 50 | 0.236 | 0.308 | 0.952 | 0.941 | 1.000 | 750 | 1 |

n = 0 : aucune image du nouvel éclairage, la limite d'origine est gardée. Les grandes valeurs de n ne sont possibles que pour les catégories qui ont assez d'images de calibration (colonne « Catégories »).

## 7. Localisation (AU-PRO à FPR pixel 30 %, test)

B3 ne modifie que le seuil image : sa localisation est celle de Vanilla.

| Variante | Éclairage | AU-PRO | écart-type | AUROC pixel |
|---|---|---|---|---|
| instance_norm | clean | 0.918 | – | 0.962 |
| instance_norm | shifted | 0.912 | – | 0.960 |
| vanilla | clean | 0.895 | – | 0.960 |
| vanilla | shifted | 0.861 | – | 0.946 |

## 8. Coûts (QR5)

| Variante | Banque (Mo) | Patchs en banque | Construction (s) | Latence GPU p50 (ms) | Latence GPU p95 (ms) | Pic mémoire GPU (Mo) | Adaptation B2 (s) | Calibration B3 (s) |
|---|---|---|---|---|---|---|---|---|
| instance_norm | 82.2 | 14028.7 | 46.1 | 34.3 | 36.4 | 2160.2 | 0.0 | 1.5 |
| vanilla | 82.2 | 14028.7 | 49.3 | 33.3 | 35.4 | 2160.2 | 0.0 | 1.5 |

Latence : une image, carte de chaleur comprise, après 5 passages d'échauffement, sur 30 répétitions ; GPU : l'appareil indiqué dans run_info.json. Latence sur processeur pas encore mesurée (`python -m src.protocol.latency_cpu --data-root …`). B3 ne change que le seuil : il ne coûte rien de plus à l'inférence. B1 garde exactement autant de patchs que Vanilla (budget égal) : son surcoût est à la construction, pas à l'inférence. Le pic mémoire GPU est mesuré par catégorie, toutes variantes chargées ; le pic de RAM du processus est dans run_info.json.

## 9. Éclairage d'origine (contrôle)

| Méthode | Rappel | FPR | F1 |
|---|---|---|---|
| B2-Instance Norm | 0.984 | 0.077 | 0.981 |
| B2-Instance Norm+B3 | 0.984 | 0.077 | 0.981 |
| B3 | 0.992 | 0.245 | 0.959 |
| Oracle (diagnostic) | – | – | 0.992 |
| Vanilla | 0.992 | 0.245 | 0.959 |

## 10. Exemple recalculé à la main

Exemple recalculé : B3, graine 42, bottle, color_temperature_s1, alpha = 0.1

- 42 scores de calibration (images normales, éclairage color_temperature_s1), triés : 1.659, 1.660, 1.660, 1.666, 1.672 … 1.730, 1.841, 2.326
- k = ⌈(n+1)(1−α)⌉ = ⌈43 × 0.90⌉ = 39 → seuil = 39ᵉ plus petit score = 1.7283
- Test : 14 normales, 44 défauts ; décision « défaut » si score > seuil
- TP = 44, FP = 2, TN = 12, FN = 0
- Rappel = TP / (TP + FN) = 44/44 = 1.000
- FPR = FP / (FP + TN) = 2/14 = 0.143
- F1 = 2TP / (2TP + FP + FN) = 88/90 = 0.978

## 11. QR1 : la dérive des statistiques du réseau explique-t-elle la baisse ?

Corrélation de Spearman, sur tous les blocs (graine × catégorie × éclairage), entre la dérive moyenne des statistiques de canal d'une couche et la baisse de Vanilla par rapport à l'éclairage d'origine. Les blocs partagent les mêmes images : la p-valeur est indicative.

| Couche | Baisse de | ρ de Spearman | p | Blocs | Dérive moyenne |
|---|---|---|---|---|---|
| layer2 | auroc_drop | 0.230 | 0.128 | 45 | 0.269 |
| layer2 | f1_drop | 0.486 | 0.001 | 45 | 0.269 |
| layer2 | au_pro_drop | 0.737 | 0.000 | 45 | 0.269 |
| layer3 | auroc_drop | 0.136 | 0.375 | 45 | 0.257 |
| layer3 | f1_drop | 0.632 | 0.000 | 45 | 0.257 |
| layer3 | au_pro_drop | 0.706 | 0.000 | 45 | 0.257 |

## 12. QR2 : classement ou calibration ?

Si l'AUROC baisse peu alors que le F1 au seuil source s'effondre, le problème vient surtout du seuil (calibration), corrigeable par B3 ; si l'AUROC baisse aussi, il faut corriger les caractéristiques (B1, B2).

| Éclairage | AUROC origine | AUROC modifié | F1 seuil source | F1 B3 | F1 oracle | Baisse AUROC | Écart F1 oracle − source |
|---|---|---|---|---|---|---|---|
| brightness | 0.996 | 0.991 | 0.885 | 0.957 | 0.986 | 0.005 | 0.101 |
| color_temperature | 0.996 | 0.993 | 0.882 | 0.970 | 0.988 | 0.003 | 0.106 |
| contrast | 0.996 | 0.992 | 0.902 | 0.966 | 0.990 | 0.003 | 0.088 |
| gamma | 0.996 | 0.996 | 0.920 | 0.967 | 0.991 | -0.000 | 0.071 |
| shading | 0.996 | 0.955 | 0.897 | 0.905 | 0.965 | 0.041 | 0.068 |

## 13. Limite de B3 : l'éclairage continue de dériver après la calibration

La garantie conforme suppose que les images de calibration ressemblent aux pièces contrôlées. Ici, la limite est calibrée sous l'intensité 1 d'un éclairage, puis utilisée quand l'éclairage passe à l'intensité 2 ou 3 ; à comparer avec une limite recalibrée sur place. Un FPR au-dessus de α = 0.1 montre que la garantie ne tient plus.

| Méthode | Testé sous | Limite calibrée sous | FPR | Rappel |
|---|---|---|---|---|
| B2-Instance Norm+B3 | intensité 2 | intensité 1 | 0.180 | 0.984 |
| B2-Instance Norm+B3 | intensité 2 | même intensité | 0.096 | 0.984 |
| B2-Instance Norm+B3 | intensité 3 | intensité 1 | 0.294 | 0.984 |
| B2-Instance Norm+B3 | intensité 3 | même intensité | 0.078 | 0.982 |
| B3 | intensité 2 | intensité 1 | 0.635 | 0.998 |
| B3 | intensité 2 | même intensité | 0.196 | 0.977 |
| B3 | intensité 3 | intensité 1 | 0.933 | 1.000 |
| B3 | intensité 3 | même intensité | 0.162 | 0.953 |

## 14. Résultats défavorables

Cas du test (catégorie × éclairage, moyenne sur graines et intensités) où B2-Instance Norm+B3 perd plus de 0,05 de F1 face à Vanilla, ou de rappel ou de F1 face à B3. Les FPR sont rappelés pour juger le compromis :

| Catégorie | Éclairage | Face à | Mesure | B2-Instance Norm+B3 | Référence | Écart | FPR B2-Instance Norm+B3 | FPR référence |
|---|---|---|---|---|---|---|---|---|
| wood | contrast | B3 | recall | 0.946 | 1.000 | -0.054 | 0.205 | 0.513 |

## 15. QR6 (1/2) : anomalies logiques

Rappel par type de défaut, test. Les anomalies **logiques** sont celles où la pièce est intacte mais retournée ou mal placée (`metal_nut/flip`, `transistor/misplaced`) ; les autres sont des défauts d'aspect (rayure, trou, couleur…). Hypothèse H9 dans `docs/HYPOTHESES.md`.

| Catégorie | Défaut | Nature | Vanilla origine | Vanilla modifié | B3 modifié | B2-Instance Norm+B3 modifié |
|---|---|---|---|---|---|---|
| bottle | broken_large | aspect | 1.000 | 1.000 | 0.967 | 1.000 |
| bottle | broken_small | aspect | 1.000 | 1.000 | 0.929 | 1.000 |
| bottle | contamination | aspect | 1.000 | 1.000 | 0.907 | 1.000 |
| tile | crack | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| tile | glue_strip | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| tile | gray_stroke | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| tile | oil | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| tile | rough | aspect | 1.000 | 1.000 | 1.000 | 0.994 |
| wood | color | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| wood | combined | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| wood | hole | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| wood | liquid | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| wood | scratch | aspect | 0.933 | 0.991 | 0.973 | 0.862 |



## 16. QR6 (2/2) : flou et perspective (décalages non photométriques)

Pas encore calculé : `python -m src.protocol.run_protocol --seeds 42 --shifts blur perspective --variants instance_norm --b1-variants --out results/protocol_qr6`, puis `python -m src.protocol.analyze_protocol --results results/protocol_qr6`.





## 17. Et sur d'autres catégories ? (méthode figée, hypothèse H10)

Pas encore calculé : `notebooks/categories_kaggle.ipynb` (bottle, tile, wood, graine 42, méthode figée).

## Limites

- Catégories évaluées : bottle, tile, wood.
- Changements d'éclairage synthétiques ; validation sous éclairage réel à part (MVTec AD 2, `docs/MVTEC_AD2.md`).
- Les graines font varier à la fois le découpage et le coreset.
- Les intervalles bootstrap rééchantillonnent les images de test à seuil fixé : ils n'incluent pas la variabilité de la calibration (voir QR4 pour cet effet).
- Les différentes conditions d'éclairage réutilisent les mêmes images originales : elles ne sont pas indépendantes.
- La garantie de B3 est **marginale** (en moyenne sur les images d'un même éclairage) : elle ne promet rien image par image, ni si l'éclairage continue de dériver après la calibration (voir la section 13).
