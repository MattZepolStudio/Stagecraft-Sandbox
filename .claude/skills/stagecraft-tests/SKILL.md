---
name: stagecraft-tests
description: Choisir les tests à lancer avant de publier Stagecraft Sandbox — seulement ceux liés au changement, plus smoke.py, pour qu'une petite publication prenne 3 à 5 minutes au lieu de 20. À utiliser avant chaque publication, après une fusion avec l'autre session, ou quand on se demande quels tests lancer.
---

# Quels tests lancer

Décision du propriétaire (2026-12-18) : **seulement les tests liés au changement**, plus `smoke.py`. La batterie complète prenait une vingtaine de minutes, parce que plusieurs tests jouent de la musique en temps réel.

## Règle

1. Toujours `smoke.py` : il charge tout le jeu, le show et les presets, et relève les erreurs de page.
2. Plus les tests des zones touchées (tableau ci-dessous). Une zone touchée = une fonction modifiée, ou une fonction qui la lit.
3. **Un test à la fois** pour ceux marqués ⏱ : ils mesurent des temps (coups, appuis, applaudissements). En parallèle, la machine ralentit et ils échouent à tort. Les autres peuvent tourner ensemble, deux ou trois à la fois.
4. Un échec pendant une exécution en parallèle : relancer ce test **seul** avant de chercher un bug.
5. Batterie complète **seulement** si le changement touche le cœur partagé par tout le jeu : `computeOrder`, `render`/`frame`, `canPlace`, `drawLights`/`emit`, `snap`/`restore`, l'audio de base (`startAudio`, `master`, `beatCore`), ou les styles communs du HUD. Ou si le propriétaire la demande.
6. Dans la réponse au propriétaire, dire quels tests ont tourné. Si un test lié n'a pas tourné, le dire aussi.

## Zone touchée → tests

| Zone (fonctions, fichiers) | Tests | Durée env. |
|---|---|---|
| Toujours | `smoke.py` | 1–2 min |
| Dessin d'un objet, caméra, `drawItem`, `Rig`, sprites | `angles.py` + captures `shot.py` (4 angles), `cache.py` si l'objet s'anime | 1 min |
| Cache de dessin : `icDraw`, `lvDraw`, `crowdDraw`, `ICANIM`, ordre de dessin de `render` | `cache.py` | 1 min |
| Presets, `ENVS`, catalogue `D` (prix, kW, kg), `computeStats` | `presets.py` | 1 min |
| Batteries, batteur, praticables batterie, pas de 50 cm (`DRK`, `drawKit`, `drumEv`, `isHF`, `drawRiser`, `occK`, `surfP`, `canPlace`) | `batteries.py` (en 5 parties : `0 1`, `2 3`, `pas`, `styles`, `show`), `deplacer.py`, `grille.py`, `pedales.py`, `presets.py`, `cache.py fest` | 2 min |
| Pédales d'effet, trajets des musiciens (`PEDK`, `drawPed`, `bandPed`, `bandGrid`, `bandGo`) | `pedales.py`, `guitares.py`, `claviers.py`, `presets.py`, `cache.py fest` | 2 min |
| Guitares, basses, amplis, rack, guitariste (`GTM`, `insDraw`, `drawAmp`, `gtrPairs`, `gtrPose`, `gtrStrap`, `bassPlay`) | `guitares.py`, `grille.py`, `deplacer.py`, `presets.py`, `cache.py fest` | 3 min |
| Claviers, modules, claviériste (`isKb`, `drawKbd`, `KBK`, `kbGroups`, `kbStep`, `deskFront`) | `claviers.py`, `grille.py`, `dj.py`, `presets.py`, `cache.py fest` | 3 min |
| Line arrays et subs suspendus (`LAK`, `drawLA`, `LAA`, `D[t].fly`) | `linearray.py` (en 3 parties : `pose`, `regles`, `show`), `tours.py`, `presets.py`, `angles.py`, `cache.py fest` | 1 min |
| Tours, moteurs, ponts, plein air (`D[t].tower`, `lift`, `drawTowerHead`, `towUnder`, `trussDrag`) | `tours.py`, `presets.py`, `angles.py`, `cache.py fest` | 2 min |
| Murs LED, visuels (`D[t].led`, `LEDVS`, `ledOf`, `ledCf`) | `led.py`, `ambilight.py`, `presets.py`, `cache.py electro` | 2 min |
| Piste Écrans, vidéos, hauteur des pistes (`ve`, `#scr`, `VL`, `tlHFit`) | `ecrans.py`, `led.py` | 2 min |
| Cabines DJ (`D[t].dj`, `DJK`, `drawDJ`, `djScreen`, `djFront`) | `dj.py`, `presets.py`, `cache.py electro` | 2 min |
| Flight cases, empilage (`stk`, `wantStk`), `isAng`, `obbSep` | `flight.py`, `grille.py`, `deplacer.py` | 2 min |
| Grille, `isFree`, `fitAt`, angle des retours, `rotate`, Ctrl + glisser | `grille.py`, `deplacer.py` | 1 min |
| Totems, cercles suspendus, `ringSlots`, `topH`, `canPlace` modes `totem` et `ring` | `pieces.py` | 1 min |
| Familles `FAMS`, sous-menus, inventaire, barre d'outils du montage | `familles.py` | 1 min |
| Sélection, déplacement, `pickItem`, `startMove`/`fitMove`, `carried` | `deplacer.py` | 2–3 min |
| Effets spéciaux, `SFX`/`SFXG`, `sfxBus`, boutons `.fxp` | `sons.py` ⏱ | 2 min |
| « Ma musique » fichier : `songLoad`, `songFeatures`, `songGrid`, `mood`, panneau `#mMusic` | `musique.py` ⏱ | 6 min |
| Synchro live (analyse de la musique jouée) : `lvBlock`, `INS`, worklet, ovation | `live.py` ⏱ | 4 min |
| Ambilight : `AMB`, `ambStep`, vidéo du fichier | `ambilight.py` ⏱ | 2 min |
| Pupitre au clavier, conduite : `deskDown`, `cue*`, `#dmx`, `setScene`, `flashOn`, `lsSpeed` | `pupitre.py` ⏱ | 1–2 min |
| Effet ou objet lourd, faisceaux, brume, particules, netteté | `fluidite.py` (skill `stagecraft-perf`) | 2 min |

Exemples :
- Nouveau projecteur → `smoke.py`, `angles.py` + captures, `presets.py` s'il entre dans un preset, `fluidite.py` s'il a un faisceau.
- Texte d'un bouton du panneau musique → `smoke.py`, `musique.py`.
- Nouvelle touche du pupitre → `smoke.py`, `pupitre.py`.

## Après une fusion avec l'autre session

Ses tests ont déjà tourné de son côté. Relancer `smoke.py`, les tests de **mes** zones et ceux d'une zone que nous avons modifiée tous les deux. Pas la batterie complète.

## Commandes

```bash
export PYTHONIOENCODING=utf-8      # Windows : accents dans la console
python tools/tests/smoke.py        # sous Windows : python, pas python3
python tools/tests/pupitre.py "$TEMP/m"   # dossier facultatif : captures d'écran
```
Un test réussi finit par `… OK` et une sortie 0. Un échec affiche les lignes `!!`, puis `ECHEC : …`.
