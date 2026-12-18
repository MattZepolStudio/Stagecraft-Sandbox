# Format de show lumière Stagecraft (`show.json`, version 1)

Ce document décrit le fichier qu'une IA (ou une personne) peut écrire pour piloter la lumière et les effets du jeu sur un morceau précis. Le jeu lit ce fichier, le vérifie (`showCheck`) et le joue tout seul, calé sur la musique.

Exemple complet et valide : [`show-exemple.json`](show-exemple.json).

## 0. À l'attention de l'IA qui lit ce document

Ta mission : écrire un `show.json` valide pour **un morceau précis**, en suivant ce document. Pour ça, il te faut 4 informations : la **durée**, le **tempo** (BPM), l'**instant du premier temps** de la mesure 1, et la **structure** (intro, couplets, refrains, montées, drops, breaks, outro, en mesures ou en secondes).

1. **Les infos sont déjà au-dessus de ce document** (consigne copiée depuis le jeu : durée, tempo, premier temps, drops, énergie de chaque mesure) : écris directement le show, sans poser de question.
2. **On t'a donné le fichier audio** (MP3, WAV…) : analyse-le toi-même si tu sais exécuter du code. Par exemple, avec Python et `librosa` : `beat_track` pour le tempo et les temps, l'énergie RMS par mesure pour la structure, et les drops là où l'énergie et les basses remontent fort après une montée. Annonce en une ligne ce que tu as trouvé (tempo, premier temps, sections), puis donne le JSON.
3. **Tu n'as ni infos ni fichier** : ne devine pas. Pose **une seule question** : demande le fichier audio, ou à défaut le titre et l'artiste, la durée, le tempo et la structure. Propose aussi la méthode la plus simple : charger le morceau dans le jeu (Ma musique), puis cliquer **Copier pour une IA**, qui donne toutes les infos mesurées.
4. **Tu connais le morceau seulement par son titre** : tu peux estimer sa structure, mais dis-le clairement, et préfère les temps `b` (mesures) avec le tempo officiel.

Quand tu as ce qu'il faut, réponds avec **le JSON complet dans un seul bloc de code**, sans autre texte que la ligne d'analyse du cas 2 et, à la fin, une phrase pour l'importer : copier ta réponse puis bouton **Coller un show** dans Ma musique (ou l'enregistrer dans un fichier `.json` et bouton **Importer un show**).

## 1. Structure

```json
{
  "format": "stagecraft-show",
  "v": 1,
  "n": "Nom du show",
  "song": { "title": "Titre", "dur": 214.5, "bpm": 128, "first": 0.42 },
  "cues": [ ],
  "events": [ ]
}
```

| Champ | Obligatoire | Sens |
|---|---|---|
| `format` | oui | toujours `"stagecraft-show"` |
| `v` | conseillé | version du format : `1` |
| `n` | non | nom du show |
| `song.title` | non | titre du morceau |
| `song.dur` | conseillé | durée du morceau en secondes |
| `song.bpm` | si un événement utilise `b` | tempo, entre 40 et 250 |
| `song.first` | non | instant du premier temps de la mesure 1, en secondes (0 par défaut) |
| `cues` | non | effets propres à ce show (voir § 4) |
| `events` | oui | la partition : liste d'événements (voir § 2) |

## 2. Événements

Chaque événement a **un temps** et **une action** `do`.

**Temps**, au choix :
- `"t": 48.2` : secondes depuis le début du morceau ;
- `"b": "17.1"` : mesure 17, temps 1. Mesures et temps sont comptés à partir de 1, avec 4 temps par mesure. Un demi-temps s'écrit `"17.2.5"`. Il faut alors `song.bpm` (et de préférence `song.first`).

L'ordre des événements dans la liste n'a pas d'importance : le jeu les trie.

Quand le morceau est chargé dans le jeu, les temps `b` sont calés sur **le rythme que le jeu a mesuré** : « mesure 33 » tombe sur sa mesure 33, même si `bpm` ou `first` sont un peu faux. Sans morceau chargé, ils sont calculés avec `bpm` et `first`.

**Actions :**

| `do` | Champs | Effet |
|---|---|---|
| `cue` | `id` (§ 3 ou § 4), `fade` facultatif (en temps, réservé) | lance cet effet et le garde jusqu'au prochain `cue`, `auto` ou `black` |
| `auto` | — | rend la main au lightshow automatique, qui suit l'énergie de la musique |
| `black` | — | noir complet (équivaut au cue `black`) |
| `live` | `on` : 1 ou 0 | lumière qui suit le son en direct (Auto-DMX) |
| `imag` | `on` : 1 ou 0 | caméras live sur le mur LED, s'il y a une régie vidéo |
| `fx` | `id` : `flame`, `conf`, `co2`, `spark`, `fog` ; `len` (secondes) **ou** `on` (1 / 0) | flammes, confettis, CO2, étincelles, fumée. Avec `len`, l'effet s'arrête tout seul |
| `flash` | `on` : 1 ou 0 | tout à fond (touche Espace) ; penser à remettre `on: 0` |
| `speed` | `v` de 0,25 à 4 | vitesse des mouvements (1 = normal) |
| `follow` | `who` : `sing`, `gtr`, `bass`, `keys`, `dj`, `drum`, `auto` | artiste suivi par la poursuite |

Un effet spécial ne part que si l'objet est posé sur la scène (machine à flammes, canon à confettis…). Sinon, l'événement ne fait rien.

## 3. Cues du jeu (IDs réservés)

| `id` | Nom | Moments (tags) | Durée conseillée (mesures) |
|---|---|---|---|
| `balayage` | Balayage doux | calm | 8 |
| `ciel` | Faisceaux dans la fumée | calm | 8 |
| `centre` | Focus centre | calm, mid | 8 |
| `aube` | Aube qui se lève (lyres qui convergent et respirent) | calm | 8 |
| `nappe` | Nappe laser (lasers en vague, lyres douces au centre) | calm, mid | 8 |
| `contre` | Contre-jour qui frappe (pont fond sur la grosse caisse, blinders au premier temps) | mid | 4 |
| `chenillard` | Chenillard gauche-droite (lyres, barres LED, lasers) | mid | 4 |
| `balancier` | Balancier lasers et cercles | mid | 4 |
| `vague` | Vague | mid | 4 |
| `croise` | Croisements | mid | 4 |
| `cercles` | Cercles décalés | mid | 4 |
| `huit` | Huit pairs / impairs | mid, high | 4 |
| `eventailOF` | Éventail qui respire | mid | 8 |
| `verticale` | Vague verticale | mid, high | 4 |
| `facefond` | Face et fond séparés | mid, high | 4 |
| `tempete` | Tempête de strobes (strobes, blinders, lasers en ciseaux) | high | 4 |
| `ballyhoo` | Ballyhoo | high | 4 |
| `escalier` | Escalier | high | 4 |
| `ciseaux` | Ciseaux | high | 4 |
| `prisme` | Rideau de beams au prisme | high, drop | 4 |
| `impact` | Impact blinders (blinders et strobes sur la grosse caisse) | drop | 4 |
| `public` | Éventail sur le public | drop | 4 |
| `ballydrop` | Ballyhoo du drop | drop | 4 |
| `montee` | Montée (accélère, clignote, strobes de plus en plus rapides) | build | 2 |
| `monteeV` | Montée verticale (avec strobes) | build | 2 |
| `warm` | Ambiance chaude | pad | — |
| `electro` | Show électro (cyan / rouge) | pad | — |
| `follow` | Poursuite seule | pad | — |
| `strobe` | Strobe / Climax | pad | — |
| `black` | Blackout | pad | — |

## 4. Créer ses propres cues

Un cue du show a un `id` qui commence par `u:`. Il est fait de **couches** (`L`). Chaque couche pilote un **groupe** de projecteurs. Une couche placée plus loin dans la liste remplace les précédentes pour les projecteurs de son groupe.

```json
{ "id": "u:facePulse", "n": "Pont face qui pulse", "tags": ["mid"], "hold": 4, "fade": 0, "lvl": 0.9,
  "L": [
    { "g": "movers", "pos": {"f": "wave", "ofs": 3.2}, "dim": {"f": "chase"}, "col": {"f": "grad", "c": ["#00e5ff", "#5e5ce6"]} },
    { "g": "face", "dim": {"f": "pulse", "src": "kick", "lo": 0.3, "hi": 1.2}, "col": {"f": "fixed", "c": ["#ffffff"]} }
  ] }
```

| Champ | Sens |
|---|---|
| `tags` | `calm`, `mid`, `high`, `build`, `drop` (indicatif) |
| `hold` | durée en mesures quand le lightshow automatique le choisit |
| `fade` | fondu d'entrée, en temps (couleurs et intensités passent de l'effet précédent à celui-ci). Sans `fade` : 2 temps, 0 au début d'un drop |
| `lvl` | niveau général de 0 à 1 (1 par défaut) |

**Groupes `g` :**

| `g` | Projecteurs |
|---|---|
| `movers` | toutes les lyres (spot, beam, wash) |
| `beams`, `spots`, `washes` | un seul type de lyre |
| `pars` | PAR accrochés |
| `bars` | barres LED |
| `rideaux` | lyres barres (rideau de 8 faisceaux) : couleur et intensité |
| `face` | pont avant (côté public) |
| `fond` | pont arrière |
| `sol` | lyres posées au sol |
| `blinders` | blinders (4 lampes chaudes) |
| `strobes` | stroboscopes |
| `lasers` | lasers (avec `lz` pour la figure) |

Dans un groupe, les projecteurs sont rangés de gauche à droite. `u` = place dans le groupe, de 0 à 1.

**Mouvement `pos`** : `{f, v, ofs, sym}`.
- `f` (figure) : `sweep` balayage, `wave` vague, `cross` croisements, `focus` centre, `fanAud` éventail sur le public, `bally` ballyhoo, `fanOC` éventail qui s'ouvre, `circle` cercles, `eight` huit, `tilt` montée et descente, `sky` vers le ciel, `curtain` rideau, `stagger` escalier, `converge` convergence, `scissor` ciseaux.
- `v` : vitesse (1 par défaut).
- `ofs` : `"alt"` (pairs et impairs en opposition) ou un nombre (décalage réparti sur le groupe, 3,2 ≈ une vague).
- `sym` : `"mirror"` (la moitié droite reflète la gauche).

**Intensité `dim`** : `{f, lo, hi, v, w, src}`.
- `f` : `static` fixe, `pulse` pulse sur la musique, `chase` chenillard, `alt` alternance, `cascade` cascade sur la mesure, `breathe` respiration, `strobe` stroboscope, `build` montée, `hit` coup sur le premier temps de chaque mesure, `rush` flashs qui accélèrent pendant une montée, `soft` respire doucement avec la musique, `energy` allumé seulement dans les passages énergiques, `dropHit` un coup au début des drops seulement.
- `static` avec `hi: 0` éteint le groupe : utile pour couper lasers, strobes et blinders dans un passage calme.
- `lo` / `hi` : niveaux bas et haut (1 = normal, 0 = éteint).
- `v` : vitesse.
- `w` : finesse du chenillard.
- `src` : `kick`, `bass`, `mid`, `high`, `none`.

**Couleur `col`** : `{f, c, v, accent}`.
- `f` : `pair` A/B en alternance, `fixed` une seule couleur, `run` couleurs qui courent, `split` gauche/droite, `grad` dégradé sur le groupe, `flow` dégradé qui glisse.
- `c` : liste de couleurs `"#rrggbb"`. Sans `c`, c'est la palette du moment. Choisis des couleurs **vives**, avec au moins une composante proche de `ff` (`#0050ff`, `#ff2d55`, `#7a3cff`, `#00e5ff`) : une couleur sombre comme `#2b5876` donne un faisceau terne, presque invisible. Pour une ambiance calme, baisse plutôt `lvl` ou `hi`.
- `v` : vitesse.
- `accent` : `"white"` (éclat blanc sur le premier temps quand l'énergie est forte).

**Figure laser `lz`** (couches du groupe `lasers`) : `{f}` avec `f` = `sway` balancement, `wave` vague, `scissor` ciseaux, `chase` chenillard. Sans `lz`, les lasers changent de figure tout seuls. Un cue sans couche `lasers`, `strobes` ou `blinders` laisse ces appareils en automatique.

**Faisceau `beam`** : `{zoom, breathe, prism}`.
- `zoom` : ouverture, 1 = normale, 0,55 = serrée.
- `breathe` : 1 = l'ouverture respire.
- `prism` : 1 = chaque Beam se divise en 3.

## 5. Conseils pour écrire un bon show

- Couleurs : vives et saturées, jamais sombres (voir `col`).
- **Reste sobre** : un vrai éclairagiste laisse respirer. Un changement de cue par phrase de **8 mesures** (mesures 1, 9, 17…), 16 sur les couplets. Jamais deux changements à moins de 4 mesures, sauf montée et drop.
- **Une ambiance par passage** : les couleurs `c` d'un cue colorent toute la scène (lyres, PAR, barres, mur LED). Garde les **mêmes deux couleurs** sur tout un couplet ou un refrain, et change-les seulement au passage suivant.
- Les projecteurs qu'un cue ne pilote pas restent dans un état calme (couleur du passage, intensité qui suit la musique) : inutile de tout piloter.
- Couplets et intro : cues `calm`, `speed` 0,7 à 0,9. Refrains : `mid` ou `high`, `speed` 1 à 1,1. Jamais plus de 1,1.
- **Flash, CO2, confettis, flammes** : seulement sur les 2 ou 3 plus gros drops du morceau, pas à chaque refrain.
- **Avant un drop** : `montee` ou `monteeV` 2 mesures avant, puis `black` sur le dernier temps (par ex. `"32.4"`). Au drop (`"33.1"`) : un cue `drop`, `flash` d'un temps, CO2 ou confettis.
- Pont ou break : `warm` ou `centre`, fumée (`fog`).
- Fin : un cue `calm` qui ralentit, puis `black` sur le dernier temps.
- `follow` sur le soliste pendant un solo, puis retour à `sing`.

## 6. Importer dans le jeu

**Faire écrire le show par une IA** : charge le morceau, puis clique **Copier pour une IA** dans le cadre Show lumière. Le jeu copie une consigne avec la durée, le tempo, le premier temps et les drops détectés, suivie de cette spécification. Colle-la dans l'IA, copie toute sa réponse, puis clique **Coller un show** : le jeu retrouve le JSON tout seul, même avec du texte autour. Tu peux aussi enregistrer la réponse dans un fichier `.json` et utiliser **Importer un show**.

1. Charge d'abord le morceau dans **Ma musique** (bouton note de musique). Sans morceau, le show suit la musique du jeu.
2. Dans le cadre **Show lumière**, clique **Importer un show** et choisis le fichier `.json`.
3. Le show est rangé avec ce morceau et se joue tout seul au lancement du show. Le bouton **Conduite** du pupitre l'arrête ou le relance.

**Exporter la conduite** télécharge en `show.json` ce qui est noté pour le morceau : un show importé ou tes gestes enregistrés avec **Enreg.**. Tu peux le retoucher, le donner à une IA, puis le réimporter.

## 7. Vérification

Le jeu refuse un show qui contient une erreur et explique laquelle :
- format ;
- id inconnu ;
- `b` sans `bpm` ;
- groupe, figure, intensité ou couleur inconnus ;
- cue `u:` en double.

Il signale aussi, sans refuser, ce qui est seulement suspect : un événement après la fin du morceau, une vitesse ramenée entre 0,25 et 4.
