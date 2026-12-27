# Résultats du protocole commun (généré automatiquement)

Graines : [42, 123, 456] · catégories : carpet, metal_nut, screw, transistor · α = 0.1 (au moins 9 images de calibration) · commit d3cd8922

Tous les chiffres sont recalculables depuis `results/protocol/scores.csv.gz` (`python -m src.protocol.analyze_protocol`).

## 1. Choix de la méthode, sur la validation uniquement

Règle fixée avant le test : F1 moyen maximal sur la validation, parmi les méthodes de FPR moyen ≤ 0.1 + 0.05. **Méthode retenue : B2-Instance Norm+B3.**

| Méthode | F1 | FPR | Rappel | FPR admissible |
|---|---|---|---|---|
| B2-Instance Norm+B3 | 0.948 | 0.070 | 0.947 | True |
| B2-CORAL | 0.927 | 0.325 | 0.978 | False |
| B1+B2-CORAL+B3 | 0.925 | 0.245 | 0.951 | False |
| B1+B2-CORAL | 0.924 | 0.321 | 0.972 | False |
| B2-CORAL+B3 | 0.918 | 0.244 | 0.941 | False |
| B3 | 0.917 | 0.222 | 0.933 | False |
| B1+B3 | 0.915 | 0.238 | 0.936 | False |
| B1 | 0.912 | 0.359 | 0.970 | False |
| B2-Flat-field+B3 | 0.910 | 0.236 | 0.931 | False |
| B2-Instance Norm | 0.903 | 0.385 | 0.992 | False |
| B2-AdaBN | 0.884 | 0.403 | 0.937 | False |
| Vanilla | 0.880 | 0.575 | 0.990 | False |
| B2-Flat-field | 0.870 | 0.586 | 0.986 | False |
| B2-AdaBN+B3 | 0.856 | 0.245 | 0.859 | False |

## 2. Test, éclairages modifiés (15 conditions), intervalles bootstrap appariés à 95 %

Rappel et FPR sont présentés ensemble : une baisse des fausses alertes ne doit pas masquer des défauts manqués.

| Méthode | Rappel | FPR | F1 | Δ F1 vs Vanilla |
|---|---|---|---|---|
| Vanilla | 0.989 [0.987 ; 0.991] | 0.562 [0.552 ; 0.573] | 0.881 [0.878 ; 0.883] | – |
| B3 | 0.927 [0.923 ; 0.931] | 0.226 [0.215 ; 0.238] | 0.910 [0.906 ; 0.913] | 0.029 [0.025 ; 0.032] |
| B2-Instance Norm | 0.991 [0.989 ; 0.993] | 0.380 [0.369 ; 0.391] | 0.904 [0.901 ; 0.906] | 0.023 [0.020 ; 0.026] |
| B2-Instance Norm+B3 | 0.931 [0.926 ; 0.935] | 0.093 [0.084 ; 0.102] | 0.936 [0.932 ; 0.940] | 0.056 [0.051 ; 0.059] |
| B2-AdaBN | 0.923 [0.918 ; 0.928] | 0.381 [0.371 ; 0.390] | 0.879 [0.875 ; 0.882] | -0.002 [-0.006 ; 0.002] |
| B2-AdaBN+B3 | 0.844 [0.839 ; 0.850] | 0.236 [0.227 ; 0.245] | 0.851 [0.846 ; 0.856] | -0.029 [-0.035 ; -0.025] |
| B2-CORAL | 0.977 [0.974 ; 0.979] | 0.301 [0.288 ; 0.314] | 0.931 [0.928 ; 0.934] | 0.050 [0.047 ; 0.053] |
| B2-CORAL+B3 | 0.931 [0.927 ; 0.935] | 0.210 [0.199 ; 0.222] | 0.917 [0.914 ; 0.921] | 0.037 [0.033 ; 0.040] |
| B2-Flat-field | 0.988 [0.986 ; 0.990] | 0.561 [0.551 ; 0.572] | 0.873 [0.871 ; 0.876] | -0.008 [-0.010 ; -0.005] |
| B2-Flat-field+B3 | 0.925 [0.921 ; 0.929] | 0.231 [0.220 ; 0.244] | 0.904 [0.901 ; 0.908] | 0.024 [0.020 ; 0.027] |
| B1 | 0.965 [0.962 ; 0.968] | 0.348 [0.336 ; 0.361] | 0.910 [0.908 ; 0.913] | 0.030 [0.027 ; 0.032] |
| B1+B3 | 0.926 [0.922 ; 0.930] | 0.223 [0.212 ; 0.235] | 0.907 [0.903 ; 0.911] | 0.026 [0.022 ; 0.029] |
| B1+B2-CORAL | 0.968 [0.965 ; 0.970] | 0.302 [0.290 ; 0.314] | 0.922 [0.919 ; 0.925] | 0.042 [0.039 ; 0.044] |
| B1+B2-CORAL+B3 | 0.938 [0.934 ; 0.942] | 0.237 [0.226 ; 0.249] | 0.915 [0.912 ; 0.919] | 0.034 [0.031 ; 0.037] |

Moyenne ± écart-type entre graines, avec le nombre moyen de défauts manqués et de fausses alertes par bloc :

| Méthode | Rappel | FPR | F1 | AUROC | AP | FPR à rappel 90 % | FPR − α | Défauts manqués | Fausses alertes |
|---|---|---|---|---|---|---|---|---|---|
| B1 | 0.965 ± 0.012 | 0.348 ± 0.039 | 0.910 ± 0.015 | 0.967 | 0.988 | 0.097 | 0.248 | 2.8 | 8.5 |
| B1+B2-CORAL | 0.968 ± 0.014 | 0.302 ± 0.042 | 0.922 ± 0.016 | 0.970 | 0.989 | 0.090 | 0.202 | 2.6 | 7.2 |
| B1+B2-CORAL+B3 | 0.938 ± 0.007 | 0.237 ± 0.029 | 0.915 ± 0.019 | 0.970 | 0.989 | 0.090 | 0.137 | 5.0 | 5.6 |
| B1+B3 | 0.926 ± 0.002 | 0.223 ± 0.031 | 0.907 ± 0.015 | 0.967 | 0.988 | 0.097 | 0.123 | 6.0 | 5.3 |
| B2-AdaBN | 0.923 ± 0.020 | 0.381 ± 0.042 | 0.879 ± 0.013 | 0.941 | 0.971 | 0.191 | 0.281 | 5.3 | 9.6 |
| B2-AdaBN+B3 | 0.844 ± 0.018 | 0.236 ± 0.023 | 0.851 ± 0.008 | 0.941 | 0.971 | 0.191 | 0.136 | 10.6 | 5.5 |
| B2-CORAL | 0.977 ± 0.012 | 0.301 ± 0.021 | 0.931 ± 0.010 | 0.969 | 0.988 | 0.090 | 0.201 | 1.8 | 7.2 |
| B2-CORAL+B3 | 0.931 ± 0.012 | 0.210 ± 0.022 | 0.917 ± 0.013 | 0.969 | 0.988 | 0.090 | 0.110 | 5.6 | 4.9 |
| B2-Flat-field | 0.988 ± 0.003 | 0.561 ± 0.004 | 0.873 ± 0.006 | 0.962 | 0.985 | 0.105 | 0.461 | 0.9 | 14.9 |
| B2-Flat-field+B3 | 0.925 ± 0.005 | 0.231 ± 0.021 | 0.904 ± 0.014 | 0.962 | 0.985 | 0.105 | 0.131 | 5.8 | 5.6 |
| B2-Instance Norm | 0.991 ± 0.005 | 0.380 ± 0.075 | 0.904 ± 0.026 | 0.975 | 0.987 | 0.084 | 0.280 | 0.6 | 11.1 |
| B2-Instance Norm+B3 | 0.931 ± 0.017 | 0.093 ± 0.027 | 0.936 ± 0.008 | 0.975 | 0.987 | 0.084 | -0.007 | 4.7 | 2.5 |
| B3 | 0.927 ± 0.011 | 0.226 ± 0.037 | 0.910 ± 0.009 | 0.959 | 0.984 | 0.110 | 0.126 | 5.7 | 5.4 |
| Oracle (diagnostic) | – ± – | – ± – | 0.959 ± 0.006 | 0.959 | 0.984 | – | – | – | – |
| Vanilla | 0.989 ± 0.006 | 0.562 ± 0.018 | 0.881 ± 0.011 | 0.959 | 0.984 | 0.110 | 0.462 | 0.9 | 14.4 |

« FPR à rappel 90 % » compare les méthodes à rappel égal (seuil choisi sur les données évaluées : diagnostic de classement, comme l'AUROC). « FPR − α » est l'écart de calibration : proche de 0 ou négatif, la promesse du seuil conforme est tenue.


## 3. Méthode retenue face à B3

| Méthode | Rappel | FPR | F1 | Δ F1 vs B3 |
|---|---|---|---|---|
| B3 | 0.927 [0.923 ; 0.931] | 0.226 [0.215 ; 0.238] | 0.910 [0.906 ; 0.913] | – |
| B2-Instance Norm+B3 | 0.931 [0.926 ; 0.935] | 0.093 [0.084 ; 0.102] | 0.936 [0.932 ; 0.940] | 0.026 [0.022 ; 0.030] |

Un intervalle de différence qui contient 0 signifie que le gain n'est **pas établi**.

## 3 bis. Tests appariés (Wilcoxon signé, correction de Holm)

Mêmes blocs que plus haut (graine × catégorie × éclairage modifié, test) ; pour chaque paire, l'écart A − B bloc par bloc. « Part des blocs où A fait mieux » : pour le FPR, mieux veut dire plus bas, donc l'écart négatif. Les blocs partagent les mêmes images d'origine : ces p-valeurs complètent les intervalles bootstrap, elles ne les remplacent pas.

| A | B | Mesure | Blocs | Écart moyen | Écart médian | Part des blocs où A fait mieux | p | p (Holm) |
|---|---|---|---|---|---|---|---|---|
| B2-Instance Norm+B3 | Vanilla | f1 | 180 | +0.056 | +0.040 | 0.73 | 7.0e-17 | 4.2e-16 |
| B2-Instance Norm+B3 | B3 | f1 | 180 | +0.026 | +0.017 | 0.71 | 5.8e-13 | 2.9e-12 |
| B3 | Vanilla | f1 | 180 | +0.029 | +0.008 | 0.56 | 9.9e-05 | 9.9e-05 |
| B3 | Vanilla | fpr | 180 | -0.336 | -0.258 | 0.95 | 1.5e-22 | 1.2e-21 |
| B2-Instance Norm+B3 | B3 | fpr | 180 | -0.133 | -0.067 | 0.86 | 2.5e-18 | 1.7e-17 |
| B2-Instance Norm+B3 | B2-Instance Norm | f1 | 180 | +0.032 | +0.008 | 0.55 | 2.5e-07 | 7.6e-07 |
| B2-Instance Norm | Vanilla | auroc | 180 | +0.015 | +0.003 | 0.68 | 1.4e-10 | 5.6e-10 |
| B1 | Vanilla | auroc | 180 | +0.008 | +0.001 | 0.57 | 9.0e-07 | 1.8e-06 |

## 3 ter. QR3 : quelle brique aide quoi ?

Chaque brique **seule**, face à Vanilla, sur le test (éclairages modifiés, 3 graines). Classement : écart d'AUROC, qui ne dépend d'aucune limite. Calibration : écart de FPR avec la limite propre à la méthode, et distance à α. B3 ne touche pas aux scores : son écart d'AUROC est nul par construction.

| Brique | Δ AUROC (classement) | Δ FPR (calibration) | FPR − α | Δ rappel | Patchs en banque | Construction (s) |
|---|---|---|---|---|---|---|
| B3 : limite conforme | +0.000 | -0.336 | +0.126 | -0.062 | 15872 | 62 |
| B2 (b) : Instance Norm | +0.015 | -0.183 | +0.280 | +0.002 | 15872 | 61 |
| B2 (a) : AdaBN | -0.019 | -0.182 | +0.281 | -0.066 | 15872 | 63 |
| B2 (c) : CORAL | +0.009 | -0.261 | +0.201 | -0.012 | 15872 | 5 |
| B2 : Flat-field (exploratoire) | +0.002 | -0.001 | +0.461 | -0.001 | 15872 | 61 |
| B1 : banque invariante | +0.008 | -0.214 | +0.248 | -0.024 | 15872 | 184 |

Construction de Vanilla : 62 s ; CORAL réutilise la banque de Vanilla, son temps ne compte que le calcul des moments. B1 garde le même nombre de patchs (budget égal) mais coûte plus à la construction. Hypothèses H3a à H3d et leur verdict : `docs/HYPOTHESES.md`.

## 4. Par type d'éclairage (test)

| Méthode | Éclairage | Rappel | FPR | F1 | AUROC |
|---|---|---|---|---|---|
| B2-Instance Norm+B3 | brightness | 0.931 | 0.084 | 0.941 | 0.977 |
| B2-Instance Norm+B3 | color_temperature | 0.921 | 0.086 | 0.928 | 0.976 |
| B2-Instance Norm+B3 | contrast | 0.945 | 0.090 | 0.948 | 0.979 |
| B2-Instance Norm+B3 | gamma | 0.907 | 0.111 | 0.917 | 0.958 |
| B2-Instance Norm+B3 | shading | 0.950 | 0.093 | 0.946 | 0.983 |
| B3 | brightness | 0.936 | 0.238 | 0.917 | 0.958 |
| B3 | color_temperature | 0.928 | 0.190 | 0.916 | 0.977 |
| B3 | contrast | 0.924 | 0.252 | 0.895 | 0.952 |
| B3 | gamma | 0.915 | 0.204 | 0.913 | 0.958 |
| B3 | shading | 0.930 | 0.247 | 0.908 | 0.951 |
| Vanilla | brightness | 0.989 | 0.548 | 0.885 | 0.958 |
| Vanilla | color_temperature | 1.000 | 0.745 | 0.856 | 0.977 |
| Vanilla | contrast | 0.984 | 0.551 | 0.866 | 0.952 |
| Vanilla | gamma | 0.986 | 0.567 | 0.873 | 0.958 |
| Vanilla | shading | 0.987 | 0.400 | 0.924 | 0.951 |

## 5. Échecs sous ombrage : défauts manqués par type (test, sévérités 1 à 3, toutes graines)

| Méthode | Catégorie | Défaut | Défauts | Manqués | Rappel |
|---|---|---|---|---|---|
| B3 | carpet | metal_contamination | 108 | 4 | 0.963 |
| B2-Instance Norm+B3 | carpet | thread | 117 | 3 | 0.974 |
| B2-Instance Norm+B3 | carpet | metal_contamination | 108 | 2 | 0.981 |
| B3 | carpet | thread | 117 | 1 | 0.991 |
| B2-Instance Norm+B3 | carpet | color | 117 | 0 | 1.000 |
| B2-Instance Norm+B3 | carpet | cut | 108 | 0 | 1.000 |
| B2-Instance Norm+B3 | carpet | hole | 108 | 0 | 1.000 |
| B3 | carpet | color | 117 | 0 | 1.000 |
| B3 | carpet | cut | 108 | 0 | 1.000 |
| B3 | carpet | hole | 108 | 0 | 1.000 |
| B2-Instance Norm+B3 | metal_nut | bent | 153 | 0 | 1.000 |
| B2-Instance Norm+B3 | metal_nut | color | 135 | 0 | 1.000 |
| B2-Instance Norm+B3 | metal_nut | flip | 144 | 0 | 1.000 |
| B2-Instance Norm+B3 | metal_nut | scratch | 144 | 0 | 1.000 |
| B3 | metal_nut | bent | 153 | 0 | 1.000 |
| B3 | metal_nut | color | 135 | 0 | 1.000 |
| B3 | metal_nut | flip | 144 | 0 | 1.000 |
| B3 | metal_nut | scratch | 144 | 0 | 1.000 |
| B3 | screw | thread_side | 144 | 60 | 0.583 |
| B2-Instance Norm+B3 | screw | thread_side | 144 | 59 | 0.590 |
| B3 | screw | scratch_head | 153 | 55 | 0.641 |
| B3 | screw | manipulated_front | 153 | 52 | 0.660 |
| B2-Instance Norm+B3 | screw | manipulated_front | 153 | 47 | 0.693 |
| B3 | screw | thread_top | 144 | 20 | 0.861 |
| B3 | screw | scratch_neck | 153 | 14 | 0.908 |
| B2-Instance Norm+B3 | screw | scratch_head | 153 | 10 | 0.935 |
| B2-Instance Norm+B3 | screw | scratch_neck | 153 | 10 | 0.935 |
| B2-Instance Norm+B3 | screw | thread_top | 144 | 9 | 0.938 |
| B2-Instance Norm+B3 | transistor | bent_lead | 63 | 2 | 0.968 |
| B2-Instance Norm+B3 | transistor | misplaced | 63 | 1 | 0.984 |
| B2-Instance Norm+B3 | transistor | cut_lead | 63 | 0 | 1.000 |
| B2-Instance Norm+B3 | transistor | damaged_case | 63 | 0 | 1.000 |
| B3 | transistor | bent_lead | 63 | 0 | 1.000 |
| B3 | transistor | cut_lead | 63 | 0 | 1.000 |
| B3 | transistor | damaged_case | 63 | 0 | 1.000 |
| B3 | transistor | misplaced | 63 | 0 | 1.000 |

Par intensité de l'ombrage (toutes catégories) :

| Méthode | Intensité | Défauts | Manqués | Rappel |
|---|---|---|---|---|
| B2-Instance Norm+B3 | 1 | 711 | 39 | 0.945 |
| B2-Instance Norm+B3 | 2 | 711 | 43 | 0.940 |
| B2-Instance Norm+B3 | 3 | 711 | 61 | 0.914 |
| B3 | 1 | 711 | 43 | 0.940 |
| B3 | 2 | 711 | 54 | 0.924 |
| B3 | 3 | 711 | 109 | 0.847 |
| Vanilla | 1 | 711 | 35 | 0.951 |
| Vanilla | 2 | 711 | 3 | 0.996 |
| Vanilla | 3 | 711 | 0 | 1.000 |

## 6. QR4 : nombre d'images de calibration

Avec α = 0.1, un seuil fini exige n ≥ 9 ; en dessous, le seuil est infini et aucun défaut n'est signalé.

| Méthode | n | FPR moyen | FPR (90ᵉ centile) | Rappel | F1 | Part de seuils finis | Tirages | Catégories |
|---|---|---|---|---|---|---|---|---|
| B3 | 0 | 0.562 | 1.000 | 0.989 | 0.881 | 1.000 | 180 | 4 |
| B3 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 9000 | 4 |
| B3 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 9000 | 4 |
| B3 | 10 | 0.207 | 0.500 | 0.900 | 0.895 | 1.000 | 9000 | 4 |
| B3 | 20 | 0.227 | 0.500 | 0.920 | 0.905 | 1.000 | 9000 | 4 |
| B3 | 30 | 0.230 | 0.500 | 0.924 | 0.907 | 1.000 | 9000 | 4 |
| B3 | 40 | 0.231 | 0.500 | 0.927 | 0.908 | 1.000 | 9000 | 4 |
| B3 | 50 | 0.346 | 0.550 | 0.875 | 0.874 | 1.000 | 4500 | 2 |
| B2-Instance Norm+B3 | 0 | 0.380 | 1.000 | 0.991 | 0.904 | 1.000 | 180 | 4 |
| B2-Instance Norm+B3 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 9000 | 4 |
| B2-Instance Norm+B3 | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 9000 | 4 |
| B2-Instance Norm+B3 | 10 | 0.094 | 0.250 | 0.911 | 0.924 | 1.000 | 9000 | 4 |
| B2-Instance Norm+B3 | 20 | 0.099 | 0.207 | 0.925 | 0.931 | 1.000 | 9000 | 4 |
| B2-Instance Norm+B3 | 30 | 0.100 | 0.200 | 0.929 | 0.933 | 1.000 | 9000 | 4 |
| B2-Instance Norm+B3 | 40 | 0.100 | 0.200 | 0.931 | 0.935 | 1.000 | 9000 | 4 |
| B2-Instance Norm+B3 | 50 | 0.123 | 0.207 | 0.902 | 0.925 | 1.000 | 4500 | 2 |

n = 0 : aucune image du nouvel éclairage, la limite d'origine est gardée. Les grandes valeurs de n ne sont possibles que pour les catégories qui ont assez d'images de calibration (colonne « Catégories »).

## 7. Localisation (AU-PRO à FPR pixel 30 %, test)

B3 ne modifie que le seuil image : sa localisation est celle de Vanilla.

| Variante | Éclairage | AU-PRO | écart-type | AUROC pixel |
|---|---|---|---|---|
| adabn | clean | 0.932 | 0.001 | 0.985 |
| adabn | shifted | 0.923 | 0.000 | 0.982 |
| b1 | clean | 0.947 | 0.002 | 0.988 |
| b1 | shifted | 0.936 | 0.003 | 0.985 |
| b1_coral | clean | 0.946 | 0.002 | 0.988 |
| b1_coral | shifted | 0.943 | 0.002 | 0.987 |
| coral | clean | 0.947 | 0.002 | 0.988 |
| coral | shifted | 0.944 | 0.002 | 0.987 |
| flatfield | clean | 0.946 | 0.002 | 0.987 |
| flatfield | shifted | 0.933 | 0.002 | 0.983 |
| instance_norm | clean | 0.945 | 0.002 | 0.985 |
| instance_norm | shifted | 0.936 | 0.002 | 0.982 |
| vanilla | clean | 0.946 | 0.003 | 0.988 |
| vanilla | shifted | 0.920 | 0.003 | 0.980 |

## 8. Coûts (QR5)

| Variante | Banque (Mo) | Patchs en banque | Construction (s) | Latence GPU p50 (ms) | Latence GPU p95 (ms) | Pic mémoire GPU (Mo) | Adaptation B2 (s) | Calibration B3 (s) |
|---|---|---|---|---|---|---|---|---|
| adabn | 93.0 | 15871.5 | 63.1 | 38.1 | 40.1 | 9220.5 | 0.8 | 2.0 |
| b1 | 93.0 | 15871.5 | 184.1 | 38.1 | 39.9 | 9220.5 | 0.0 | 2.0 |
| b1_coral | 93.0 | 15871.5 | 194.4 | 37.9 | 39.5 | 9220.5 | 2.4 | 2.1 |
| coral | 93.0 | 15871.5 | 5.4 | 38.0 | 39.9 | 9220.5 | 2.4 | 2.1 |
| flatfield | 93.0 | 15871.5 | 61.3 | 45.9 | 49.6 | 9220.5 | 0.0 | 2.6 |
| instance_norm | 93.0 | 15871.5 | 60.7 | 38.7 | 40.5 | 9220.5 | 0.0 | 2.0 |
| vanilla | 93.0 | 15871.5 | 61.8 | 38.0 | 40.0 | 9220.5 | 0.0 | 2.0 |

Latence : une image, carte de chaleur comprise, après 5 passages d'échauffement, sur 30 répétitions ; GPU : l'appareil indiqué dans run_info.json. Latence sur processeur pas encore mesurée (`python -m src.protocol.latency_cpu --data-root …`). B3 ne change que le seuil : il ne coûte rien de plus à l'inférence. B1 garde exactement autant de patchs que Vanilla (budget égal) : son surcoût est à la construction, pas à l'inférence. Le pic mémoire GPU est mesuré par catégorie, toutes variantes chargées ; le pic de RAM du processus est dans run_info.json.

## 9. Éclairage d'origine (contrôle)

| Méthode | Rappel | FPR | F1 |
|---|---|---|---|
| B1 | 0.948 | 0.202 | 0.927 |
| B1+B2-CORAL | 0.961 | 0.294 | 0.921 |
| B1+B2-CORAL+B3 | 0.938 | 0.248 | 0.914 |
| B1+B3 | 0.948 | 0.202 | 0.927 |
| B2-AdaBN | 0.902 | 0.287 | 0.888 |
| B2-AdaBN+B3 | 0.902 | 0.287 | 0.888 |
| B2-CORAL | 0.975 | 0.251 | 0.940 |
| B2-CORAL+B3 | 0.925 | 0.198 | 0.916 |
| B2-Flat-field | 0.962 | 0.233 | 0.930 |
| B2-Flat-field+B3 | 0.962 | 0.233 | 0.930 |
| B2-Instance Norm | 0.964 | 0.110 | 0.951 |
| B2-Instance Norm+B3 | 0.964 | 0.110 | 0.951 |
| B3 | 0.965 | 0.198 | 0.945 |
| Oracle (diagnostic) | – | – | 0.975 |
| Vanilla | 0.965 | 0.198 | 0.945 |

## 10. Exemple recalculé à la main

Exemple recalculé : B3, graine 42, carpet, color_temperature_s1, alpha = 0.1

- 56 scores de calibration (images normales, éclairage color_temperature_s1), triés : 1.414, 1.435, 1.438, 1.446, 1.449 … 1.663, 1.667, 1.749
- k = ⌈(n+1)(1−α)⌉ = ⌈57 × 0.90⌉ = 52 → seuil = 52ᵉ plus petit score = 1.6261
- Test : 20 normales, 62 défauts ; décision « défaut » si score > seuil
- TP = 62, FP = 9, TN = 11, FN = 0
- Rappel = TP / (TP + FN) = 62/62 = 1.000
- FPR = FP / (FP + TN) = 9/20 = 0.450
- F1 = 2TP / (2TP + FP + FN) = 124/133 = 0.932

## 11. QR1 : la dérive des statistiques du réseau explique-t-elle la baisse ?

Corrélation de Spearman, sur tous les blocs (graine × catégorie × éclairage), entre la dérive moyenne des statistiques de canal d'une couche et la baisse de Vanilla par rapport à l'éclairage d'origine. Les blocs partagent les mêmes images : la p-valeur est indicative.

| Couche | Baisse de | ρ de Spearman | p | Blocs | Dérive moyenne |
|---|---|---|---|---|---|
| layer2 | auroc_drop | 0.409 | 0.000 | 180 | 0.989 |
| layer2 | f1_drop | 0.529 | 0.000 | 180 | 0.989 |
| layer2 | au_pro_drop | 0.494 | 0.000 | 180 | 0.989 |
| layer3 | auroc_drop | 0.437 | 0.000 | 180 | 0.198 |
| layer3 | f1_drop | 0.536 | 0.000 | 180 | 0.198 |
| layer3 | au_pro_drop | 0.535 | 0.000 | 180 | 0.198 |

## 12. QR2 : classement ou calibration ?

Si l'AUROC baisse peu alors que le F1 au seuil source s'effondre, le problème vient surtout du seuil (calibration), corrigeable par B3 ; si l'AUROC baisse aussi, il faut corriger les caractéristiques (B1, B2).

| Éclairage | AUROC origine | AUROC modifié | F1 seuil source | F1 B3 | F1 oracle | Baisse AUROC | Écart F1 oracle − source |
|---|---|---|---|---|---|---|---|
| brightness | 0.980 | 0.958 | 0.885 | 0.917 | 0.959 | 0.022 | 0.075 |
| color_temperature | 0.980 | 0.977 | 0.856 | 0.916 | 0.962 | 0.003 | 0.106 |
| contrast | 0.980 | 0.952 | 0.866 | 0.895 | 0.956 | 0.028 | 0.090 |
| gamma | 0.980 | 0.958 | 0.873 | 0.913 | 0.953 | 0.022 | 0.081 |
| shading | 0.980 | 0.951 | 0.924 | 0.908 | 0.963 | 0.029 | 0.040 |

## 13. Limite de B3 : l'éclairage continue de dériver après la calibration

La garantie conforme suppose que les images de calibration ressemblent aux pièces contrôlées. Ici, la limite est calibrée sous l'intensité 1 d'un éclairage, puis utilisée quand l'éclairage passe à l'intensité 2 ou 3 ; à comparer avec une limite recalibrée sur place. Un FPR au-dessus de α = 0.1 montre que la garantie ne tient plus.

| Méthode | Testé sous | Limite calibrée sous | FPR | Rappel |
|---|---|---|---|---|
| B2-Instance Norm+B3 | intensité 2 | intensité 1 | 0.261 | 0.988 |
| B2-Instance Norm+B3 | intensité 2 | même intensité | 0.105 | 0.941 |
| B2-Instance Norm+B3 | intensité 3 | intensité 1 | 0.569 | 0.998 |
| B2-Instance Norm+B3 | intensité 3 | même intensité | 0.085 | 0.892 |
| B3 | intensité 2 | intensité 1 | 0.481 | 0.993 |
| B3 | intensité 2 | même intensité | 0.231 | 0.932 |
| B3 | intensité 3 | intensité 1 | 0.873 | 1.000 |
| B3 | intensité 3 | même intensité | 0.228 | 0.890 |

## 14. Résultats défavorables

Cas du test (catégorie × éclairage, moyenne sur graines et intensités) où B2-Instance Norm+B3 perd plus de 0,05 de F1 face à Vanilla, ou de rappel ou de F1 face à B3. Les FPR sont rappelés pour juger le compromis :

| Catégorie | Éclairage | Face à | Mesure | B2-Instance Norm+B3 | Référence | Écart | FPR B2-Instance Norm+B3 | FPR référence |
|---|---|---|---|---|---|---|---|---|
| transistor | color_temperature | B3 | recall | 0.909 | 0.972 | -0.063 | 0.114 | 0.124 |
| transistor | gamma | B3 | recall | 0.845 | 0.964 | -0.119 | 0.087 | 0.061 |
| transistor | gamma | B3 | f1 | 0.846 | 0.938 | -0.092 | 0.087 | 0.061 |

## 15. QR6 (1/2) : anomalies logiques

Rappel par type de défaut, test. Les anomalies **logiques** sont celles où la pièce est intacte mais retournée ou mal placée (`metal_nut/flip`, `transistor/misplaced`) ; les autres sont des défauts d'aspect (rayure, trou, couleur…). Hypothèse H9 dans `docs/HYPOTHESES.md`.

| Catégorie | Défaut | Nature | Vanilla origine | Vanilla modifié | B3 modifié | B2-Instance Norm+B3 modifié |
|---|---|---|---|---|---|---|
| carpet | color | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| carpet | cut | aspect | 1.000 | 1.000 | 1.000 | 1.000 |
| carpet | hole | aspect | 1.000 | 1.000 | 0.998 | 1.000 |
| carpet | metal_contamination | aspect | 1.000 | 0.993 | 0.967 | 0.993 |
| carpet | thread | aspect | 1.000 | 1.000 | 0.997 | 0.986 |
| metal_nut | bent | aspect | 1.000 | 1.000 | 0.978 | 0.987 |
| metal_nut | color | aspect | 1.000 | 1.000 | 0.981 | 0.997 |
| metal_nut | flip | **logique** | 1.000 | 1.000 | 1.000 | 1.000 |
| metal_nut | scratch | aspect | 1.000 | 1.000 | 0.982 | 0.997 |
| screw | manipulated_front | aspect | 0.725 | 0.914 | 0.614 | 0.665 |
| screw | scratch_head | aspect | 0.882 | 0.969 | 0.685 | 0.918 |
| screw | scratch_neck | aspect | 0.961 | 0.993 | 0.937 | 0.920 |
| screw | thread_side | aspect | 0.750 | 0.919 | 0.585 | 0.543 |
| screw | thread_top | aspect | 0.979 | 0.997 | 0.939 | 0.958 |
| transistor | bent_lead | aspect | 1.000 | 1.000 | 0.984 | 0.886 |
| transistor | cut_lead | aspect | 1.000 | 1.000 | 1.000 | 0.965 |
| transistor | damaged_case | aspect | 1.000 | 1.000 | 0.997 | 0.952 |
| transistor | misplaced | **logique** | 1.000 | 0.997 | 0.930 | 0.914 |

**H9 : réfutée (critère : rappel plus bas d'au moins 0.05 dans les deux catégories).** metal_nut/flip : 1.000 contre 0.994 pour les autres défauts (écart -0.006) ; transistor/misplaced : 0.914 contre 0.934 pour les autres défauts (écart +0.020) — méthode B2-Instance Norm+B3, éclairages modifiés.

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

Catégories jamais utilisées dans l'étude : bottle, tile, wood ; graine 42 ; méthode B2-Instance Norm+B3 imposée (aucun nouveau réglage) ; test, éclairages modifiés.

| Méthode | Rappel | FPR | F1 | AUROC |
|---|---|---|---|---|
| Vanilla | 0.999 | 0.701 | 0.897 | 0.985 |
| B3 | 0.975 | 0.205 | 0.953 | 0.985 |
| B2-Instance Norm | 0.984 | 0.229 | 0.959 | 0.990 |
| B2-Instance Norm+B3 | 0.984 | 0.090 | 0.978 | 0.990 |

B2-Instance Norm+B3 face à B3 (bootstrap apparié à 95 %) : ΔF1 = +0.025 [+0.019 ; +0.031], ΔFPR = -0.114 [-0.138 ; -0.090].

Par catégorie :

| Catégorie | Méthode | Rappel | FPR | F1 | AUROC |
|---|---|---|---|---|---|
| bottle | B2-Instance Norm | 1.000 | 0.352 | 0.950 | 1.000 |
| tile | B2-Instance Norm | 1.000 | 0.038 | 0.993 | 1.000 |
| wood | B2-Instance Norm | 0.953 | 0.297 | 0.933 | 0.969 |
| bottle | B2-Instance Norm+B3 | 1.000 | 0.000 | 1.000 | 1.000 |
| tile | B2-Instance Norm+B3 | 0.999 | 0.035 | 0.993 | 1.000 |
| wood | B2-Instance Norm+B3 | 0.952 | 0.236 | 0.941 | 0.969 |
| bottle | B3 | 0.933 | 0.062 | 0.946 | 0.972 |
| tile | B3 | 1.000 | 0.116 | 0.978 | 1.000 |
| wood | B3 | 0.991 | 0.436 | 0.934 | 0.984 |
| bottle | Vanilla | 1.000 | 0.895 | 0.877 | 0.972 |
| tile | Vanilla | 1.000 | 0.617 | 0.898 | 1.000 |
| wood | Vanilla | 0.997 | 0.590 | 0.917 | 0.984 |

**H10 : non réfutée** (critère : F1 ≥ B3, F1 > Vanilla et FPR < B3, catégories réunies).

## Limites

- Catégories évaluées : carpet, metal_nut, screw, transistor.
- Changements d'éclairage synthétiques ; validation sous éclairage réel à part (MVTec AD 2, `docs/MVTEC_AD2.md`).
- Les graines font varier à la fois le découpage et le coreset.
- Les intervalles bootstrap rééchantillonnent les images de test à seuil fixé : ils n'incluent pas la variabilité de la calibration (voir QR4 pour cet effet).
- Les différentes conditions d'éclairage réutilisent les mêmes images originales : elles ne sont pas indépendantes.
- La garantie de B3 est **marginale** (en moyenne sur les images d'un même éclairage) : elle ne promet rien image par image, ni si l'éclairage continue de dériver après la calibration (voir la section 13).
