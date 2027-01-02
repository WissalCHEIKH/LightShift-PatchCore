# Application LightShift-PatchCore (membre 3)

Une API FastAPI et une interface web « banc d'inspection » pour utiliser et démontrer PatchCore
sous changement d'éclairage. L'interface est servie par l'API elle-même : un seul programme à lancer.

```
Photo ──► /predict ──► modèle (démo ou PatchCore) ──► score + limite ──► Conforme / Défaut + zones en rouge
Pièces saines sous la nouvelle lumière ──► /calibrate ──► nouvelle limite (brique B3)
```

![Démo avec les vrais modèles : un écrou sain rejeté par le modèle d'origine sous lumière jaune, conforme avec B3 et LightShift](../docs/images/demo.gif)

| Défaut détecté | Fausse alerte due à une ombre (vis) | Après recalibration (B3) |
|---|---|---|
| ![Défaut détecté](../docs/images/01-defaut-detecte.jpg) | ![Fausse alerte](../docs/images/02-fausse-alerte-lumiere.jpg) | ![Après recalibration](../docs/images/03-apres-recalibration.jpg) |

| Les trois méthodes sur la même pièce | Dérive du score selon la lumière |
|---|---|
| ![Comparaison côte à côte](../docs/images/04-comparaison-cote-a-cote.jpg) | ![Vue de dérive](../docs/images/05-derive-des-scores.jpg) |

| Historique des inspections | Surveillance du service |
|---|---|
| ![Historique des inspections](../docs/images/06-historique.jpg) | ![Surveillance du service](../docs/images/07-surveillance.jpg) |

| Recalibration B3 (11 pièces saines) | Résultats de l'étude |
|---|---|
| ![Recalibration B3](../docs/images/03b-recalibration.jpg) | ![Résultats de l'étude](../docs/images/08-resultats-etude.jpg) |


*Captures prises avec les vrais modèles de l'étude (graine 42) sur de vraies photos du jeu de test MVTec AD, extraites de la
[vidéo de démonstration](../docs/video/LightShift-PatchCore-demo-vrais-modeles.mp4).*

## Lancer en local

**Avec les vrais modèles** (ce qui est montré dans les captures et la vidéo) : les artefacts du protocole dans
`results/protocol/artifacts/seed_42/` (un lien vers le dossier suffit) et le dossier MVTec AD.

```powershell
python -m pip install -r requirements-app.txt -r requirements-protocol.txt
$env:MODEL_BACKEND="protocol"
$env:MVTEC_ROOT="C:\chemin\vers\mvtec_anomaly_detection"
python -m uvicorn app.api.main:app --port 8005
```

L'indicateur en haut à droite affiche alors « Vrais modèles de l'étude ». Sans artefacts, l'application démarre quand même :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1          # Linux/Mac : source .venv/bin/activate
python -m pip install -r requirements-app.txt
python -m uvicorn app.api.main:app --reload
```

Ouvrir ensuite :
- **http://localhost:8000** : l'interface
- **http://localhost:8000/docs** : la documentation de l'API

## L'interface

L'interface est découpée en six onglets : **Inspection** (cabine, lumière de l'atelier, verdict, les trois méthodes côte à côte),
**Recalibration** (brique B3), **Dérive des scores**, **Historique**, **Surveillance** (état du modèle, compteurs, temps de réponse,
limites actives, mis à jour toutes les 5 secondes) et **Résultats de l'étude**.

**Vrais modèles automatiquement.** Par défaut (`MODEL_BACKEND=auto`), l'application charge les vrais modèles de l'étude dès que leurs
artefacts sont là (`results/protocol/artifacts/seed_42/*.pt`, ou le dossier indiqué par `PROTOCOL_DIR`) et que torch et timm sont
installés ; sinon elle passe en mode démonstration et l'indique en haut de la page. Pour les vraies photos, indiquer le dossier MVTec AD
avec `MVTEC_ROOT`.

| Zone | À quoi elle sert |
|---|---|
| Cabine | Déposer une photo, ou essayer une pièce saine ou abîmée générée. Le curseur « Zones suspectes » règle l'affichage du rouge |
| Lumière de l'atelier | 6 lumières (normale, plus sombre, contraste faible, gamma, jaune, ombre) × 3 intensités. Ce sont les mêmes transformations que celles du membre 1 |
| Étiquette de verdict | « Conforme » ou « Défaut détecté », avec une phrase simple, une jauge score/limite et un conseil quand la lumière trompe le modèle |
| Méthode | Modèle d'origine, B3 (même modèle, limite recalculée pour la lumière courante) ou LightShift (méthode retenue sur la validation) pour le verdict principal |
| Les trois méthodes sur la même pièce | **Comparaison côte à côte** : même photo, même lumière, PatchCore d'origine, B3 et LightShift. B3 isole l'effet du seuil, LightShift celui des caractéristiques |
| Comment le score dérive avec la lumière | **Vue de dérive** : pour chacune des 15 lumières, score ÷ limite de chaque méthode (échelle logarithmique, ligne d'alerte à ×1). Formes différentes par méthode (rond, carré, losange), survol pour les valeurs, tableau dans « Voir les valeurs » |
| Ce que montre l'étude | Rappel, fausses alertes (FPR), F1 et intervalles à 95 % du protocole commun, lus dans `/study`. Rien n'est affiché tant que les vraies expériences n'ont pas tourné |
| Recalibrer | Brique B3 : nouvelle limite calculée à partir de pièces saines sous la lumière choisie |
| Pièces inspectées | **Historique** gardé par l'API (`app_state/history.csv`) : pour chaque pièce, le verdict des trois méthodes, la limite utilisée et d'où elle vient (limite d'origine, B3 pour cette lumière, ou recalibration avec son heure). Sur les pièces d'exemple, dont la vérité est connue, il compte les fausses alertes et les défauts manqués de chaque méthode. Export CSV et remise à zéro |

## Les trois modes (`MODEL_BACKEND`)

| Mode | Quand l'utiliser | Méthodes |
|---|---|---|
| `mock` (défaut) | Démo sans GPU ni dataset | `baseline`, `b3`, `lightshift` (illustratif) |
| `patchcore` | Checkpoints anomalib de la baseline + photos MVTec | `baseline`, `b3` |
| `protocol` | Après le notebook `notebooks/protocole_kaggle.ipynb` : mêmes modèles, mêmes limites que l'étude | `baseline`, `b3`, `lightshift` |

```bash
# mode protocol : décompresser resultats.zip à la racine du dépôt, puis artefacts_seed42.zip dans results/protocol
#   (tar -xf artefacts_seed42.zip -C results/protocol  →  results/protocol/artifacts/seed_42/*.pt)
pip install -r requirements-app.txt -r requirements-protocol.txt
MODEL_BACKEND=protocol MVTEC_ROOT=data/raw/mvtec_anomaly_detection python -m uvicorn app.api.main:app
```

En mode `protocol`, l'API reconstruit les modèles de la graine 42 depuis `results/protocol/artifacts/`,
vérifie que les poids du backbone sont les mêmes que pendant l'expérience et applique la lumière
après le redimensionnement, comme l'expérience. Un test vérifie que l'API renvoie exactement le
score enregistré par l'expérience pour la même image et la même lumière.

Ce test tourne sur des artefacts construits en CI (faux MVTec). Pour le refaire **avec les vrais
modèles** (une fois les artefacts et MVTec AD en place) : des photos du test passent par
`POST /predict` et leurs scores sont comparés à `results/protocol/scores.csv.gz` (calculés sur Kaggle).

```bash
python -m src.protocol.verify_app --data-root data/raw/mvtec_anomaly_detection
# → results/protocol/verification_app/VERIFICATION_APP.md (144 analyses : 3 catégories × 6 photos × 4 lumières × 2 méthodes)
python -m src.protocol.latency_cpu --data-root data/raw/mvtec_anomaly_detection   # latence sur processeur (QR5)
```

## Le modèle de démonstration (`MODEL_BACKEND=mock`, quand les vrais modèles ne sont pas là)

C'est un **mini-PatchCore sans réseau de neurones** (`app/models/mock.py`). Il garde en mémoire des
patchs de pièces d'exemple saines et compare chaque patch au plus proche voisin. Il reproduit donc
le comportement du vrai modèle :

- une pièce abîmée est détectée ;
- un changement de lumière provoque de **fausses alertes** sur les pièces saines ;
- la **recalibration** (B3) supprime ces fausses alertes ;
- la méthode « LightShift » (normalisation par canal, idée de B2) résiste à la plupart des lumières,
  **sauf à l'ombre**, qui est un gradient spatial. C'est la même limite que dans les résultats du membre 1.

⚠️ Ses scores n'ont aucune valeur scientifique. Il est pensé pour les pièces d'exemple : une vraie
photo MVTec sera jugée « inconnue ». Pour MVTec, il faut le vrai modèle.

## Passer au vrai PatchCore avec les photos MVTec AD

1. **Dataset** : télécharger MVTec AD sur le site officiel (licence CC BY-NC-SA 4.0) et placer
   `metal_nut`, `screw` et `transistor` dans `data/raw/mvtec_anomaly_detection/`.
2. **Checkpoints** : demander les 3 `model.ckpt` au membre 1 et les placer dans
   `results/Patchcore/MVTecAD/<category>/latest/weights/lightning/model.ckpt`.
   Sinon, les recréer avec `python src/models/train_patchcore.py --category <category>`.
3. **Dépendances lourdes** : `python -m pip install -r requirements.txt` (torch CPU + anomalib 2.7.1).
4. **Vérifier le branchement** :
   ```powershell
   python scripts/check_patchcore.py
   ```
   Le script analyse des photos saines et défectueuses de chaque catégorie, compare les scores et
   mesure la latence. Il termine par « ✓ branchement OK » ou indique ce qui manque.
5. **Lancer l'application** :
   ```powershell
   $env:MODEL_BACKEND="patchcore"; python -m uvicorn app.api.main:app --reload
   ```
   L'en-tête indique « PatchCore connecté ». Les boutons « Essayer » proposent alors de **vraies
   photos MVTec**, avec leur nom de fichier et le type de défaut affichés sous la cabine.

### Quelles photos MVTec sont utilisées ?

| Usage | Photos | Pourquoi |
|---|---|---|
| « Essayer une pièce saine » | `test/good`, une photo sur deux (indices impairs) | Photos jamais vues par le modèle |
| « Essayer une pièce abîmée » | `test/<type_de_défaut>/` | Vrais défauts annotés par MVTec |
| Recalibration (« Pièces saines d'exemple ») | `test/good`, l'autre moitié (indices pairs) | Jamais proposée à l'essai : pas de fuite entre calibration et verdict |
| — | `train/good` | **Jamais utilisé** : ces photos ont construit la mémoire de PatchCore |

Vous pouvez aussi déposer n'importe quelle photo dans la cabine. Prenez les photos **d'origine** :
c'est la console de l'atelier qui applique les changements de lumière.

### Scores bruts

L'application utilise les scores **bruts** de PatchCore et la limite apprise par anomalib (voir
`docs/API_CONTRACT.md`). Les scores normalisés d'anomalib sont coupés à 1, ce qui empêcherait la
recalibration sous un fort changement de lumière.

### Ce qui a été vérifié

Le branchement a été testé avec anomalib 2.7.1 et torch 2.15 (les versions du membre 1). Pour ce
test, un checkpoint a été entraîné avec `src/models/train_patchcore.py`, sur une fausse arborescence
MVTec et avec `pre_trained=False`, faute d'accès aux poids ImageNet : chargement, scores, carte des
défauts, recalibration, dérive, catégorie sans checkpoint (503), LightShift pas encore livré (501).
**À refaire avec les vrais checkpoints** grâce à `scripts/check_patchcore.py`.

## Tester sans rien installer : GitHub Codespaces

1. Sur la page GitHub du dépôt, choisir la branche `feature/app-api`.
2. **Code → Codespaces → Create codespace on feature/app-api** (l'installation prend 2 à 3 minutes).
3. Dans le terminal du Codespace : `python -m uvicorn app.api.main:app --host 0.0.0.0`
4. L'interface s'ouvre dans un nouvel onglet (port 8000, « Interface LightShift »).

Penser à arrêter le Codespace après le test (**Codespaces → Stop**), pour ne pas consommer le quota gratuit.

## Intégration continue

`.github/workflows/tests.yml` lance à chaque push :
1. les tests sur Python 3.11 et 3.12 ;
2. la construction de l'image Docker, puis un appel à `/health` pour vérifier qu'elle démarre.

Le résultat apparaît dans l'onglet **Actions** du dépôt GitHub.

## Docker

```bash
docker compose up --build                                        # mode démo
INSTALL_PATCHCORE=true MODEL_BACKEND=patchcore docker compose up --build   # vrai modèle
```

## Tests

```bash
python -m pytest -q
```

Sans torch, les tests du protocole (`tests/protocol/`) sont ignorés : c'est le cas de la CI
légère. Avec `pip install -r requirements-protocol.txt`, ils tournent aussi (job CI « protocole »).

Les tests de l'application couvrent : le contrat de sortie, les images invalides, vides ou manquantes, les
paramètres invalides, le déterminisme, la calibration (mise à jour, minimum d'images, par
catégorie, remise à zéro, persistance), la baisse des fausses alertes après recalibration, la
robustesse de LightShift, la garantie FPR ≤ α sur données simulées, le modèle absent (503), les
pièces d'exemple, l'interface servie, la vue de dérive et les percentiles de latence.

## Scénario de démo pour le jury (≈ 2 minutes)

1. **Pièce saine, lumière normale** → Conforme.
2. **Pièce abîmée** → Défaut détecté, avec la rayure en rouge.
3. **Pièce saine + lumière jaune** → fausse alerte. Le conseil explique que c'est la lumière qui trompe le modèle.
4. **Recalibrer pour cette lumière** → la limite monte et la pièce saine redevient conforme.
5. **Pièce abîmée sous la même lumière** → toujours détectée.
6. **Les trois méthodes sur la même pièce** → sous lumière jaune, le modèle d'origine se trompe ; B3 corrige avec le même score mais une limite adaptée ; LightShift corrige en stabilisant le score.
7. **Vue de dérive** → d'un coup d'œil, le modèle d'origine passe au-dessus de sa limite à chaque lumière, B3 et LightShift restent autour de ×1.
8. **Pièces inspectées** → le tableau d'erreurs : après quelques pièces saines sous lumière jaune, le modèle d'origine accumule les fausses alertes, LightShift non ; chaque ligne dit quelle limite a servi (et l'heure de la recalibration).
9. **Ce que montre l'étude** → les vrais chiffres du protocole commun (rappel et fausses alertes ensemble, avec intervalles).

## Structure

```
app/
├── api/main.py            # endpoints + sert l'interface
├── api/schemas.py         # format des réponses (contrat D11)
├── core/conformal.py      # seuil conforme (B3)
├── core/imaging.py        # lecture d'image, zones rouges, base64
├── core/lighting.py       # réutilise apply_shift() du membre 1
├── core/thresholds.py     # sauvegarde des limites recalibrées
├── models/examples.py     # pièces d'exemple (écrou, vis, transistor)
├── models/mock.py         # mini-PatchCore de démonstration
├── models/patchcore_backend.py  # checkpoints anomalib de la baseline (baseline, b3)
├── models/protocol_backend.py   # modèles du protocole commun (baseline, b3, lightshift)
├── models/registry.py     # choix du modèle (MODEL_BACKEND)
└── web/index.html         # interface (HTML/CSS/JS, aucune dépendance)
```
