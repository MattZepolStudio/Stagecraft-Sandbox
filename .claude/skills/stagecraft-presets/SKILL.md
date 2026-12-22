---
name: stagecraft-presets
description: Créer ou modifier une scène prête (preset) et son environnement de salle dans Stagecraft Sandbox (ENVS, presetBuild, budget, kW, câbles, validation sans alerte). À utiliser pour la galerie « Scènes prêtes » ou un nouveau décor de salle.
---

# Scènes prêtes et environnements

## Environnement de salle (`ENVS`)
```js
club:{n:'Café-concert',kw:14,floor:[c1,c2],back:[..],aud:[..],wall:[cy,cx],style:'club',
      room:{x0:3,y0:7,x1:17,y1:21}, pal:['#ffb74d','#ff8a3d'], crowd:'sides'?, lab:['BACKSTAGE','PUBLIC']}
```
- `style` pilote `drawVenue` (`arena` béton, `club` parquet + briques, `electro` sol sombre brillant + liserés, `tv` studio + marquages, `fest` herbe, arbres et clôture de chantier : `festEdge`).
- `out:1` : plein air, avec bouton jour / nuit ; `day:{floor,back,aud}` : couleurs du sol de jour.
- `gw`, `gh` : taille du terrain (20×24 par défaut, festival 36×44). `labY` : ligne du mot PUBLIC au sol.
- `crowd:{dens,vis}` (plein air) : foule `dens` fois plus serrée devant la scène ; la carte `cfK` (`buildShowPeople`) fait l'éventail depuis les bords de la scène et ses tours avant, l'angle mort au-delà de 45°, l'ombre derrière la régie et le fond en petits groupes ; `vis` vide aussi l'arrière des objets hauts du public. Moins de monde à dessiner, même impression de foule.
- `room` limite la pose (`canPlace` → « Hors de la salle »), le public, la couverture sonore et le cadrage (`fit`).
- `pal` remplace la palette automatique du show ; `envId==='tv'` active l'éclairage « studio » (lyres calées sur les musiciens) et les caméras live par défaut.
- L'environnement est sauvegardé (`snap().env`). « Partir de zéro » repasse en `arena`.

## Écrire un preset
```js
function presetX(put,C){
  for(let y=4;y<=8;y++)for(let x=5;x<=13;x+=2)put('deck',x,y);
  const foh=put('foh',8,19,2), mon=put('mon',17,6,1);
  C(foh,mon,'snake');           // câbles : 'power' | 'snake' | 'sdi'
}
PRESETS.push({id:'x',env:'arena',margin:60000,power:[['distro',13,1,2]],t:'Titre',d:'Description',c:'#ffb020',fn:presetX});
```
- `put(t,x,y,r)` renvoie `null` si la pose est refusée. **Un refus = un bug** : `presetBuild(id,false)` le logue en console (`preset id t x y raison`).
- `presetBuild` : pose tout, ajoute des armoires ou groupes (`power`) tant que kW > 70 % de la capacité, puis fixe **budget = coût + `margin`** (arrondi au millier supérieur).
- Ajoute une icône dans `PICONS` (galerie).

## Règles de validation (avant de publier)
`python3 tools/tests/presets.py` doit afficher, pour chaque preset :
- aucune ligne `preset …` (aucune pièce refusée) ;
- `warn: []` (sécurité 100 %) ;
- budget restant > 0 et kW ≤ 70 % de la capacité.

Pièges déjà rencontrés :
- Line array **ou** écran accroché sur une case de pont posée sur une tour → refusé (règle) ; place-le une case plus loin, avec un moteur.
- Escalier : collé au bord d'un praticable, **posé au sol** (pas sur le praticable).
- Pont surchargé (> 50 %) → ajouter des `hoist` sur le pont ; en plein air (`ENV().out`), des `towerlift` : les moteurs y sont refusés.
- Câbles qui traversent le public sans passe-câbles → alerte : poser une ligne de `ramp`.
- Régie façade sans multipaire (`snake`) → alerte.
- Public sur un catwalk : le public évite déjà les cases `deck`.
- Crash barrières : `r` oriente la barrière vers le **public** (plancher de ce côté). Deux lignes perpendiculaires qui se rejoignent forment l'angle toutes seules.
- Le public entre par le fond de la salle : une ligne d'objets ou de barrières sans passage laisse vide toute la zone située derrière. Vérifie en Showtime que la fosse se remplit.

## Vérifier visuellement
`python3 tools/tests/shot.py --preset X --show --at x,y,z --zoom 2` puis une vue par angle ; la photo des 4 scènes s'obtient avec `--all-presets`.
