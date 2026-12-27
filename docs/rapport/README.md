# Rapport du projet

- `rapport_projet_LightShift_PatchCore.pdf` : rapport final (54 pages).
- `sources/` : sources LaTeX. Les tableaux et les chiffres sont générés depuis les fichiers de `results/` :

```bash
cd docs/rapport/sources
python generer_rapport.py --repo ../../..
python generer_complements.py --repo ../../..
latexmk -xelatex rapport.tex
```
