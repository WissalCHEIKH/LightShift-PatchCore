# Comparaisons demandées par le sujet (§4.3) : DUA et STFPM (généré automatiquement)

Graine 42, 4 catégorie(s), test sous éclairage modifié ; mêmes images, mêmes partitions et même analyse que l'étude. Intervalles bootstrap appariés à 95 %.

- **DUA** (Mirza et al., *CVPR 2022*) : méthode d'adaptation récente de la littérature ; les statistiques BatchNorm sont mises à jour image par image sur les images d'adaptation, avec un momentum qui décroît.
- **STFPM** (Wang et al., *BMVC 2021*) : modèle de nature différente (élève-professeur, ResNet-18), appris sur la banque.

| Méthode | Rappel | Fausses alertes (FPR) | F1 | ΔF1 vs Vanilla | ΔF1 vs méthode retenue | AUROC | AUROC sous l'éclairage d'origine |
|---|---|---|---|---|---|---|---|
| Vanilla | 0,989 [0,986 ; 0,992] | 0,541 [0,523 ; 0,560] | 0,891 [0,888 ; 0,896] | – | −0,047 [−0,053 ; −0,039] | 0,967 | 0,989 |
| B3 | 0,916 [0,908 ; 0,923] | 0,184 [0,166 ; 0,205] | 0,915 [0,909 ; 0,921] | +0,024 [+0,017 ; +0,029] | −0,023 [−0,030 ; −0,016] | 0,967 | 0,989 |
| **B2-Instance Norm+B3** (méthode retenue) | 0,912 [0,903 ; 0,921] | 0,064 [0,051 ; 0,078] | 0,938 [0,932 ; 0,944] | +0,047 [+0,039 ; +0,053] | – | 0,978 | 0,988 |
| B2-AdaBN | 0,901 [0,890 ; 0,912] | 0,337 [0,322 ; 0,352] | 0,890 [0,882 ; 0,896] | −0,002 [−0,011 ; +0,005] | −0,049 [−0,057 ; −0,041] | 0,951 | 0,975 |
| B2-AdaBN+B3 | 0,824 [0,812 ; 0,835] | 0,211 [0,196 ; 0,225] | 0,857 [0,847 ; 0,865] | −0,034 [−0,045 ; −0,025] | −0,081 [−0,091 ; −0,072] | 0,951 | 0,975 |
| B2-DUA (adaptation récente, CVPR 2022) | 0,961 [0,953 ; 0,969] | 0,551 [0,538 ; 0,565] | 0,885 [0,879 ; 0,889] | −0,007 [−0,013 ; −0,001] | −0,054 [−0,061 ; −0,046] | 0,911 | 0,961 |
| B2-DUA+B3 (adaptation récente, CVPR 2022) | 0,773 [0,762 ; 0,784] | 0,162 [0,149 ; 0,175] | 0,820 [0,810 ; 0,829] | −0,072 [−0,082 ; −0,062] | −0,118 [−0,129 ; −0,108] | 0,911 | 0,961 |
| STFPM (modèle de nature différente) | 0,808 [0,796 ; 0,820] | 0,501 [0,484 ; 0,518] | 0,785 [0,771 ; 0,796] | −0,107 [−0,121 ; −0,095] | −0,153 [−0,168 ; −0,141] | 0,794 | 0,896 |
| STFPM+B3 (modèle de nature différente) | 0,580 [0,566 ; 0,594] | 0,156 [0,141 ; 0,173] | 0,655 [0,639 ; 0,667] | −0,236 [−0,254 ; −0,223] | −0,283 [−0,300 ; −0,270] | 0,794 | 0,896 |

## Par catégorie (F1 / fausses alertes, test sous éclairage modifié)

| Méthode | carpet | metal_nut | screw | transistor |
|---|---|---|---|---|
| Vanilla | 0,892 / 0,750 | 0,952 / 0,449 | 0,880 / 0,651 | 0,842 / 0,316 |
| B3 | 0,928 / 0,453 | 0,974 / 0,107 | 0,819 / 0,113 | 0,939 / 0,063 |
| B2-Instance Norm+B3 | 0,982 / 0,107 | 0,988 / 0,062 | 0,858 / 0,074 | 0,925 / 0,014 |
| B2-AdaBN | 0,882 / 0,827 | 0,973 / 0,053 | 0,845 / 0,398 | 0,858 / 0,070 |
| B2-AdaBN+B3 | 0,894 / 0,700 | 0,947 / 0,036 | 0,770 / 0,097 | 0,817 / 0,011 |
| B2-DUA | 0,861 / 1,000 | 0,960 / 0,142 | 0,861 / 0,880 | 0,856 / 0,183 |
| B2-DUA+B3 | 0,871 / 0,480 | 0,907 / 0,027 | 0,665 / 0,120 | 0,837 / 0,022 |
| STFPM | 0,906 / 0,577 | 0,935 / 0,538 | 0,814 / 0,811 | 0,485 / 0,076 |
| STFPM+B3 | 0,937 / 0,217 | 0,823 / 0,084 | 0,317 / 0,290 | 0,545 / 0,035 |

## Coûts

- STFPM : cuda Tesla T4, 12.0 min, 100 époques
- DUA : cuda Tesla T4, 33.9 min

Une graine seulement (les autres méthodes de l'étude en ont trois) : ces écarts sont indicatifs pour la variabilité entre graines ; les intervalles ne couvrent que le rééchantillonnage des images.
