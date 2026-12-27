# MVTec AD 2 : validation sous de vrais changements d'éclairage (généré automatiquement)

Protocole figé avant le calcul : [`docs/MVTEC_AD2.md`](../../docs/MVTEC_AD2.md). Banque sur train/good et limite conforme (α = 0,10) sur validation/good, tous deux en éclairage régulier ; test sur test_public. Rien n'a été réglé sur ces images.

| Catégorie | Banque | Calibration | Test | Construction des 3 banques |
|---|---|---|---|---|
| sheet_metal | 137 | 19 | 114 | 252,1 s |
| fruit_jelly | 263 | 37 | 80 | 869,4 s |

## Tous les éclairages modifiés réunis — limite d'origine

Intervalles bootstrap à 95 % ; Δ = différence appariée face à Vanilla (mêmes images).

| Méthode | Rappel | Fausses alertes (FPR) | F1 | ΔF1 vs Vanilla | ΔFPR vs Vanilla |
|---|---|---|---|---|---|
| Vanilla | 0,525 [0,442 ; 0,608] | 0,057 [0,000 ; 0,114] | 0,681 [0,605 ; 0,750] | – | – |
| B2-Instance Norm | 0,400 [0,308 ; 0,492] | 0,029 [0,000 ; 0,086] | 0,568 [0,471 ; 0,652] | −0,113 [−0,190 ; −0,039] | −0,029 [−0,114 ; +0,057] |
| B1 | 0,467 [0,383 ; 0,558] | 0,000 [0,000 ; 0,000] | 0,636 [0,554 ; 0,717] | −0,045 [−0,087 ; −0,005] | −0,057 [−0,114 ; +0,000] |

## Tous les éclairages modifiés réunis — B3, autres éclairages

Intervalles bootstrap à 95 % ; Δ = différence appariée face à Vanilla (mêmes images).

| Méthode | Rappel | Fausses alertes (FPR) | F1 | ΔF1 vs Vanilla | ΔFPR vs Vanilla |
|---|---|---|---|---|---|
| Vanilla | 0,608 [0,533 ; 0,683] | 0,057 [0,000 ; 0,143] | 0,749 [0,685 ; 0,806] | – | – |
| B2-Instance Norm | 0,483 [0,392 ; 0,575] | 0,057 [0,000 ; 0,143] | 0,644 [0,556 ; 0,723] | −0,104 [−0,189 ; −0,021] | +0,000 [−0,114 ; +0,114] |
| B1 | 0,575 [0,492 ; 0,650] | 0,086 [0,029 ; 0,171] | 0,719 [0,652 ; 0,780] | −0,030 [−0,066 ; +0,003] | +0,029 [+0,000 ; +0,086] |

## Par catégorie et par éclairage (limite d'origine)

| Catégorie | Éclairage | Méthode | AUROC | Rappel | FPR | F1 | Normales / défauts |
|---|---|---|---|---|---|---|---|
| fruit_jelly | regular | Vanilla | 0,920 | 0,600 | 0,000 | 0,750 | 5 / 15 |
| fruit_jelly | regular | B2-Instance Norm | 0,787 | 0,467 | 0,000 | 0,636 | 5 / 15 |
| fruit_jelly | regular | B1 | 0,880 | 0,467 | 0,000 | 0,636 | 5 / 15 |
| fruit_jelly | overexposed | Vanilla | 0,907 | 0,400 | 0,000 | 0,571 | 5 / 15 |
| fruit_jelly | overexposed | B2-Instance Norm | 0,787 | 0,467 | 0,200 | 0,609 | 5 / 15 |
| fruit_jelly | overexposed | B1 | 0,853 | 0,400 | 0,000 | 0,571 | 5 / 15 |
| fruit_jelly | shift_1 | Vanilla | 0,920 | 0,533 | 0,000 | 0,696 | 5 / 15 |
| fruit_jelly | shift_1 | B2-Instance Norm | 0,827 | 0,467 | 0,000 | 0,636 | 5 / 15 |
| fruit_jelly | shift_1 | B1 | 0,880 | 0,533 | 0,000 | 0,696 | 5 / 15 |
| fruit_jelly | underexposed | Vanilla | 0,933 | 0,600 | 0,000 | 0,750 | 5 / 15 |
| fruit_jelly | underexposed | B2-Instance Norm | 0,733 | 0,400 | 0,000 | 0,571 | 5 / 15 |
| fruit_jelly | underexposed | B1 | 0,880 | 0,400 | 0,000 | 0,571 | 5 / 15 |
| fruit_jelly | tous modifiés | Vanilla | 0,917 | 0,511 | 0,000 | 0,676 | 15 / 45 |
| fruit_jelly | tous modifiés | B2-Instance Norm | 0,793 | 0,444 | 0,067 | 0,606 | 15 / 45 |
| fruit_jelly | tous modifiés | B1 | 0,865 | 0,444 | 0,000 | 0,615 | 15 / 45 |
| sheet_metal | regular | Vanilla | 0,817 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | regular | B2-Instance Norm | 0,717 | 0,333 | 0,000 | 0,500 | 4 / 15 |
| sheet_metal | regular | B1 | 0,783 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | overexposed | Vanilla | 0,833 | 0,333 | 0,000 | 0,500 | 4 / 15 |
| sheet_metal | overexposed | B2-Instance Norm | 0,800 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | overexposed | B1 | 0,800 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | shift_1 | Vanilla | 0,917 | 0,667 | 0,000 | 0,800 | 4 / 15 |
| sheet_metal | shift_1 | B2-Instance Norm | 0,700 | 0,467 | 0,000 | 0,636 | 4 / 15 |
| sheet_metal | shift_1 | B1 | 0,867 | 0,600 | 0,000 | 0,750 | 4 / 15 |
| sheet_metal | shift_2 | Vanilla | 0,850 | 0,667 | 0,250 | 0,769 | 4 / 15 |
| sheet_metal | shift_2 | B2-Instance Norm | 0,767 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | shift_2 | B1 | 0,950 | 0,600 | 0,000 | 0,750 | 4 / 15 |
| sheet_metal | shift_3 | Vanilla | 0,850 | 0,733 | 0,250 | 0,815 | 4 / 15 |
| sheet_metal | shift_3 | B2-Instance Norm | 0,550 | 0,467 | 0,000 | 0,636 | 4 / 15 |
| sheet_metal | shift_3 | B1 | 0,850 | 0,667 | 0,000 | 0,800 | 4 / 15 |
| sheet_metal | underexposed | Vanilla | 0,767 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | underexposed | B2-Instance Norm | 0,650 | 0,400 | 0,000 | 0,571 | 4 / 15 |
| sheet_metal | underexposed | B1 | 0,700 | 0,267 | 0,000 | 0,421 | 4 / 15 |
| sheet_metal | tous modifiés | Vanilla | 0,771 | 0,533 | 0,100 | 0,684 | 20 / 75 |
| sheet_metal | tous modifiés | B2-Instance Norm | 0,704 | 0,373 | 0,000 | 0,544 | 20 / 75 |
| sheet_metal | tous modifiés | B1 | 0,772 | 0,480 | 0,000 | 0,649 | 20 / 75 |

## Localisation (AU-PRO, FPR pixel ≤ 0,3)

| Catégorie | Éclairage | Vanilla | B2-Instance Norm | B1 |
|---|---|---|---|---|
| sheet_metal | regular | 0,283 | 0,264 | 0,291 |
| sheet_metal | tous modifiés | 0,240 | 0,250 | 0,239 |
| fruit_jelly | regular | 0,644 | 0,627 | 0,632 |
| fruit_jelly | tous modifiés | 0,644 | 0,623 | 0,632 |

Peu d'images par éclairage (4 ou 5 pièces saines, 15 défauts) : les chiffres par éclairage sont indicatifs, seuls les totaux regroupés ont des intervalles. Les images AD 2 ne sont pas carrées : les ramener à 256 × 256 les déforme, pour toutes les méthodes de la même façon.
