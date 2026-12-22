---
name: stagecraft-characters
description: Créer ou corriger les personnages de Stagecraft Sandbox (musiciens, public, techniciens, agents, cadreurs) avec person() — rôles, poses, bras en IK, droitier/gaucher, instruments, accessoires, ordre de dessin. À utiliser dès qu'un personnage est concerné.
---

# Personnages (`person(x,y,z,o)`)

Depuis la v3.60.0, tout le monde est dessiné par **`NP(g,cx,cy,s,o,K)`** (lire la leçon 38 de `CLAUDE.md`). `person` traduit un rôle en options `NP` ; `pubLook`/`pubPose` font de même pour le public ; `crewKit` pour ceux qui tiennent un gros appareil.

Repère du corps : `u` = côté (u > 0 = **sa gauche**), `v` = hauteur vers le haut (pieds 0, hanches 25, épaules 41,6, tête 50), `d` = profondeur. Taille totale : 57 unités, 1 unité ≈ 1 px à l'échelle 1.

**Bras** : `o.arms=[droit, gauche]`, chacun `{e, h, grip, z}` (coude et main dans le repère du corps) ou `{hs, grip, …}` (main visée à l'écran). `grip` : `fist open relax pocket mic wave fret none`. `z` négatif = derrière le buste, `.3` = par-dessus le vêtement. Main près du corps : toujours vérifier le profil et le dos.

**Style voulu** : main = bloc simple avec pouce, bord de manche droit, semelle épaisse claire, pas de détail fin qui disparaît de loin (seuil `S*K`), hauteurs de bras variées.

**Vérifier** : chaque rôle sous les 4 angles, en gros plan et de loin, plus une suite d'images pendant le show (saut de bras, coude qui se retourne).

## Options utiles de `o`
`fx,fy` (direction du regard, monde), `role` (`sing, gtr, drum, keys, dj, tech, roadie`), `pose` (`fist, clap, clasp`), `arms:'up'`, `skin, hair, hs` (coiffure : `short long mohawk afro beanie pony buzz rocker capback`), `shirt, pants, jacket, vest, print`, `crew` (CREW + badge), `phones`, `boom`, `shades`, `beard`, `bang`, `wave`, `knee`, `jump`, `_k1/_k2` (cibles des mains, locales), `noArms`.

## Règles qui ont causé des bugs

1. **Côté de la main gauche** : `ql=P(x+fy, y-fx, z)` → `ls = signe(ql.x - sx)`. C'est le côté écran de **sa** main gauche. Guitare : le manche part vers `ls`, la main gauche (manche) part de l'épaule écran `ls>0 ? Rs : Ls`. Ne jamais utiliser `tn` (côté vers lequel il est tourné) pour la latéralité.
2. **Batterie droitière** : charley et caisse claire à **gauche** du batteur, ride et tom basse à droite. La main droite croise vers la charley. Les cibles sont calculées dans `buildShowPeople` (`kit:{sn,hh,cr,tm}`), puis converties en local par `bandTargets`.
3. **Pas de bras en X** : deux mains visées à l'écran (`_k1/_k2`) sont triées par x, l'épaule de gauche prend la cible de gauche (`pair` dans `person`).
4. **Coudes** : `reach` place le coude vers le bas et l'extérieur ; `eo` l'impose, `sf` l'assouplit, `mn` empêche la main de se coller à l'épaule (avant-bras en moignon).
5. **Personnage qui pivote ou tient un gros appareil** (cadreurs, girafe, poursuite) : `crewKit(cx,cy,z,f,x0,y0,f0,look,bob,ft)` trie les pièces du corps avec celles du matériel. Repère (a = sa droite, b = devant, c = hauteur en m). Fournit `part`, `B`, `cyl`, `limb`, `whole`/`up`/`fore` (bras `[épaule, coude, main]`), `grip` (main fermée), `zoomLens`, `tally`. Boîtes locales disjointes, puis `drawParts(R.parts,va,vb)`. `ft` : pieds qui font des pas.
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

## Ajouter une figure de musicien (v3.61.0)
1. Durée en temps dans `ACTS`. 2. Un `case` dans `bandPose` : `W.w` écart des pieds, `b` genoux pliés, `k` à genoux, `f` buste penché, `n` manche, `p` pied sur le retour, `up` bras droit levé, `mc` micro tendu, `m.J` saut, `m.spin` tour, `m.gz` geste du chanteur (`SINGG`). 3. Son poids dans `bandIdle` (ou `bandPlan` pour tout le groupe).
Vérifier de face, de dos et de profil, avec le micro en main (bras devant la poitrine, jamais caché par la manche).

## Vérifier
Public et barrières : en Showtime, sous les 4 angles, tester la scène avec des angles de barrières, une régie entièrement fermée, une régie ouverte à l'arrière, et une régie où une caméra remplace une barrière.

Gros plan (`shot.py --zoom 6..9`) sous les 4 angles, en Showtime **et** en Montage. Contrôle : latéralité, aucun bras qui traverse le buste, mains sur leur cible, accessoire du bon côté.
