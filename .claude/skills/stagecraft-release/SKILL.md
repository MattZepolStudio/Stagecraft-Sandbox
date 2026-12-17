---
name: stagecraft-release
description: Publier une modification de Stagecraft Sandbox (version, cache PWA, tests Playwright, vérification visuelle, commit et push GitHub Pages). À utiliser à la fin de chaque changement du jeu.
---

# Publier une version de Stagecraft Sandbox

Le jeu est servi par GitHub Pages (branche `main`) et installé en PWA sur le téléphone du propriétaire. Sans changement de cache, il continue de voir l'ancienne version.

## Checklist (dans l'ordre)

1. **Numéro de version** (les deux, toujours identiques) :
   - `index.html` : `const VERSION='x.y.z';`
   - `sw.js` : `const CACHE='stagecraft-vx.y.z';`
   - x.y.0 = nouvelle fonctionnalité · x.y.z = correctif.
2. **Tests automatiques** (0 erreur de page attendue ; les erreurs Google Fonts hors ligne sont normales) :
   ```bash
   python3 tools/tests/smoke.py
   python3 tools/tests/angles.py
   python3 tools/tests/presets.py
   ```
3. **Vérification visuelle** de la zone modifiée avec `tools/tests/shot.py` :
   - en Montage **et** en Showtime ;
   - sous **les 4 angles** de caméra (`--angle 0..3`) ;
   - en gros plan (zoom 6 à 12) si c'est un détail de dessin, et en vue large ;
   - captures sur ordinateur (1280×800 et 1920×1080) ; si l'UI change, vérifier aussi que le téléphone (412×860 et 915×412) reste utilisable (`smoke.py`), sans planche de captures.
   Regarde vraiment les images avant de dire « corrigé ».
4. **Commit** (identité du dépôt) :
   ```bash
   git add -A
   git -c user.name="MattZepolStudio" -c user.email="MattZepolStudio@users.noreply.github.com" \
       commit -m "vX.Y.Z : résumé en français de ce qui change"
   git push
   ```
5. **Mettre à jour `CHANGELOG.md`** (une ligne par version) et, si une erreur nouvelle a été corrigée, ajouter la leçon dans `CLAUDE.md` § 6.
6. **Réponse à l'utilisateur** en français, courte : ce qui a changé (côté joueur), la cause si c'était un bug, la version en ligne. Pas de jargon de code.

## Pièges connus

- Oublier `sw.js` → l'utilisateur dit « rien n'a changé ».
- `page.evaluate` ne voit pas les `let` (`showing`, `envId`…) → passer par `window.__sc`.
- `#wEx` ouvre la galerie de presets : dans les tests, appeler `loadPreset('rock',false)`.
