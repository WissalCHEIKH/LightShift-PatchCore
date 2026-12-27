# Résultats du protocole commun (généré automatiquement)

Graines : [42] · catégories : carpet, metal_nut, screw, transistor · α = 0.1 (au moins 9 images de calibration) · commit 0d796e21

Tous les chiffres sont recalculables depuis `results/protocol/scores.csv.gz` (`python -m src.protocol.analyze_protocol`).

## 1. Choix de la méthode, sur la validation uniquement

Règle fixée avant le test : F1 moyen maximal sur la validation, parmi les méthodes de FPR moyen ≤ 0.1 + 0.05. **Méthode retenue : B2-Instance Norm+B3.**

| Méthode | F1 | FPR | Rappel | FPR admissible |
|---|---|---|---|---|
| B2-Instance Norm | 0.871 | 0.660 | 0.993 | False |
| Vanilla | 0.808 | 0.901 | 0.999 | False |
| B2-Instance Norm+B3 | 0.773 | 0.055 | 0.730 | True |
| B3 | 0.721 | 0.147 | 0.677 | True |

## 2. Test, éclairages modifiés (6 conditions), intervalles bootstrap appariés à 95 %

Rappel et FPR sont présentés ensemble : une baisse des fausses alertes ne doit pas masquer des défauts manqués.

| Méthode | Rappel | FPR | F1 | Δ F1 vs Vanilla |
|---|---|---|---|---|
| Vanilla | 0.998 [0.996 ; 1.000] | 0.884 [0.869 ; 0.901] | 0.807 [0.805 ; 0.809] | – |
| B3 | 0.651 [0.629 ; 0.674] | 0.137 [0.110 ; 0.166] | 0.707 [0.687 ; 0.724] | -0.100 [-0.120 ; -0.083] |
| B2-Instance Norm | 0.994 [0.989 ; 0.998] | 0.692 [0.668 ; 0.717] | 0.863 [0.858 ; 0.868] | 0.056 [0.051 ; 0.061] |
| B2-Instance Norm+B3 | 0.741 [0.723 ; 0.759] | 0.087 [0.063 ; 0.113] | 0.788 [0.771 ; 0.802] | -0.019 [-0.035 ; -0.005] |

Moyenne ± écart-type entre graines, avec le nombre moyen de défauts manqués et de fausses alertes par bloc :

| Méthode | Rappel | FPR | F1 | AUROC | AP | FPR à rappel 90 % | FPR − α | Défauts manqués | Fausses alertes |
|---|---|---|---|---|---|---|---|---|---|
| B2-Instance Norm | 0.994 ± – | 0.692 ± – | 0.863 ± – | 0.884 | 0.937 | 0.250 | 0.592 | 0.4 | 17.8 |
| B2-Instance Norm+B3 | 0.741 ± – | 0.087 ± – | 0.788 ± – | 0.884 | 0.937 | 0.250 | -0.013 | 18.2 | 1.9 |
| B3 | 0.651 ± – | 0.137 ± – | 0.707 ± – | 0.833 | 0.898 | 0.379 | 0.037 | 23.0 | 3.5 |
| Oracle (diagnostic) | – ± – | – ± – | 0.891 ± – | 0.833 | 0.898 | – | – | – | – |
| Vanilla | 0.998 ± – | 0.884 ± – | 0.807 ± – | 0.833 | 0.898 | 0.379 | 0.784 | 0.1 | 24.3 |

« FPR à rappel 90 % » compare les méthodes à rappel égal (seuil choisi sur les données évaluées : diagnostic de classement, comme l'AUROC). « FPR − α » est l'écart de calibration : proche de 0 ou négatif, la promesse du seuil conforme est tenue.


## 3. Méthode retenue face à B3

| Méthode | Rappel | FPR | F1 | Δ F1 vs B3 |
|---|---|---|---|---|
| B3 | 0.651 [0.629 ; 0.674] | 0.137 [0.110 ; 0.166] | 0.707 [0.687 ; 0.724] | – |
| B2-Instance Norm+B3 | 0.741 [0.723 ; 0.759] | 0.087 [0.063 ; 0.113] | 0.788 [0.771 ; 0.802] | 0.081 [0.063 ; 0.099] |

Un intervalle de différence qui contient 0 signifie que le gain n'est **pas établi**.

## 3 bis. Tests appariés (Wilcoxon signé, correction de Holm)

Mêmes blocs que plus haut (graine × catégorie × éclairage modifié, test) ; pour chaque paire, l'écart A − B bloc par bloc. « Part des blocs où A fait mieux » : pour le FPR, mieux veut dire plus bas, donc l'écart négatif. Les blocs partagent les mêmes images d'origine : ces p-valeurs complètent les intervalles bootstrap, elles ne les remplacent pas.

| A | B | Mesure | Blocs | Écart moyen | Écart médian | Part des blocs où A fait mieux | p | p (Holm) |
|---|---|---|---|---|---|---|---|---|
| B2-Instance Norm+B3 | Vanilla | f1 | 24 | -0.019 | +0.068 | 0.62 | 5.2e-01 | 1.0e+00 |
| B2-Instance Norm+B3 | B3 | f1 | 24 | +0.081 | +0.052 | 0.83 | 4.2e-04 | 2.1e-03 |
| B3 | Vanilla | f1 | 24 | -0.100 | -0.008 | 0.42 | 3.7e-01 | 1.0e+00 |
| B3 | Vanilla | fpr | 24 | -0.747 | -0.867 | 1.00 | 4.0e-05 | 2.4e-04 |
| B2-Instance Norm+B3 | B3 | fpr | 24 | -0.050 | -0.012 | 0.88 | 5.3e-02 | 2.1e-01 |
| B2-Instance Norm+B3 | B2-Instance Norm | f1 | 24 | -0.075 | +0.028 | 0.54 | 8.8e-01 | 1.0e+00 |
| B2-Instance Norm | Vanilla | auroc | 24 | +0.051 | +0.038 | 0.96 | 2.3e-06 | 1.6e-05 |

## 3 ter. QR3 : quelle brique aide quoi ?

Chaque brique **seule**, face à Vanilla, sur le test (éclairages modifiés, 3 graines). Classement : écart d'AUROC, qui ne dépend d'aucune limite. Calibration : écart de FPR avec la limite propre à la méthode, et distance à α. B3 ne touche pas aux scores : son écart d'AUROC est nul par construction.

| Brique | Δ AUROC (classement) | Δ FPR (calibration) | FPR − α | Δ rappel | Patchs en banque | Construction (s) |
|---|---|---|---|---|---|---|
| B3 : limite conforme | +0.000 | -0.747 | +0.037 | -0.347 | 15872 | 63 |
| B2 (b) : Instance Norm | +0.051 | -0.192 | +0.592 | -0.005 | 15872 | 60 |

Construction de Vanilla : 63 s ; CORAL réutilise la banque de Vanilla, son temps ne compte que le calcul des moments. B1 garde le même nombre de patchs (budget égal) mais coûte plus à la construction. Hypothèses H3a à H3d et leur verdict : `docs/HYPOTHESES.md`.

## 4. Par type d'éclairage (test)

| Méthode | Éclairage | Rappel | FPR | F1 | AUROC |
|---|---|---|---|---|---|
| B2-Instance Norm+B3 | blur | 0.650 | 0.073 | 0.711 | 0.828 |
| B2-Instance Norm+B3 | perspective | 0.832 | 0.101 | 0.864 | 0.941 |
| B3 | blur | 0.564 | 0.143 | 0.624 | 0.774 |
| B3 | perspective | 0.738 | 0.132 | 0.791 | 0.893 |
| Vanilla | blur | 1.000 | 1.000 | 0.795 | 0.774 |
| Vanilla | perspective | 0.997 | 0.769 | 0.819 | 0.893 |

## 5. Échecs sous ombrage : défauts manqués par type (test, sévérités 1 à 3, toutes graines)

| Méthode | Catégorie | Défaut | Défauts | Manqués | Rappel |
|---|---|---|---|---|---|

Par intensité de l'ombrage (toutes catégories) :

| Méthode | Intensité | Défauts | Manqués | Rappel |
|---|---|---|---|---|

## 6. QR4 : nombre d'images de calibration

Avec α = 0.1, un seuil fini exige n ≥ 9 ; en dessous, le seuil est infini et aucun défaut n'est signalé.

| Méthode | n | FPR moyen | FPR (90ᵉ centile) | Rappel | F1 | Part de seuils finis | Tirages | Catégories |
|---|---|---|---|---|---|---|---|---|
| B3 | 0 | 0.884 | 1.000 | 0.998 | 0.807 | 1.000 | 24 | 4 |
| B3 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1200 | 4 |
| B3 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1200 | 4 |
| B3 | 10 | 0.134 | 0.350 | 0.639 | 0.690 | 1.000 | 1200 | 4 |
| B3 | 20 | 0.138 | 0.350 | 0.652 | 0.703 | 1.000 | 1200 | 4 |
| B3 | 30 | 0.141 | 0.357 | 0.656 | 0.709 | 1.000 | 1200 | 4 |
| B3 | 40 | 0.140 | 0.357 | 0.658 | 0.710 | 1.000 | 1200 | 4 |
| B3 | 50 | 0.169 | 0.400 | 0.551 | 0.611 | 1.000 | 600 | 2 |
| B2-Instance Norm+B3 | 0 | 0.692 | 1.000 | 0.994 | 0.863 | 1.000 | 24 | 4 |
| B2-Instance Norm+B3 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1200 | 4 |
| B2-Instance Norm+B3 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1200 | 4 |
| B2-Instance Norm+B3 | 10 | 0.087 | 0.200 | 0.713 | 0.758 | 1.000 | 1200 | 4 |
| B2-Instance Norm+B3 | 20 | 0.089 | 0.200 | 0.730 | 0.776 | 1.000 | 1200 | 4 |
| B2-Instance Norm+B3 | 30 | 0.091 | 0.172 | 0.741 | 0.786 | 1.000 | 1200 | 4 |
| B2-Instance Norm+B3 | 40 | 0.094 | 0.172 | 0.743 | 0.788 | 1.000 | 1200 | 4 |
| B2-Instance Norm+B3 | 50 | 0.105 | 0.172 | 0.602 | 0.665 | 1.000 | 600 | 2 |

n = 0 : aucune image du nouvel éclairage, la limite d'origine est gardée. Les grandes valeurs de n ne sont possibles que pour les catégories qui ont assez d'images de calibration (colonne « Catégories »).

## 7. Localisation (AU-PRO à FPR pixel 30 %, test)

B3 ne modifie que le seuil image : sa localisation est celle de Vanilla.

| Variante | Éclairage | AU-PRO | écart-type | AUROC pixel |
|---|---|---|---|---|
| instance_norm | clean | 0.943 | – | 0.986 |
| instance_norm | shifted | 0.877 | – | 0.963 |
| vanilla | clean | 0.944 | – | 0.988 |
| vanilla | shifted | 0.863 | – | 0.963 |

## 8. Coûts (QR5)

| Variante | Banque (Mo) | Patchs en banque | Construction (s) | Latence GPU p50 (ms) | Latence GPU p95 (ms) | Pic mémoire GPU (Mo) | Adaptation B2 (s) | Calibration B3 (s) |
|---|---|---|---|---|---|---|---|---|
| instance_norm | 93.0 | 15871.5 | 60.0 | 36.9 | 38.5 | 2285.5 | 0.0 | 2.0 |
| vanilla | 93.0 | 15871.5 | 62.6 | 35.8 | 37.4 | 2285.5 | 0.0 | 1.9 |

Latence : une image, carte de chaleur comprise, après 5 passages d'échauffement, sur 30 répétitions ; GPU : l'appareil indiqué dans run_info.json. Latence sur processeur pas encore mesurée (`python -m src.protocol.latency_cpu --data-root …`). B3 ne change que le seuil : il ne coûte rien de plus à l'inférence. B1 garde exactement autant de patchs que Vanilla (budget égal) : son surcoût est à la construction, pas à l'inférence. Le pic mémoire GPU est mesuré par catégorie, toutes variantes chargées ; le pic de RAM du processus est dans run_info.json.

## 9. Éclairage d'origine (contrôle)

| Méthode | Rappel | FPR | F1 |
|---|---|---|---|
| B2-Instance Norm | 0.949 | 0.076 | 0.962 |
| B2-Instance Norm+B3 | 0.949 | 0.076 | 0.962 |
| B3 | 0.964 | 0.163 | 0.957 |
| Oracle (diagnostic) | – | – | 0.978 |
| Vanilla | 0.964 | 0.163 | 0.957 |

## 10. Exemple recalculé à la main

Exemple recalculé : B3, graine 42, carpet, perspective_s3, alpha = 0.1

- 56 scores de calibration (images normales, éclairage perspective_s3), triés : 1.634, 1.672, 1.675, 1.684, 1.686 … 1.909, 1.984, 2.104
- k = ⌈(n+1)(1−α)⌉ = ⌈57 × 0.90⌉ = 52 → seuil = 52ᵉ plus petit score = 1.8976
- Test : 20 normales, 62 défauts ; décision « défaut » si score > seuil
- TP = 57, FP = 3, TN = 17, FN = 5
- Rappel = TP / (TP + FN) = 57/62 = 0.919
- FPR = FP / (FP + TN) = 3/20 = 0.150
- F1 = 2TP / (2TP + FP + FN) = 114/122 = 0.934

## 11. QR1 : la dérive des statistiques du réseau explique-t-elle la baisse ?

Corrélation de Spearman, sur tous les blocs (graine × catégorie × éclairage), entre la dérive moyenne des statistiques de canal d'une couche et la baisse de Vanilla par rapport à l'éclairage d'origine. Les blocs partagent les mêmes images : la p-valeur est indicative.

| Couche | Baisse de | ρ de Spearman | p | Blocs | Dérive moyenne |
|---|---|---|---|---|---|
| layer2 | auroc_drop | 0.406 | 0.049 | 24 | 0.964 |
| layer2 | f1_drop | 0.215 | 0.313 | 24 | 0.964 |
| layer2 | au_pro_drop | 0.640 | 0.001 | 24 | 0.964 |
| layer3 | auroc_drop | 0.412 | 0.045 | 24 | 0.394 |
| layer3 | f1_drop | 0.344 | 0.099 | 24 | 0.394 |
| layer3 | au_pro_drop | 0.722 | 0.000 | 24 | 0.394 |

## 12. QR2 : classement ou calibration ?

Si l'AUROC baisse peu alors que le F1 au seuil source s'effondre, le problème vient surtout du seuil (calibration), corrigeable par B3 ; si l'AUROC baisse aussi, il faut corriger les caractéristiques (B1, B2).

| Éclairage | AUROC origine | AUROC modifié | F1 seuil source | F1 B3 | F1 oracle | Baisse AUROC | Écart F1 oracle − source |
|---|---|---|---|---|---|---|---|
| blur | 0.989 | 0.774 | 0.795 | 0.624 | 0.873 | 0.216 | 0.078 |
| perspective | 0.989 | 0.893 | 0.819 | 0.791 | 0.908 | 0.096 | 0.089 |

## 13. Limite de B3 : l'éclairage continue de dériver après la calibration

La garantie conforme suppose que les images de calibration ressemblent aux pièces contrôlées. Ici, la limite est calibrée sous l'intensité 1 d'un éclairage, puis utilisée quand l'éclairage passe à l'intensité 2 ou 3 ; à comparer avec une limite recalibrée sur place. Un FPR au-dessus de α = 0.1 montre que la garantie ne tient plus.

| Méthode | Testé sous | Limite calibrée sous | FPR | Rappel |
|---|---|---|---|---|
| B2-Instance Norm+B3 | intensité 2 | intensité 1 | 0.524 | 0.980 |
| B2-Instance Norm+B3 | intensité 2 | même intensité | 0.078 | 0.722 |
| B2-Instance Norm+B3 | intensité 3 | intensité 1 | 0.765 | 0.996 |
| B2-Instance Norm+B3 | intensité 3 | même intensité | 0.097 | 0.655 |
| B3 | intensité 2 | intensité 1 | 0.687 | 0.951 |
| B3 | intensité 2 | même intensité | 0.109 | 0.610 |
| B3 | intensité 3 | intensité 1 | 0.961 | 0.986 |
| B3 | intensité 3 | même intensité | 0.138 | 0.571 |

## 14. Résultats défavorables

Cas du test (catégorie × éclairage, moyenne sur graines et intensités) où B2-Instance Norm+B3 perd plus de 0,05 de F1 face à Vanilla, ou de rappel ou de F1 face à B3. Les FPR sont rappelés pour juger le compromis :

| Catégorie | Éclairage | Face à | Mesure | B2-Instance Norm+B3 | Référence | Écart | FPR B2-Instance Norm+B3 | FPR référence |
|---|---|---|---|---|---|---|---|---|
| screw | blur | Vanilla | f1 | 0.209 | 0.851 | -0.642 | 0.092 | 1.000 |
| screw | perspective | Vanilla | f1 | 0.558 | 0.879 | -0.321 | 0.092 | 0.770 |

## 15. QR6 (1/2) : anomalies logiques

Rappel par type de défaut, test. Les anomalies **logiques** sont celles où la pièce est intacte mais retournée ou mal placée (`metal_nut/flip`, `transistor/misplaced`) ; les autres sont des défauts d'aspect (rayure, trou, couleur…). Hypothèse H9 dans `docs/HYPOTHESES.md`.

| Catégorie | Défaut | Nature | Vanilla origine | Vanilla modifié | B3 modifié | B2-Instance Norm+B3 modifié |
|---|---|---|---|---|---|---|
| carpet | color | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| carpet | cut | aspect | 1.000 | 1.000 | 0.903 | 0.944 |
| carpet | hole | aspect | 1.000 | 1.000 | 0.917 | 0.944 |
| carpet | metal_contamination | aspect | 1.000 | 0.986 | 0.639 | 0.750 |
| carpet | thread | aspect | 1.000 | 1.000 | 0.910 | 0.936 |
| metal_nut | bent | aspect | 1.000 | 1.000 | 0.765 | 0.961 |
| metal_nut | color | aspect | 1.000 | 1.000 | 0.922 | 1.000 |
| metal_nut | flip | **logique** | 1.000 | 1.000 | 1.000 | 1.000 |
| metal_nut | scratch | aspect | 1.000 | 1.000 | 0.719 | 0.885 |
| screw | manipulated_front | aspect | 0.706 | 0.990 | 0.108 | 0.235 |
| screw | scratch_head | aspect | 0.882 | 1.000 | 0.157 | 0.206 |
| screw | scratch_neck | aspect | 0.941 | 1.000 | 0.471 | 0.520 |
| screw | thread_side | aspect | 0.750 | 0.990 | 0.104 | 0.115 |
| screw | thread_top | aspect | 1.000 | 1.000 | 0.219 | 0.302 |
| transistor | bent_lead | aspect | 1.000 | 1.000 | 0.619 | 0.667 |
| transistor | cut_lead | aspect | 1.000 | 1.000 | 0.619 | 0.857 |
| transistor | damaged_case | aspect | 1.000 | 1.000 | 0.643 | 0.857 |
| transistor | misplaced | **logique** | 1.000 | 1.000 | 0.786 | 0.857 |

**H9 : réfutée (critère : rappel plus bas d'au moins 0.05 dans les deux catégories).** metal_nut/flip : 1.000 contre 0.949 pour les autres défauts (écart -0.051) ; transistor/misplaced : 0.857 contre 0.794 pour les autres défauts (écart -0.063) — méthode B2-Instance Norm+B3, éclairages modifiés.

## 16. QR6 (2/2) : flou et perspective (décalages non photométriques)

Graine 42, même protocole, deux décalages qui ne touchent pas la lumière (`results/protocol_qr6`). Hypothèse H8 dans `docs/HYPOTHESES.md`.

| Méthode | Décalage | Rappel | FPR | F1 | AUROC |
|---|---|---|---|---|---|
| Vanilla | origine | 0.964 | 0.163 | 0.957 | 0.989 |
| B3 | origine | 0.964 | 0.163 | 0.957 | 0.989 |
| B2-Instance Norm | origine | 0.949 | 0.076 | 0.962 | 0.988 |
| B2-Instance Norm+B3 | origine | 0.949 | 0.076 | 0.962 | 0.988 |
| Vanilla | blur | 1.000 | 1.000 | 0.795 | 0.774 |
| B3 | blur | 0.564 | 0.143 | 0.624 | 0.774 |
| B2-Instance Norm | blur | 1.000 | 0.912 | 0.806 | 0.828 |
| B2-Instance Norm+B3 | blur | 0.650 | 0.073 | 0.711 | 0.828 |
| Vanilla | perspective | 0.997 | 0.769 | 0.819 | 0.893 |
| B3 | perspective | 0.738 | 0.132 | 0.791 | 0.893 |
| B2-Instance Norm | perspective | 0.987 | 0.473 | 0.921 | 0.941 |
| B2-Instance Norm+B3 | perspective | 0.832 | 0.101 | 0.864 | 0.941 |

**H8 : réfutée (critère de réfutation : gain d'AUROC > +0.005 sous les deux décalages).** Intensité 3 : flou : AUROC 0.699 → 0.765 (+0.066), FPR Vanilla 1.000 → B3 0.173 ; perspective : AUROC 0.829 → 0.906 (+0.076), FPR Vanilla 1.000 → B3 0.102.

## 17. Et sur d'autres catégories ? (méthode figée, hypothèse H10)

Pas encore calculé : `notebooks/categories_kaggle.ipynb` (bottle, tile, wood, graine 42, méthode figée).

## Limites

- Catégories évaluées : carpet, metal_nut, screw, transistor.
- Changements d'éclairage synthétiques ; validation sous éclairage réel à part (MVTec AD 2, `docs/MVTEC_AD2.md`).
- Les graines font varier à la fois le découpage et le coreset.
- Les intervalles bootstrap rééchantillonnent les images de test à seuil fixé : ils n'incluent pas la variabilité de la calibration (voir QR4 pour cet effet).
- Les différentes conditions d'éclairage réutilisent les mêmes images originales : elles ne sont pas indépendantes.
- La garantie de B3 est **marginale** (en moyenne sur les images d'un même éclairage) : elle ne promet rien image par image, ni si l'éclairage continue de dériver après la calibration (voir la section 13).
