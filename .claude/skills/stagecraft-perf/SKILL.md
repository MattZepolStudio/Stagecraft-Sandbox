---
name: stagecraft-perf
description: Mesurer et améliorer la fluidité de Stagecraft Sandbox (images par seconde, téléphone lent, show saccadé, netteté automatique, coût d'un nouvel objet ou effet). À utiliser quand le jeu rame, avant de publier un objet ou un effet lourd, ou pour comparer deux versions.
---

# Fluidité

## Mesurer (toujours avant / après, sur la même machine)
```bash
python3 tools/tests/fluidite.py                         # rock + electro, ordinateur et téléphone simulé
python3 tools/tests/fluidite.py --compare ancien.html   # ancienne version (git show HEAD~1:index.html > ancien.html)
python3 tools/tests/fluidite.py --dpr 1.6               # téléphone à netteté fixe
```
- Le téléphone simulé (412×860, échelle 2,6, tactile) tourne sur le processeur de l'ordinateur : ses chiffres servent à **comparer**, pas à prédire le Pixel.
- Mesure le **show** (c'est lui qui rame), après 3 à 6 s : le public, la fumée et la netteté automatique se mettent en place.
- Écart de moins de 5 % : du bruit. Refais la mesure avant de conclure.

## Trouver ce qui coûte
- **Profil CPU global** (Chrome DevTools Protocol, `Profiler.start`, intervalle de 200 µs) et regarder le temps **propre** : `fill`, `stroke`, `drawImage` = peinture des pixels ; `(program)` = navigateur.
- **Piège** : chronométrer une fonction (`performance.now()` autour) trompe. Le canevas peint en différé, donc le temps de peinture tombe au hasard dans la fonction qui le déclenche : la même fonction a mesuré 10 ms puis 42 ms par image. Pour isoler un coût, **retire la pièce** dans une copie et mesure l'image entière.
- Un objet `LIVE` (liste `LIVE`) est redessiné une fois de plus par calque de lumière qui passe devant lui (`lightFlush`) : n'ajoute à `LIVE` que ce qui bouge pendant le show.

## Leviers, du plus rentable au moins rentable
1. **Pixels** : `DPR` (netteté) vient de `qCap()`. En Auto sur écran tactile, `qTune` (appelé par `frame`) baisse d'un cran dans `QSTEP` sous 24 i/s et remonte au-dessus de 48 i/s, avec une pause pour ne pas osciller. Menu ☰ « Qualité » : `qMode` (`auto`, `high`, `eco`), mémorisé dans `stagecraft-q`. Sur ordinateur, Auto ne change rien.
2. **Couche de lumière** : `lightQ` (`tuneLight`) réduit sa résolution et retire le découpage du public quand le show rame.
3. **Caches** : dessiner une fois, poser une image (`maskOf`, `dotSprite`, `puffSprite`, `renderFeeds`). La clé d'un cache dessiné à l'écran doit contenir `DPR` ou `cam.z*DPR`, sinon l'image devient floue ou fausse après un changement de netteté.
4. **Pas de dégradé créé à chaque image et pour chaque particule** (`createRadialGradient`) : prends un sprite en mémoire.
5. **Détail selon le zoom** : `fin=THUMB||cam.z*DPR>…` (voir `solidTurn`, `barMesh`) : pas de liseré ni de petits détails quand ils font moins d'un pixel.

## Avant de publier un objet ou un effet lourd
`fluidite.py --compare` avec la version précédente : le show du téléphone simulé ne doit pas perdre plus de 10 %.
