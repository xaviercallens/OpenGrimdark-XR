# OpenGrimdark 40K — Toolkit & Viewer 3D Open Source (Grimdark Sci-Fi Wargame)

Projet **open source (licence MIT)** indépendant, pensé pour les passionnés de wargames de science-fiction gothique / « grimdark » à la *Warhammer 40,000*, **sans aucun asset, texte de règle, nom protégé ni figurine sous copyright Games Workshop**.

> **Avertissement PI / Marques :** Ce projet n'est ni affilié, ni sponsorisé, ni approuvé par Games Workshop Ltd. *Warhammer 40,000* est une marque déposée de Games Workshop Ltd. Tous les exemples, noms de factions fictives et géométries 3D inclus ici sont originaux ou génériques (voir [`docs/LICENCE_ET_PI.md`](docs/LICENCE_ET_PI.md)).

## Contenu du projet

| Dossier / Fichier | Rôle |
|---|---|
| [`web/index.html`](web/index.html) | **Visualiseur tactique 3D autonome** (0 dépendance externe, fonctionne hors ligne) : table 60×44", ruines gothiques procédurales, escouades sur socles 25–60 mm, orbit/zoom, mesure en pouces (`"`), ligne de vue (LoS) bloquée par les murs, calculateur Mathhammer intégré, import JSON d'armée. |
| [`tools/mathhammer.py`](tools/mathhammer.py) | Calculateur de probabilités **exact + Monte Carlo** (touches, relances, blessures F vs E, PA, sauvegardes/invulnérables, dégâts, Feel No Pain) — bibliothèque standard Python uniquement. |
| [`tools/test_mathhammer.py`](tools/test_mathhammer.py) | Suite de tests unitaires vérifiant les formules analytiques et la cohérence statistique. |
| [`data/sample_army.json`](data/sample_army.json) | Exemple de deux forces génériques *grimdark sci-fi* (aucun contenu Games Workshop). |
| [`data/catalog_assets.json`](data/catalog_assets.json) | Catalogue structuré (JSON) des meilleurs dépôts GitHub vérifiés et sources d'assets 3D libres de droit (CC0 / CC-BY). |
| [`docs/GITHUB_REPOS.md`](docs/GITHUB_REPOS.md) | Sélection vérifiée des meilleurs dépôts GitHub open source (étoiles, licences, dates, alertes DMCA et spam). |
| [`docs/ASSETS_3D_LIBRES.md`](docs/ASSETS_3D_LIBRES.md) | Guide complet des **modèles 3D, textures PBR et HDRI libres de droit (CC0 / CC-BY)** : Quaternius, Kenney, Poly Pizza, Poly Haven, ambientCG, OpenGameArt, OpenForge/OpenLOCK. |
| [`docs/LICENCE_ET_PI.md`](docs/LICENCE_ET_PI.md) | Bonnes pratiques juridiques pour maintenir un projet 100 % open source et légal. |

## Démarrage rapide

### 1. Ouvrir la table tactique 3D
Ouvrez simplement [`web/index.html`](web/index.html) dans votre navigateur (aucun serveur ni build requis), ou lancez un serveur local :
```powershell
python -m http.server 8080 --directory web
# Puis ouvrir http://localhost:8080
```

### 2. Lancer le calculateur Mathhammer et ses tests
```powershell
python tools/test_mathhammer.py
python tools/mathhammer.py --attacks 10 --bs 3 --strength 5 --toughness 4 --ap -1 --damage 2 --save 3 --invuln 5 --reroll-hits 1 --fnp 6 --mc 20000
```

## Feuille de route proposée
- [ ] Import direct de modèles **glTF / GLB CC0** (Quaternius, Kenney, Poly Pizza) par glisser-déposer dans le viewer 3D.
- [ ] Éditeur de listes JSON + export imprimable façon fiche d'unité (inspiré de `PrettyScribe`).
- [ ] Textures PBR et HDRI **CC0** (Poly Haven / ambientCG) optionnelles hors dépôt (script de téléchargement avec contrôle de licence et SHA-256).
- [ ] Mode combat multi-tours / scénario avec objectifs et zones de déploiement.
- [ ] Intégration possible avec un backend **Godot** (`tabletop-club`) ou **Rust/WASM** (`grimtable`).

## Licence
Code source, documentation et géométries procédurales originales sous **licence MIT** (`LICENSE`). Les assets tiers référencés conservent leurs licences respectives (principalement CC0 1.0 ou CC-BY 4.0).
