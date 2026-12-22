---
name: stagecraft-iso-art
description: Ajouter ou redessiner un équipement de Stagecraft Sandbox en vectoriel isométrique (catalogue, dessin avec Rig ou box/fquad, faces, texte sur face, sprites, ombres, tri de profondeur, éclairage, accroche). À utiliser pour tout nouvel objet ou toute refonte graphique.
---

# Dessiner un équipement isométrique

## 1. Déclarer l'objet (catalogue `D`)

```js
monObjet:{n:'Nom affiché',c:'audio',w:1,d:1,h:1.2,cost:900,kw:.4,kg:20,m:'surface',rot:1,desc:'Phrase pour le joueur. La flèche indique …'},
```
- `c` : catégorie (`struct, audio, light, power, video, deco`) ; `w×d` : emprise en cases (avant rotation) ; `h` : hauteur (m), utilisée pour l'AABB, la sélection et le tri.
- `m` : `deck | riser | ground | surface | truss | hoist | hang | both` (voir `canPlace`).
- Options : `light:'spot|beam|wash|par|bar|strobe'` (devient une source dans `aimLights`/`drawBeams`), `la:1` (source sonore pour la couverture, voir `laLevel`), `cap` (kW fournis), `sup` (kg supportés), `paint:1` (pose en glissant).
- **Modèle d'une famille** : `fam:'sub'` (clé de `FAMS`) range l'objet dans le sous-menu de la carte. Renseigner aussi `kg` et `spl` (affichés), `fly:1` pour une grappe suspendue, `bass` pour un caisson. Dessins paramétrés existants : `SUBK` (caissons), `LAK` (grappes), `FIX` (lyres et PAR), `BARK` (barres LED), `STRK` (strobes et blinder).
- Ajouter le `case 'monObjet':` dans **`drawItem`**. Les miniatures utilisent le même code (`THUMB` vrai) : si la face utile n'est pas vue avec `r=0`, ajoute l'objet à la liste `r:2` dans `thumb0`.

## 2. Dessiner : deux outils

**a) Boîtes alignées** (`box`, `ob`, `fquad`, `FP`, `VIS()`, `ff` = face avant visible, `bkf` = face arrière) : rapide pour les objets simples.

**b) `Rig(cx,cy,z0,f)`** : repère local `(a, b, c)` avec `a` = côté (vers la droite du « regard » `f`), `b` = vers l'avant `f`, `c` = hauteur. **À privilégier pour les objets composés** (régies, caméras, rail, cabine DJ, pont bas) :
```js
const R=Rig(cx,cy,it.z,F[it.r]);
R.box(a0,a1,b0,b1,c0,c1,'#1a1c20',{top:'#25282e',deco:v=>{ /* v.top, v.bm (face -b), v.bp (+b), v.am, v.ap */ R.rq(v.top,u0,v0,u1,v1,'#ff3b30') }});
R.hex(c8,col,opts);              // hexaèdre quelconque (pentes, châssis inclinés)
R.custom(pts,()=>{ /* dessin libre en P(...R.Lw(a,b,c)) */ }); // AABB = boîte englobante des points
R.flush();                       // tri topologique des pièces puis dessin
```
- Les pièces ne doivent **pas se chevaucher en AABB** : sinon l'ordre est incertain et un mât peut passer devant une diagonale. Sépare-les de quelques mm en z, ou découpe la pièce.
- Rotation libre (personnage qui pivote) : `Rig` accepte n'importe quel vecteur `f` unitaire.

## 3. Style imposé

- Contour sombre fin : `stroke` `#0b0d10` / `rgba(8,10,14,.9)`, largeur 0,7 à 1.
- Ombrage par face : dessus clair, côté gauche écran `sh(col,-.18)`, droite `sh(col,-.42)` (géré par `box`/`hex`).
- Ombre portée au sol : `dropShadow` (automatique) ou `softShadow(x,y,z,r)`. Exclure dans `dropShadow` les objets qui dessinent leur propre ombre (personnages, rail).
- Matières : acier `#90a4ae`, anthracite `#263238`, alu `#cfd6de` / `#9aa4ae`, noir mat `#141518`.
- Tubes / câbles : `line(A,B,'#0b0d10',w+1.5)` puis `line(A,B,couleur,w)`.
- **Texte ou image sur une face** : jamais à plat à l'écran :
```js
const[TL,TR,BL]=faceQuad((u,v)=>FP(b,ff,u,v)); // ou (u,v)=>R.S(q,u,v)
g.save();g.transform((TR[0]-TL[0])/100,(TR[1]-TL[1])/100,(BL[0]-TL[0])/100,(BL[1]-TL[1])/100,TL[0],TL[1]);
g.fillText('CO2',50,32);g.restore();          // repère 100×100 sur la face
blitQuad(canvas,TL,TR,BL,grid);                // pour une image (écrans, flux vidéo)
```

## 4. Sprites SVG (objets très détaillés)

`svgSprite(nom,builder)` construit l'image une fois ; `drawSprite(nom,r,cx,cy,z)` choisit avant/arrière et **retourne en miroir** selon l'angle. **Objet asymétrique** (gauche ≠ droite) → construire aussi `nom+'F'+'M'`/`'B'+'M'` avec la géométrie inversée (ou, mieux, dessiner en volume avec `exRig` et `drawParts`, comme la batterie `drawKit`), sinon il change de sens quand on tourne la caméra.

## 5. Lumières, accroche, faisceaux

- Objet accroché : `z = support − d.h`, accroche dessinée par `drawMount(it)` (tiges + traverse, `MDROP` m sous les tubes) et `drawCollar` (colliers, dessinés avec la poutre). Jamais sous un pont posé sur une tour.
- Sur le **pont bas** : lyres réduites de 20 %, accroche orientée sur le pont, poutre en deux passes (`ltTrussLines`).
- Source lumineuse : `it._lens` (écran) / `it._lensW` (monde) servent d'origine au faisceau et à la lueur. Si tu changes l'échelle du dessin, transforme-les aussi.
- `drawBeams` arrête le faisceau sur le premier objet touché (AABB `ext`). Si l'objet doit laisser passer la lumière, exclus son calque.

## 6. Tri de profondeur

`ext(it)` donne l'AABB monde (à surcharger pour les objets fins décalés, comme les pendrillons). Si deux objets s'imbriquent, ajoute une règle dans `computeOrder` (voir pont bas et ses projecteurs), ou dessine une partie après coup dans la boucle de `render`.

**Objet qui survole ses voisins** (girafes caméra) : `ext` ne couvre que la base ; la partie haute est découpée en tronçons `{_arm:objet,k,e}` ajoutés dans `computeOrder`, avec une boîte qui couvre tout le mouvement. Dessiner une entrée de `order` avec `drawOne`, et utiliser `drawnBox(it)` pour le rectangle écran complet (sélection, contour, miniature).

## 7. Crash barrières

- **Sens** : `F[it.r]` pointe vers le **public**. Plancher côté public (+b), marchepied et jambes de force côté scène (-b). Au-dessus d'un passe-câbles, la barrière est surélevée (`up`).
- **Angles** : il n'y a pas d'objet « coin ». `barCorner(it)` en déduit un quand la barrière a **exactement deux voisines, perpendiculaires**, chacune alignée sur sa propre ligne et orientées de façon cohérente ; sinon elle reste droite. `s=1` : angle sortant (plancher en L à l'extérieur), `s=-1` : angle rentrant. Le dessin est dans `drawBarCorner`.
- **Toute modification se fait dans les deux** : `drawBarrier` (droite) et `drawBarCorner` (angle), sinon les raccords se voient. La grille est commune (`barMesh`).
- **Plancher à part** : pendant le show, les planchers concernés par `plateApart` sont dessinés avant tout le reste (`drawBarrier(b,true)`), pour que les gens soient debout dessus.
- **Masques de lumière** : en qualité basse (`lightQ` ≤ 0,5), les masques du public **et** des barrières sont ignorés ensemble. N'en garder qu'un fait apparaître une silhouette sombre sur les gens.

## 8. Fluidité : ranger le nouvel objet dans le bon cache

Tout nouvel objet doit entrer dans **une** de ces lignes. Par défaut (rien à écrire) il est considéré comme fixe.

| Le nouvel objet… | À faire |
|---|---|
| ne bouge jamais | rien : image gardée (`icDraw`), puis fondue dans un lot pendant le show |
| a quelques états (voyant, membrane, hélice) | l'ajouter à `ICANIM` et lui donner un numéro d'état dans `anKey` : une image par état. Un caisson (`bass`), un laser (`laser`) ou un strobe (`light:'strobe'`) y est déjà : toute animation de plus doit changer son numéro |
| s'anime lentement (écran, tissu) | `ICSLOW` (12 images/s) |
| bouge et cache la lumière (caméra, agent) | `LIVE`, plus `LVSLOW` si 20 images/s suffisent |
| s'anime sans arrêt | `ICANIM` seul : redessiné à chaque image, à éviter |

- Le dessin reste dans `ext(it)` + 24 px, sinon il est coupé dans son image. S'il déborde, corrige `ext`.
- Un oubli se voit : l'objet reste **figé**. `cache.py` donne son nom.

**Nouveau projecteur**
- Lyre, PAR ou découpe : une ligne dans `D` (`light`, `pw`, `sp`, `lm`) et une dans `FIX`. Le cache (`fxDraw`), le faisceau, les effets et le pupitre suivent. Un détail animé en plus (autre que couleur et angles) doit entrer dans la clé de `fxDraw`.
- Barre : `BARK`. Strobe ou blinder : `STRK`.
- Nouveau **type** de lumière : intensité de base dans `drawBeams` et `LVBASE`, ou lueur propre dans `GLOW` ; vérifie aussi qu'il appartient à un groupe `LXG`, sinon on ne peut pas le choisir au pupitre.
- Lueur toujours par `emit(...)`, avec un rectangle écran **au plus juste** : trop grand, il oblige à découper des dizaines d'objets pour rien.
- Couleur et fondu : `bGrad` (faisceau), `blot` (lueur ronde). Jamais de dégradé créé à chaque image pour chaque lampe.

## 9. Vérifier

`python3 tools/tests/shot.py --preset rock --at X,Y,Z --zoom 8 --angle 0..3 [--show]`. Regarde : contours, rien qui traverse, texte lisible et dans le plan, ombre au sol, miniature dans l'inventaire.

Puis `python tools/tests/cache.py` (rien de figé, même image) et, pour un objet animé ou un projecteur, `python tools/tests/fps.py 2 rock ancien.html index.html` : le show ne doit pas perdre plus de 10 %.
