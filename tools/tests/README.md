# Tests Playwright

```bash
pip install playwright pillow && playwright install chromium
python3 tools/tests/smoke.py      # bureau / portrait / paysage + Showtime, 0 erreur
python3 tools/tests/angles.py     # 4 angles de caméra en montage et en show
python3 tools/tests/presets.py    # scènes prêtes : 0 pièce refusée, 0 alerte, budget > 0, kW ≤ 70 %
python3 tools/tests/fluidite.py   # images/s en montage et en show sur ordinateur (--compare ancien.html)
python3 tools/tests/shot.py --help
```
Variables optionnelles : `CHROME=/chemin/vers/chrome` (utiliser Chrome au lieu du Chromium de Playwright), `STAGECRAFT_URL=http://localhost:8000/` (tester une version servie).
Les erreurs de chargement des polices Google sont filtrées (normales hors ligne).
