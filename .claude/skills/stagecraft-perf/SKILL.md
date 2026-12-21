---
name: stagecraft-perf
description: Mesurer et améliorer la fluidité de Stagecraft Sandbox sur ordinateur (images par seconde, show saccadé, coût d'un nouvel objet ou effet). À utiliser quand le jeu rame, avant de publier un objet ou un effet lourd, ou pour comparer deux versions.
---

# Fluidité

## Mesurer (toujours avant / après, sur la même machine)
```bash
python3 tools/tests/fluidite.py                         # rock + electro, 1280×800 et 1920×1080
python3 tools/tests/fluidite.py --compare ancien.html   # ancienne version (git show HEAD~1:index.html > ancien.html)
python3 tools/tests/fluidite.py --gros [--compare ancien.html]   # grosse scène : électro, public triplé, vrai Chrome, après 12 s
```
- **Vrais FPS** (à donner au propriétaire) : `python tools/tests/fps.py 2 rock,fest ancien.html index.html`, vrai Chrome avec carte graphique, seul sur la machine. `fluidite.py` sans `--gros` ne sert qu'à comparer.
- Le jeu ne vise que l'ordinateur (le téléphone a été abandonné). Le navigateur de test n'a pas de carte graphique : ses chiffres servent à **comparer**, pas à prédire la vraie machine.
- Mesure le **show** (c'est lui qui rame), après 3 à 6 s : le public et la fumée se mettent en place.
- Écart de moins de 5 % : du bruit. Refais la mesure avant de conclure.

## Dans le jeu
Menu ☰ « Images/s » : compteur en haut à droite (`fpsTick`, `#fpsBox`, mémorisé dans `stagecraft-fps`). Il donne les images/s sur une demi-seconde, le temps de calcul moyen d'une image (JS seul, sans la peinture du navigateur) et la pire image de la période (saccades). C'est la mesure qui compte sur la vraie machine du propriétaire.

## Ce qui est déjà en cache (v3.34.0)
- Objets fixes : une petite image chacun (`icDraw`), refaite seulement si la vue ou la scène change.
- Lyres et caméras (`LIVE`) : dessinées une fois par image, l'image sert aussi de masque de lumière (`lvDraw`/`lvMask`).
- Public : quelques poses par spectateur (`crowdDraw`), le saut n'est qu'un décalage.
- Lyres petites à l'écran : 8 facettes au lieu de 16 (`solidTurn`).
Avant : scène électro en show 18 images/s (49 ms de calcul) ; après : environ 30 (29 ms). v3.33.0 : lyres gardées en image à des angles arrondis (`fxDraw`, environ 85 % des lyres recopiées) et lueurs triées par zones (`ordNear`) : électro 1920×1080 de 28 à 32 images/s. v3.34.0 : salle en image (`venueDraw`), ponts estompés et PAR en cache, mur LED en une image (`ledImg`).
v3.35.1 : régies et pendrillons en image refaite 12 fois par seconde (`ICSLOW`, instants décalés par `it.id`), caméras et girafe 20 fois par seconde (`LVSLOW`, `JIBHZ`, dans `lvDraw` ; la girafe faisait un tiers des dessins de la scène TV), premier rang du public en cache (genoux en 5 crans). Un objet animé dont le mouvement supporte 12 images/s peut y aller ; ce qui suit le rythme de près (`beat.kick`) reste dans `ICANIM`.
Il reste surtout les faisceaux et lueurs (`drawBeams`, `lightFlush`) et les régies animées (`drawParts`).

## Piège : beaucoup d'images séparées
Chaque `drawImage` d'une image différente empêche la carte graphique de regrouper ses dessins. 750 spectateurs, chacun dans sa propre petite toile, coûtaient 16 ms par image côté carte graphique (v3.35.0 : planches partagées `crAtlas`, de 21 à 29 images/s). Pour beaucoup de petites images qui s'affichent ensemble, utilise une planche commune, remplie entre deux images.

## Essai WebGL (v3.35.0, abandonné)
Les faisceaux et les pastilles de lumière ont été dessinés en WebGL (silhouettes par tampon de profondeur, image identique). Gain : 2 %, dans le bruit, car le goulot était ailleurs (le public). Ne pas recommencer sans avoir d'abord mesuré, en retirant les pièces une à une, que la lumière est bien le goulot. PixiJS (réécriture complète) a été écarté pour la même raison.

## Piège : la carte graphique
Le temps de calcul (`render()` mesuré seul) peut être bien plus court que l'image entière : le reste est le travail de la carte graphique, qui croît avec le **nombre** de dessins (formes, dégradés, changements de mode), pas avec le nombre de pixels (baisser `lightQ` n'a rien changé). Pour trouver les gros postes : compter les appels `fill`/`stroke`/`drawImage` d'une image par appelant (remplacer les méthodes de `CanvasRenderingContext2D.prototype` le temps d'un `render()`). Mesurer les images/s sans profileur, 8 s, vrai Chrome, plusieurs fois.
Mesurer avec le vrai navigateur (`headless=False`) : le navigateur de test sans carte graphique exagère le coût du public et sous-estime celui des lyres.

## Depuis la v3.59.0
Objets fixes fondus en lots, public par `crowdQuick`, états en image (`anDraw`) : voir la leçon 37 de CLAUDE.md. Vrai Chrome, 1920×1080, en show : rock 89, électro 82, festival 54, TV et club 120 (limite de l'écran). Reste au festival : la pose des 800 spectateurs. Saccade unique d'environ 200 ms au premier drop dans un navigateur neuf : compilation d'un effet par la carte graphique, gardée ensuite par Chrome.

## Trouver ce qui coûte
- **Profil CPU global** (Chrome DevTools Protocol, `Profiler.start`, intervalle de 200 µs) et regarder le temps **propre** : `fill`, `stroke`, `drawImage` = peinture des pixels ; `(program)` = navigateur.
- **Piège** : chronométrer une fonction (`performance.now()` autour) trompe. Le canevas peint en différé, donc le temps de peinture tombe au hasard dans la fonction qui le déclenche : la même fonction a mesuré 10 ms puis 42 ms par image. Pour isoler un coût, **retire la pièce** dans une copie et mesure l'image entière.
- Un objet `LIVE` (liste `LIVE`) est redessiné une fois de plus par calque de lumière qui passe devant lui (`lightFlush`) : n'ajoute à `LIVE` que ce qui bouge pendant le show.

## Leviers, du plus rentable au moins rentable
1. **Pixels** : `DPR` reste à la pleine netteté (`min(2,5, devicePixelRatio)`). Ne pas la baisser : une netteté réduite automatique a été essayée (v3.29.0) et refusée par le propriétaire pour la qualité du rendu. Gagne plutôt du temps sur ce qui est dessiné.
2. **Couche de lumière** : `lightQ` (`tuneLight`) réduit sa résolution et retire le découpage du public quand le show rame.
3. **Caches** : dessiner une fois, poser une image (`maskOf`, `dotSprite`, `puffSprite`, `renderFeeds`). La clé d'un cache dessiné à l'écran doit contenir `DPR` ou `cam.z*DPR`, sinon l'image devient floue ou fausse après un changement de netteté.
4. **Pas de dégradé créé à chaque image et pour chaque particule** (`createRadialGradient`) : prends un sprite en mémoire.
5. **Détail selon le zoom** : `fin=THUMB||cam.z*DPR>…` (voir `solidTurn`, `barMesh`) : pas de liseré ni de petits détails quand ils font moins d'un pixel.

## Avant de publier un objet ou un effet lourd
`fluidite.py --compare` avec la version précédente : le show ne doit pas perdre plus de 10 %.

Où ranger un nouvel objet ou projecteur (quel cache) : tableau de la section 8 du skill `stagecraft-iso-art`.
