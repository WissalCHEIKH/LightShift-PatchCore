# Rapport du projet

- `article_LightShift_PatchCore.pdf` : **article demandé par le sujet** (format article de recherche en deux colonnes, 7 pages). Sources : `article_sources/`.

- `rapport_projet_LightShift_PatchCore.pdf` : rapport final (57 pages).
- `sources/` : sources LaTeX. Les tableaux et les chiffres sont générés depuis les fichiers de `results/` :

```bash
cd docs/rapport/sources
python generer_rapport.py --repo ../../..
python generer_complements.py --repo ../../..
latexmk -xelatex rapport.tex
```
