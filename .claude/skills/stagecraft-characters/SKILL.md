---
name: stagecraft-characters
description: Créer ou corriger les personnages de Stagecraft Sandbox (musiciens, public, techniciens, agents, cadreurs) avec person() — rôles, poses, bras en IK, droitier/gaucher, instruments, accessoires, ordre de dessin. À utiliser dès qu'un personnage est concerné.
---

# Personnages (`person(x,y,z,o)`)

Silhouette vectorielle dessinée en coordonnées **locales écran** : `u` horizontal, `v` vertical (négatif vers le haut), unité ≈ 1 px à l'échelle 1 (`o.s` met à l'échelle). Repères : pieds `v=0`, hanches `-25`, épaules `-42`, tête `-48.5` (assis : `0 / -17 / -23.5`).

## Options utiles de `o`
`fx,fy` (direction du regard, monde), `role` (`sing, gtr, drum, keys, dj, tech, roadie`), `pose` (`fist, clap, clasp`), `arms:'up'`, `skin, hair, hs` (coiffure : `short long mohawk afro beanie pony buzz rocker capback`), `shirt, pants, jacket, vest, print`, `crew` (CREW + badge), `phones`, `boom`, `shades`, `beard`, `bang`, `wave`, `knee`, `jump`, `_k1/_k2` (cibles des mains, locales), `noArms`.

## Règles qui ont causé des bugs

1. **Côté de la main gauche** : `ql=P(x+fy, y-fx, z)` → `ls = signe(ql.x - sx)`. C'est le côté écran de **sa** main gauche. Guitare : le manche part vers `ls`, la main gauche (manche) part de l'épaule écran `ls>0 ? Rs : Ls`. Ne jamais utiliser `tn` (côté vers lequel il est tourné) pour la latéralité.
2. **Batterie droitière** : charley et caisse claire à **gauche** du batteur, ride et tom basse à droite. La main droite croise vers la charley. Les cibles sont calculées dans `buildShowPeople` (`kit:{sn,hh,cr,tm}`), puis converties en local par `bandTargets`.
3. **Pas de bras en X** : quand deux cibles de mains existent (`_k1/_k2`), trier par x écran : `if(kl[0]>kr[0])[kl,kr]=[kr,kl]` → l'épaule écran gauche prend la cible de gauche.
4. **Coudes** : `arm(S,H,bend,{low:1})` laisse pendre le coude sous la main (micro, manche, console). Sans `low`, le coude part vers l'extérieur.
5. **Personnage qui pivote en continu ou porte un objet 3D** (cadreurs épaule et trépied) : ne pas utiliser `person` (silhouette plate). `crewKit(cx,cy,z,f,x0,y0,f0,look,bob)` dessine **tout le corps en volume** (jambes, buste, tête, coiffures, casque) et fournit `part`, `B`, `cyl`, `limb`, `whole` (bras), `zoomLens`, `tally` ; `drawShoulder` et `drawBcam` y ajoutent caméra et bras dans le même repère (a = sa droite, b = devant, c = hauteur) : silhouettes par `hull2`, pièces à boîtes locales disjointes, tri par `drawParts(parts,va,vb)`. Un fil ou un arceau autour de la tête se dessine en deux fois (partie cachée avant la tête, partie visible après).
   Pas de liseré lumineux (`rim`) sur les personnages : refusé par l'utilisateur en v3.10.6.
6. **Placement relatif à un objet** : chanteur derrière son micro (`-f*0.52`), DJ collé à sa cabine (`-f*0.44`), technicien côté opérateur des régies (`b=-0.62`). Un recul trop grand paraît « à côté » en isométrique.
7. **Musiciens dans le show** : `buildShowPeople` (groupe), `buildCrew` (techniciens), `drawSecurity` / `drawBcam` / `drawShoulder` (personnages intégrés à un objet). Le public évite les cases `obj` et `deck`, reste dans `RB()` (limites de salle), et seulement sur les côtés si `ENV().crowd==='sides'`.
8. **Ordre de dessin** : les personnages sont insérés dans la boucle de `render` par clé (`(SX*x+SY*y)*10+1.3`). Ne jamais redessiner un calque par-dessus après coup (ex. mur LED), sinon ils disparaissent.
9. **Gros plans vidéo** : `drawFeed` réutilise `person` avec `s` ≈ 2,2 à 3,5 et un regard forcé vers la caméra. Les cibles de mains liées au décor (`_h1`, `_k1`, `mic`) sont remises à `undefined` pour ce rendu.

## Public et barrières (`buildShowPeople`)

Règles demandées par l'utilisateur, à conserver :
1. **Zones accessibles** (`open`) : le public arrive par le fond de la salle et se propage de case en case. **Tout objet** du calque `obj` l'arrête, pas seulement les barrières : sinon il entre dans un enclos par la case où une caméra remplace une barrière. Une zone fermée reste vide.
2. **Enclos de régie** : personne entre les barrières et les pupitres (`foh, mon, lightdesk, vidreg`), même si un côté est ouvert. Ces cases sont retirées de `open`. Le public reste autour, à l'extérieur.
3. **Premier rang sur le plancher** : seulement si `guards()` le permet, c'est-à-dire si la barrière **protège la scène**. Il faut que la personne regarde vers la scène, que la case derrière la barrière soit reliée à la scène (`back`), et qu'aucun pupitre du côté public ne soit à moins de 5 cases derrière. Donc jamais sur les barrières d'une régie ou d'une zone fermée.
4. **Angles** : sortant (`s=1`) = une personne de chaque côté et une à la pointe ; rentrant (`s=-1`) = personne. Personne non plus sur une barrière posée sur un passe-câbles.
5. `role:'rail'` = mains posées sur la barre (cibles `kb`, hauteur 1,21 m). Pieds à `z=.045` (épaisseur du plancher).

Un nouveau type de pupitre doit être ajouté à la liste `desks`, sinon son enclos se remplit de public.

## Vérifier
Public et barrières : en Showtime, sous les 4 angles, tester la scène avec des angles de barrières, une régie entièrement fermée, une régie ouverte à l'arrière, et une régie où une caméra remplace une barrière.

Gros plan (`shot.py --zoom 6..9`) sous les 4 angles, en Showtime **et** en Montage. Contrôle : latéralité, aucun bras qui traverse le buste, mains sur leur cible, accessoire du bon côté.
