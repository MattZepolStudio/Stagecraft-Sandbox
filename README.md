# Stagecraft Sandbox

Jeu de bac à sable isométrique (HTML5 / Canvas, sans dépendance) : monte une scène de concert de A à Z — praticables, ponts alu, moteurs, line arrays, lyres, brume, backline, câblage — puis lance le **SHOWTIME**.

## Jouer
Ouvre `index.html` dans un navigateur, ou via GitHub Pages : https://mattzepolstudio.github.io/Stagecraft-Sandbox/

## Commandes
- Clic / tap : poser · Glisser : se déplacer (souris : peindre praticables, ponts, barrières)
- Molette / pincer : zoom · R ou clic droit : rotation · Suppr : supprimer · G : grille · Ctrl+Z : annuler · Espace : Showtime

## Installer comme une application (plein écran)
Dans Chrome sur Android : menu ⋮ → **Installer l'application** (ou « Ajouter à l'écran d'accueil »).
Le jeu se lance alors en plein écran, sans barre d'adresse, et fonctionne hors ligne.
Dans le navigateur, le bouton ⛶ (ou la touche F) passe aussi en plein écran.

## Contenu du jeu
- **Montage** : praticables, escaliers, ponts alu et tours, moteurs, pont bas sur pieds, line arrays, subs, retours, enceintes sur pied, colonnes, mini line arrays et line arrays au sol, lyres Spot/Beam/Wash, PAR, barres LED, strobes, machines à brume, étincelles, CO2, lasers, confettis, flammes, pendrillons, backline, régies façade/retours/lumière/vidéo, caméras, câbles (courant, multipaire, SDI), barrières, agents de sécurité.
- **Règles réalistes** : budget, puissance électrique (kW), charge des ponts (kg), couverture sonore, sécurité (passe-câbles, moteurs, barrières), score.
- **Showtime** : lumières animées et pupitre DMX, mur LED et IMAG, musiciens et techniciens animés, public, brume, audio synthétisé, 4 angles de caméra.
- **Scènes prêtes** : Rock (arena), Club (café-concert), Électro/DJ (scène en T), Captation TV (studio) — chacune avec sa salle, son budget et sa puissance.

## Développement (avec Claude Code dans VS Code)
- `CLAUDE.md` : carte du code, modèle de données, conventions et **leçons apprises** (à lire avant toute modification).
- `.claude/skills/` : procédures détaillées chargées automatiquement par Claude Code :
  - `stagecraft-release` : version + cache, tests, captures, commit et push ;
  - `stagecraft-iso-art` : dessiner un équipement isométrique ;
  - `stagecraft-characters` : musiciens, public, techniciens ;
  - `stagecraft-presets` : scènes prêtes et environnements de salle.
- `tools/tests/` : tests Playwright (`smoke.py`, `angles.py`, `presets.py`) et captures ciblées (`shot.py`).
- `CHANGELOG.md` : historique des versions.
