# CLAUDE.md — Stagecraft Sandbox

Guide de travail pour Claude (Claude Code / VS Code). **À lire avant toute modification.**
Les skills détaillés sont dans `.claude/skills/` : `stagecraft-release`, `stagecraft-iso-art`, `stagecraft-characters`, `stagecraft-presets`, `stagecraft-perf` (fluidité), `stagecraft-tests` (quels tests lancer : seulement ceux liés au changement, plus `smoke.py`).

## 1. Le projet en bref

- Jeu bac à sable **isométrique 2.5D** : on monte une scène de concert (praticables, ponts alu, son, lumière, vidéo, backline…), puis on lance le **SHOWTIME** (lumières animées, public, musiciens, audio synthétisé).
- **Un seul fichier de jeu : `index.html`** (≈ 2 400 lignes : HTML + CSS + JS, Canvas 2D). Aucune dépendance, aucun build. Polices Google (Pixelify Sans, Inter) chargées en ligne.
- PWA : `manifest.webmanifest`, `sw.js` (cache versionné, réseau d'abord), icônes `icon-*.png`.
- En ligne : https://mattzepolstudio.github.io/Stagecraft-Sandbox/ (GitHub Pages, branche `main`).
- **Ordinateur seulement** (décision du propriétaire, v3.29.2) : le jeu se développe et se vérifie sur navigateur d'ordinateur (1280×800 et 1920×1080), en pleine netteté. Le téléphone est abandonné : le rendu allégé ne lui plaisait pas. On ne supprime pas le code tactile existant, mais on ne le teste plus et on ne l'améliore plus. Le propriétaire envoie des captures d'écran. Il ne code pas lui-même : **réponses en français**, claires et concises.

## 2. Lancer et tester

```bash
python3 -m http.server 8000        # puis http://localhost:8000
pip install playwright && playwright install chromium
python3 tools/tests/smoke.py       # 0 erreur attendue (bureau / portrait / paysage + show)
python3 tools/tests/angles.py      # 4 angles de caméra + show, 0 erreur
python3 tools/tests/presets.py     # 5 presets : aucune pièce refusée, aucune alerte, budget > 0
python3 tools/tests/deplacer.py    # sélection + déplacement : souris, doigt, 4 angles, toutes les scènes
python3 tools/tests/familles.py    # sous-menus des familles : bureau, portrait, paysage
python3 tools/tests/sons.py        # volume des effets sous la musique + boutons de déclenchement
python3 tools/tests/musique.py     # « Ma musique » : tempo, premier temps, moments forts sur 13 morceaux synthétisés
python3 tools/tests/youtube.py     # lien YouTube avec un lecteur simulé (--reel : vrai lecteur, Internet requis)
python3 tools/tests/live.py        # synchro live : tempo entendu, salves, applaudissements, voix/guitare, solo, micro simulé, bouton d’onglet PC/téléphone
python3 tools/tests/ambilight.py   # vidéo WebM fabriquée dans la page : couleurs gauche/centre/droite, gris, noir, coupes
python3 tools/tests/cache.py       # cache de dessin : même image avec et sans cache, aucun objet animé figé (4 presets, montage et show)
python3 tools/tests/pupitre.py     # pupitre au clavier (touches dans l'ordre de l'écran, AZERTY, flash, effets, vitesse) et conduite (enregistrer, rejouer, reprendre au milieu)
python3 tools/tests/shot.py --preset club --show --at 10,9,1.5 --zoom 4 --out club.png
```
Les erreurs « fonts.googleapis.com » sont normales hors ligne.

API de debug dans la page : `window.__sc = {buildExample, cam, P, put(t,x,y,r), items, stats, env, presets, showing, setT}`.
⚠️ Les variables `let` du script (`showing`, `envId`…) **ne sont pas visibles** depuis `page.evaluate` : passe par `__sc` (ajoute un getter si besoin). Les `function` globales (`loadPreset`, `presetEstimate`, `openPresets`) le sont.
⚠️ Le bouton d'accueil `#wEx` ouvre la **galerie de presets** : dans un test, enchaîne `click('#wEx')` puis `evaluate("loadPreset('rock',false)")`.

## 3. Carte de `index.html` (chercher les titres `// =====`)

| Section | Contenu clé |
|---|---|
| VERSION / CONSTANTES | `VERSION`, `TW=64,TH=32,ZH=30` (px), `TZ=6` (hauteur des ponts, m), `GW,GH` (taille du terrain, **variable** : 20×24, ou `gw`/`gh` de la salle, posée par `gridSet()` dans `setEnv`), `AUD_Y=12` (début public), `BACK_Y=3`, `START`, `BASE_KW`, **`ENVS` + `setEnv()`** (environnement de salle) |
| CATALOGUE | `CATS` (catégories), `D` (≈ 55 objets : `n,c,w,d,h,cost,kw,kg,cap,sup,m,rot,paint,light,la,desc`) |
| OUTILS MATH / DESSIN | caméra 4 angles (`camA`, `rotW`, `setView` → `SX,SY`), `P(x,y,z)`, `poly`, `line`, `sh`, `rgba`, `box`, `FP`/`fquad`/`fcirc` (faces `L R N W T`) |
| OCCUPATION & RÈGLES | `layerOf`, `rebuild`, **`canPlace`** (modes de pose), `addItem`, `recomputeZ` |
| SÉLECTION | `computeGhost`, `startMove`/`fitMove`/`commitMove` (déplacement), `pickItem`/`hitDist`, `outline` (contour), `updSelBar`, `ext` (AABB monde), `sbb`, **`computeOrder`** (tri topologique), `sortKey` |
| STATS | `laLevel`/`soundAt` (couverture), **`computeStats`** (kW, kg, alertes, sécurité, score) |
| SAUVEGARDE | `snap` (items, câbles, env), `restore`, `changed`, `undo` |
| PRESETS | `presetRock/Club/Electro/TV`, `PRESETS`, **`presetBuild(id,dry)`**, `presetEstimate` |
| RENDU DES OBJETS | **`drawItem`** (gros `switch`), `drawDesk`, `drawDeck`, `drawWedge`, `drawTower`, `drawGuitarStack`… |
| SPRITES SVG | `svgSprite`, `drawSprite` (avant/arrière + miroir, variante `…M`), `buildKit`, `buildMic` |
| LUMIÈRES | `solidBox`/`solidTurn` (solides orientés), `FIX` + `drawFixture` (Spot, Beam, Wash, PAR), `mountOf`/`drawMount`/`drawCollar` (accroche), `moverAim`, `drawLens`, `ledCell`, `setScene`, `sceneAim` |
| PERSONNAGES | **`person(x,y,z,o)`**, `buildShowPeople`, `buildCrew`, `bandTargets` |
| VIDÉO & BROADCAST | **`Rig`** (moteur de pièces 3D), `faceQuad`/`blitQuad`, flux caméra (`drawFeed`, `feedFor`), `drawBcam`, `drawDolly`, `drawShoulder`, **`drawJib`** (girafes : `jibPose`, `jibLim`, `drawJibBase`, `drawJibSeg`, `drawJibHead`), `drawDJ`, `drawVidreg` |
| Petites salles, barrières | `drawBarrier` / `barCorner` + `drawBarCorner` (crash barrière, angle automatique selon les voisines), `drawSpkStand`, `ltFrame`/`drawLowTruss`/`ltTrussLines` (pont bas porteur) |
| FX / SHOW | `drawDrape`, `drawSecurity`, `updFX`/`emitFX`, **`drawLights`** (`emit`, `lightFlush`), `emitFrontLight`, `frontTrussFade`, `spawnHaze`/`drawHaze`, `aimLights`, **`drawBeams`** |
| AUDIO | synthé WebAudio (`startAudio`, `playStep`, `updateBeat` → `beat.kick/bar/step/drop`) |
| MA MUSIQUE | `songLoad` → `songFeatures` (bandes, attaques) → `songPeriod` (tempo) → `songGrid` (temps, premier temps) → `songBars` (passages forts) ; `updSongBeat` remplace l'horloge du synthé |
| SYNCHRO LIVE / AMBILIGHT | `liveNode` (worklet `sc-bandes`), `lvBlock` (coups, tempo, énergie, applaudissements, `INS` instruments et solo), `liveStep`/`liveApply`, `liveMic`/`liveTab`, `emitOvation` ; `AMB`/`ambStep` (couleurs de la vidéo), `ambOn` |
| RENDU PRINCIPAL | `drawVenue` (sol/murs par environnement), `drawCables`, `render`, `frame` |
| UI / ENTRÉES | HUD (`#hud` ; en show, la note du public `#showInfo` y remplace budget et poids), panneau d'inventaire, `openPresets`/`loadPreset`, `fit`, gestes tactiles, plein écran |

## 4. Modèle de données

- `items[]` : `{id,t,x,y,r,z,mode}`. `x,y` = case de la grille (coin), `r` = 0..3 (`F[r]` = vecteur « avant »), `z` = hauteur de pose (m), `mode` = `'hang'` ou `'surf'`.
- `cables[]` : `{a,b,type:'power'|'snake'|'sdi',cost}`.
- **Calques** (`layerOf`) : `deck, riser, cov (passe-câbles), obj, air (ponts), hoist, hang, drape`. Une case peut contenir un objet par calque.
- **Modes de pose** (`D.m`) : `deck`, `riser`, `ground` (sol uniquement), `surface` (sol ou dessus de praticable, via `surfH`), `truss`, `hoist`, `hang` (sous un pont), `both` (accroché si possible, sinon posé).
- Accroche : sous un **pont alu** (`air`, hauteur `TZ`) ou sous un **pont bas sur pieds** (`lowtruss`, hauteur `lt.z+LT_HB-LT_DROP`). **Interdit au-dessus d'une tour.** Hauteur d'un objet accroché : `z = support − d.h` → ses crochets sont à `z + d.h`.
- **Environnement** (`ENVS`, `envId`, `envBudget`, `envKw`) : sol, murs, `room` (limites de salle pour la pose, le public, la couverture), palette, public (`crowd:'sides'`). Sauvegardé dans `snap()`. Taille du terrain `gw`/`gh` (festival : 36×44) : `GW`, `GH`, `CX0`, `CY0` changent avec la salle ; tout code qui change `envId` sans `setEnv` doit appeler `gridSet()`. Ne jamais écrire 20 ou 24 en dur. Plein air (`style:'fest'`, `out:1` : `festSky` collines, `festBand`/`festTex` pelouse en texture, `festFloor` usure, plaques et ombres, `festTrees`/`festTree` bosquets, tentes et camion, `festFence` clôtures Heras, `festMarks` ; couleurs `festPal()`) ; **jour / nuit** (`dayMode` dans `snap().env.day`, `isDay()` vrai seulement en plein air, bouton `#bDay` en haut à droite, à gauche de SHOWTIME, `daySet`) : couleurs de jour `ENV().day`, ciel `skyFill`, noir du show presque levé et calque de lumière posé à 32 % dans `drawLights`, fumée à 45 % ; un nouveau dessin de la salle qui change de jour doit tester `isDay()` (la clé de `venueDraw` le contient) ; `crowd:{dens,vis}` : carte de densité `cfK` dans `buildShowPeople` = éventail qui part des bords extérieurs de la scène **tours avant comprises** (`EX0`/`EX1`, angle mort au-delà d'environ 45°), ombre de vue derrière la régie (`SHD`/`shadeK`), fond en dégradé (`pw`), bruit `fN` ; en zone clairsemée (< 0,55) le public arrive en groupes de 2 à 4 ; `okPos` garde une allée libre sur les passe-câbles. Les tours et ponts ne cachent pas la scène (`hiB`) : sinon trou dans la foule derrière chaque tour avant.
- **Familles** (`FAMS`, champ `fam` dans `D`) : plusieurs modèles d'un même matériel = une seule carte avec sous-menu (`openPop`). Teste les propriétés (`D[t].fly` grappe suspendue, `bass` renfort de basses en dB, `fam`) et jamais `t==='linearray'` ou `t==='sub'`, sinon les autres modèles sont oubliés.
- **Escaliers** : teste `D[t].stair` (famille `stairs` : `stairs` avec rampe, `stairsopen` sans), et `D[t].rail` pour la main courante ; jamais `t==='stairs'`. **Praticables de scène** : teste `D[t].stage` (famille `deck` : `deck` 2×1, `deck1` 1×1, `deck22` 2×2 d'une pièce `one`), jamais `t==='deck'`.
- **Projecteurs** : teste `D[t].light` (spot, beam, wash, par, bar, strobe), jamais `t==='spot'`. Le modèle règle `pw` (intensité), `sp` (ouverture), `lights` (poids dans la note), `lm` (affiché) ; formes dans `FIX` (échelle `k`), `BARK` (barres), `STRK` (strobes, blinder).
- **Pendrillon** : son côté est `drapeF(it)` (jamais `F[it.r]`) : derrière les projecteurs qui partagent le pont.
- **Plateforme surélevée** (`platform`, `isPlat`) : calque `deck`, le matériel se pose dessus. Ses garde-corps sont des entrées `{_arm:objet,rail:1}` de `order` (devant ou derrière ce qui est posé) ; pas de garde-corps entre deux plateformes voisines.
- **Éclairages spéciaux** (section « EFFETS LUMIÈRE », après `drawBeams`) : `ball`, `tube`, `matrix`, `uv` ont leur propre lueur dans `GLOW` (et leur centre dans `GLOWC`) ; `follow`, `profile`, `sweep` passent par `drawBeams`. La poursuite vise `starOf()` (le chanteur). Lueur ronde : `blot()` (pastille en mémoire), jamais un dégradé par lampe. **Optique d'un projecteur** : pas de halo flou (refusé, v3.39.1) : `lensDot` (ovale net de la couleur du faisceau, cœur blanc à forte intensité) dans la couche de lumière, `lensGlow` ne pose qu'un point chaud. Le faisceau part du cercle réel du verre (`lensRing(_lensW,_lensD,_lensR)`, posés par `fixGeo`) : sa largeur de départ `w0` vient de ce cercle, jamais d'un nombre de pixels fixe (sinon pointe au milieu de la lentille en gros plan). Tête et faisceau partagent `_pan`/`_tilt` (PAR accroché compris).
- **Bac à sable illimité** : `freeMode` (dans `snap().env.free`). `budgetLeft()` vaut alors `Infinity` : ne jamais l'afficher ni le passer à `fmt()` sans tester `freeMode`.

## 5. Conventions

- **Tout en français** : interface, descriptions, toasts, commits, réponses.
- **Chaque publication** : `const VERSION='x.y.z'` dans `index.html` **et** `const CACHE='stagecraft-vx.y.z'` dans `sw.js` (sinon le téléphone garde l'ancienne version). x.y.0 = fonctionnalité, x.y.z = correctif. Commit : `vX.Y.Z : résumé en français`. Voir le skill `stagecraft-release`.
- Style graphique **vectoriel isométrique fin** : contour sombre ~1 px (`#0b0d10` / `#12161f`), ombres portées douces au sol, acier `#90a4ae`, anthracite `#263238`, alu `#cfd6de`, UI bleu-gris sombre + jaune doré `#ffcf3f`. **Pas de pixel art** (essayé en v2.0, refusé).
- Nombres en `fr-FR` (`fmt()`), unités : `47 944 €`, `37,1 kW`, `1 840 kg`.
- Ordinateur seulement : captures en 1280×800 et 1920×1080. Pas de vérification sur téléphone (le portrait et le paysage de `smoke.py` servent seulement à repérer une erreur de page).
- **Netteté** : `DPR = min(2,5, devicePixelRatio)`, toujours la pleine netteté (une netteté réduite automatique a été essayée en v3.29.0, puis retirée). Tout cache dessiné à l'écran doit avoir `DPR` ou `cam.z*DPR` dans sa clé.

## 6. Leçons apprises — erreurs à ne pas refaire

1. **Gauche / droite d'un personnage** : la main gauche d'un musicien qui regarde vers `(fx,fy)` est du côté monde `(fy,-fx)`. Projette-la avec `P()` pour connaître son côté à l'écran. **Ne jamais utiliser le côté écran « vers lequel il est tourné »** (bug « tous les musiciens sont gauchers »).
2. **Sprites en miroir = chiralité inversée** : `drawSprite` retourne l'image pour certains angles. Un objet asymétrique (batterie) a besoin d'une variante `…M` construite avec la géométrie inversée.
3. **Bras en IK** : coude toujours vers l'extérieur (`arm()` choisit automatiquement), `{low:1}` quand la main est haute (micro, manche). **Chaque épaule écran vise la cible située de son côté écran** (trier les cibles par x), sinon les bras se croisent en X. Pour un personnage qui pivote, calcule les bras en **3D avec `Rig`** (cadreur épaule).
4. **Texte sur une face iso** : jamais de `fillText` à plat à l'écran. Projette-le sur la face avec `faceQuad(get)` + `g.transform(...)` (correction miroir incluse). Voir le logo de la cabine DJ et le libellé CO2.
5. **Tri de profondeur** : `computeOrder` compare des AABB. Quand des volumes s'imbriquent (projecteur sous un pont bas, objet dans une tour), ajoute une **règle explicite** dans `computeOrder` ou dessine en **deux passes** (`ltTrussLines('back')` → projecteurs → `'front'`). Dans un objet composé, utilise `Rig` avec des pièces dont les AABB ne se chevauchent pas (sépare-les en z de quelques mm).
6. **Rien ne doit traverser** : vérifie mâts, pieds, crochets et diagonales en gros plan (zoom 8 à 12) **sous les 4 angles**.
7. **Ne jamais redessiner un calque par-dessus tout** (voir aussi 20) (ex. mur LED après le noir du show) : ça écrase ce qui est devant (le batteur avait disparu). Lève plutôt le noir avec le calque 1 (`emitFrontLight`).
8. **Transparences cumulées** : des dizaines de particules semi-transparentes saturent en blanc. Dessine-les dans un **calque hors écran** posé avec une **opacité plafonnée** (`drawHaze` : 42 % max).
9. **Faisceaux** : lancer de rayon sur les AABB (`drawBeams`). Ils sont découpés en tronçons, chacun devant ou derrière les objets (`lightSlot`). Une source « virtuelle » doit pointer vers son objet hôte (`_host`).
10. **Perception iso** : un objet haut paraît « derrière » sa base. Si l'utilisateur dit « la sélection est décalée », vérifie la géométrie, puis **montre l'emprise réelle** (pieds, colonnes) plutôt qu'un grand rectangle.
11. **Presets** : chaque `put()` doit réussir (`presetBuild` non-dry logue `preset …` en console), `stats.warn` doit être vide, budget restant > 0, kW ≤ 70 % de la capacité. Utilise `tools/tests/presets.py`.
12. **Accrocher** : jamais sur un pont posé sur une tour (règle dans `canPlace`). Line arrays : toujours avec un **moteur** (`hoist`) sur la case. Écrans lourds : ajouter des moteurs si la charge dépasse 50 %.
13. **Patchs par script Python** : remplacer une ancre exacte en vérifiant `s.count(ancre)==1`. Attention à l'indentation de l'ancre et aux guillemets (chaînes `r"""…"""`). Un `assert` qui échoue n'écrit rien : relancer après correction.
14. **Performance** : pas de `createRadialGradient` par particule (sprite mis en cache, `puffSprite`). Flux vidéo rendus une fois par image (`renderFeeds`).
15. **Toujours vérifier avec des captures** avant d'annoncer « corrigé » : edit + show, 4 angles, sur ordinateur (1280×800 et 1920×1080). Les retours de l'utilisateur sont visuels.
16. Le cache du service worker garde l'ancienne version tant que `CACHE` n'a pas changé. Le numéro de version affiché sert à vérifier.
17. **Personnages dans le tri** : pendant le show, `order` mélange objets et personnages (entrées `{_p,kind}`). Tout code qui parcourt `order` doit ignorer les entrées `_p`, et `order=null` au début et à la fin du show.
18. **Cohérence des angles** : la vue (caméra k, objet r) doit être identique à (caméra 0, objet r+k). Sur une face, `u` va toujours de gauche à droite à l'écran (`FP`). Pour un cercle sur une face : `fcirc` ou `Rig.ci`, jamais une ellipse à plat.

19. **Sélection / déplacement** : `pickItem` teste les **pixels réels** (`hitDist`), jamais le rectangle englobant. Pendant un déplacement (`moving`), les objets en main sont retirés de `occ` (`rebuild`) et dessinés par `drawMoving` ; toute action qui change `items` doit d'abord appeler `cancelMove()`. Ce qui est porté suit (`carried`), ce qui perdrait son appui bloque la pose (`fitMove`) : rien ne doit disparaître en silence.

20. **Couche de lumière** (`drawLights`) : ne jamais peindre une lueur du show directement sur `g`. Passe par `emit(0, volume3D, rectÉcran, dessin, appareil)` : elle est rangée avant le premier objet placé devant, qui l'efface avec sa silhouette (`maskOf`, ou redessin pour `LIVE`). Calque 1 = zones où le noir est levé. Les lueurs internes d'un objet doivent tester `!MASK`.

21. **Girafes** (`jib`, `jibxl`) : le bras survole les voisins, donc `computeOrder` ajoute des entrées `{_arm:objet,k}` (un tronçon chacune, boîte = volume balayé pendant tout le show). Tout code qui parcourt `order` doit traiter `_arm` (comme `_p`) : dessiner avec `drawOne`, jamais `drawItem`. Le rectangle à l'écran est `drawnBox`, pas `sbb(ext(it))`. Ne jamais ranger de référence (occ, objets) dans un élément de `items` : `snap()` les sérialise tels quels (utiliser un `WeakMap`, comme `jibMem`). Pose : `jibPose` est calculée 20 fois par seconde (`JIBHZ`, mémorisée dans `jibPM`) et le pied comme les tronçons sont gardés en image par `lvDraw` au même rythme : une nouvelle animation de la girafe doit dépendre de `jibPose`, pas de `T` directement, sinon pied et bras se décalent.

22. **Effets spéciaux** : lasers (`emitLasers`, champ `laser`, jamais `light`), flammes (`emitFire`) et confettis (`emitConf`). Les confettis sont opaques : ils vont dans le calque 2, posé après la lumière, sinon ils brillent. Les particules vivent hors de `items` (`clearFX` au début et à la fin du show). Le lancer de rayon est commun : `rayHit`. Sons : table `SFX` (voix continues, `updSfx`) et `sfxBang` (canons), toujours branchés sur `master` pour suivre le bouton Son et l'arrêt du show. Volumes : `SFXG`, à mesurer **au-dessus de 500 Hz** (un téléphone ne restitue pas les graves, un bruit « égal » à la musique y paraît 15 dB trop fort) et toujours sous la musique. Boutons `.fxp` : `fxPress`/`fxUp`, table `FXBTN` ; un nouvel effet s'y ajoute et passe par `fxActive`.

23. **Horloge unique** : tout mouvement en rythme lit `beat` (`pos` temps écoulés, `kick`, `bar`, `step`, `drop`, `p16` place dans la phrase, 8 = début du drop, `dk` numéro du drop), jamais `T*BPM` ni `bar%16` : sinon il ne suit pas la musique du joueur. `songLat` retire le retard du haut-parleur. Toute retouche de l'analyse se vérifie avec `tools/tests/musique.py` (tempos connus, fichiers passés par le vrai sélecteur).

24. **YouTube** (`song.yt`) : lecteur officiel, dont on ne connaît que le temps (`ytNow`), jamais le son : pas d'analyse possible. Le tempo vient des appuis (`ytFit`, tous les appuis d'une vidéo ensemble), les moments forts du bouton « Fort » (`song.marks`), le tout dans `localStorage` (`stagecraft-yt`). Règles de YouTube : lecteur **visible**, 200 px de côté au moins, rien par-dessus. `song.buf`, `song.seg` et `song.beats` n'existent pas pour une vidéo : tester `song.yt`. L'instant d'un appui se lit dans `e.timeStamp`, pas à l'exécution du code.

25. **Caractère de la musique** (`mood`, rempli par `updSongBeat` ou `updYtBeat`) : `e` énergie du passage, `b` graves/médiums/aigus, `pal` couleurs, `t` temps des mouvements. Il ne s'applique qu'au lightshow automatique (`moodOn()`) : une ambiance choisie au pupitre garde la main. Les effets ont leur propre sortie `sfxBus`, **sans compresseur** (il remontait les effets quand la musique venait de YouTube), réglée par le curseur `sfxVol`.

26. **Synchro live** (`LV`, `INS`, pad `live` → `liveOn`) : l'analyse tourne dans un AudioWorklet (`sc-bandes`, 13 bandes Mid/Side, un bloc toutes les 256 échantillons → `LVQ` → `lvBlock`), jamais à l'image (à 4 images/s on ratait la moitié des coups). Énergie = rang du niveau dans les 60 dernières secondes. Un effet déclenché par l'analyse doit tester `liveDrives()` (sinon il part pendant la musique du jeu). Solo = **part** de l'instrument dans le son (lissée 0,4 s) au-dessus de sa part habituelle **et chanteur silencieux** ; le preset électro n'a pas de musiciens : tester le solo avec `rock`. Voix = corrélation centre (M²−S²), pas M/(M+S) : une guitare panoramiquée à 80 % passe sinon pour une voix. `getDisplayMedia` absent (téléphone) → bouton d'onglet masqué.

27. **Ambilight** (`AMB`, `ambStep`, `ambOn()`) : vidéo du fichier gardée muette et quasi invisible (`.ambV`, pas `display:none`), recalée sur `songTime()` ; image 32×18 lue 12 fois/s. Le formulaire YouTube appelle `liveTab(true)` **avant** `ytLoad` (le clic sur « Ajouter » autorise la fenêtre de partage ; un `await` avant la ferait refuser) ; un refus passe par `toast`, car `ytLoad` efface `#muMsg`. Source : le fichier vidéo s'il joue, sinon l'image de la capture d'onglet (`liveExt.v`, PC) ; en mode `AMB.zone='pip'`, `ambRect` recadre sur `#ytBox` (rapport taille de l'image / `innerWidth`). Les horloges de flash utilisent `T`, qui ralentit quand la machine rame : garder des seuils courts (0,25 s). Ne jamais écrire un commentaire `//` au milieu d'une ligne qui contient encore du code après (le bouton Musique avait disparu).

28. **Pupitre au clavier et conduite** : le clavier suit l'écran de gauche à droite (demande du propriétaire : des touches « qui se suivent ») : 1re rangée de lettres = effets (`FXKEYS` par `e.code` : `KeyQ`…`KeyT`, A Z E R T en AZERTY, libellés via `navigator.keyboard.getLayoutMap`), chiffres = boutons visibles de `#dmx` numérotés de gauche à droite sans trou (`deskPads`, `deskKeys` au début du show : Caméras n'existe qu'avec une régie vidéo), 0 = automatique. `deskDown` lit `e.code`, jamais `e.key` (sur AZERTY, « 1 » sans Maj donne « & »). Pas de touche en double (Blackout = 7, Climax = 5). Espace = flash (`flashOn`), Échap = fin du show. Mouvements : horloge `lsT` (vitesse `lsSpeed`), pas `T`. Tout geste du joueur passe par `setScene`, `fxPress`/`fxUp`, `flashSet` ou `speedSet`, qui appellent `cueRec` ; un nouveau geste doit faire de même pour être enregistré. Conduite : `stagecraft-cues`, clé `cueKey()` (fichier, vidéo YouTube ou musique du jeu), temps `cueNow()` ; `cueSeek` remet l'état noté quand on saute dans le morceau. Les boutons `#padRec`/`#padPlay` sont des `.pad` sans `data-s` : leur état est la classe `cueon`, pas `on`.

29. **Cache de dessin** (section `OBJETS FIXES EN CACHE`, avant `render`) : un objet fixe est dessiné une fois dans sa petite image (`icDraw`), recopiée tant que la vue et la scène (`icVer`, augmenté par `rebuild` et `setEnv`) ne changent pas. Un objet qui **s'anime** (temps, `beat`, `showing`…) sans être un projecteur, un laser, un sub ou dans `LIVE` doit être ajouté à **`ICANIM`** (ou à `ICSLOW` si 12 images/s lui suffisent, comme les écrans des régies et l'ondulation des pendrillons ; les caméras `LIVE` lentes vont dans `LVSLOW`, 20 images/s), sinon il reste figé : `tools/tests/cache.py` le signale. Les objets `LIVE` sont dessinés une fois par image (`lvDraw`) et cette image sert de masque à `lightFlush` (`lvMask`) ; de même pour les personnes (`pvDraw`/`pvMask` : pose du public en cache, petite toile par image pour musiciens et techniciens). La plateforme surélevée et ses garde-corps passent aussi par `lvDraw`, sans horloge (fixes). Public : `crowdDraw` (spectateurs tirés parmi 160 looks `LOOKS` : leurs poses sont partagées dans `crSh`, au pixel près, v3.36.0 ; un nouveau détail propre à un spectateur doit entrer dans `LOOKS` ou dans la clé, sinon il est copié sur ses sosies ; premier rang `role` : images propres ; quelques poses par spectateur, rangées sur des planches partagées par `crAtlas` au **début** de l'image suivante : jamais écrire dans une planche déjà dessinée dans l'image en cours, elle serait recopiée en entier ; le calque de lumière réduit réutilise les images de l'écran). Un changement d'objet passe par `changed()`/`rebuild()`. **Lyres** (`fxDraw`, v3.33.0) : image partagée par modèle, accroche, couleur et angles arrondis (`FXQ`, un demi-pixel au plus à l'écran) ; `fixGeo` calcule une fois par image les angles **exacts** et `_lensW` (faisceaux, lueur `lensGlow` dessinée à part). Un nouveau détail de lyre qui dépend d'autre chose (temps, `beat`) doit entrer dans la clé de `fxDraw`. **Lueurs** : `lightSlot`/`lightPut` ne parcourent que les entrées proches de `ordBox` (`ordNear`, grille de 96 px faite par `ordGrid`). **Salle** (`venueDraw`, v3.34.0) : `drawVenue` est gardé en image de l'écran entier ; ce qui s'y anime pendant le show (bandes des murs électro) est dans la partie `ph===2`, dessinée entre les deux images : tout nouveau détail animé de la salle doit y aller. En plein air, `venueBig` garde tout le terrain (marge de 15 m) dans une seule grande image, refaite seulement quand l'échelle, l'angle, la scène ou le jour changent ; le ciel va dans une image de l'écran à part (`vsC`). Au-delà de 8192 px de côté, retour à `venueDraw` normal. Ponts estompés devant le public : `icDraw(it,.35)` (transparence appliquée dans l'image). PAR et découpes fixes : `fxFix` (même image que les lyres). Mur LED en show : `ledImg` (cellules peintes dans une petite image posée sur la face).

## 7. Où ajouter quoi

- **Nouvel équipement** → skill `stagecraft-iso-art`.
- **Nouveau modèle d'une famille** → une ligne dans `D` avec le même `fam` (+ `kg`, `spl`), son dessin et son emprise `SHW`. Nouvelle famille : une ligne de plus dans `FAMS`. Le sous-menu se fait tout seul.
- **Personnage / rôle / pose** → skill `stagecraft-characters`.
- **Scène prête / environnement de salle** → skill `stagecraft-presets`.
- **Le jeu rame / objet ou effet lourd** → skill `stagecraft-perf`.
- **Publier** → skill `stagecraft-release`.
- **Choisir les tests** → skill `stagecraft-tests`.
