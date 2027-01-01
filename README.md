# OpenGrimdark-XR — Wargame de plateau & Réalité Mixte (Meta Quest 3S)

[![CI](https://github.com/xaviercallens/OpenGrimdark-XR/actions/workflows/ci.yml/badge.svg)](https://github.com/xaviercallens/OpenGrimdark-XR/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-d4a14c.svg)](LICENSE)

Projet **open source (licence MIT)** combinant **jeu de plateau tactique *grimdark sci-fi*** et **Réalité Virtuelle / Réalité Mixte (VR/MR) sur Meta Quest 3S**, propulsé par **Godot 4.7.1 + OpenXR** (PCVR sur **RTX 2070** ou APK autonome) et **WebXR**.

> **Avertissement PI / Marques :** Projet indépendant, non affilié ni approuvé par Games Workshop Ltd. *Warhammer 40,000* est une marque déposée de Games Workshop Ltd. Aucun asset, texte de règle ni figurine sous copyright GW n'est inclus (voir [`docs/LICENCE_ET_PI.md`](docs/LICENCE_ET_PI.md)).

## Ce que contient ce dépôt

| Chemin | Description |
|---|---|
| [`godot_xr/`](godot_xr/) | **Projet Godot 4.7.1 OpenXR** prêt pour **Meta Quest 3S** (Passthrough MR *alpha-blend*, VR, et fallback bureau 3D) + portage GDScript de Mathhammer (`scripts/mathhammer.gd`) + presets d'export PCVR RTX 2070 & APK Android Quest 3S. |
| [`web/play3d.html`](web/play3d.html) | **Jeu de plateau 3D jouable (Three.js r172 MIT hors ligne + modèles Quaternius CC0 `.glb` + WebXR Meta Quest 3S)** : plateau *Forge Rouge 30×22"* PBR avec ombres douces, 4 factions 3D, modes 2–4J & **Co-op 2v2**, IA Hybride **RL Bomber-Prout + MCTS**, Overwatch 6+, Moral 2D6, faisceaux 3D & caméras Tactique / Dessus / Vue Figurine. |
| [`web/play2d.html`](web/play2d.html) | **Jeu de plateau 2D jouable (mobile & navigateur, 2, 3 ou 4 joueurs)** : plateau réaliste *Forge Rouge 30×22"*, 4 équipes (Azur, Viride, Carapace, Acier), **modes préconfigurés 1H vs 1–3 IA, 2H vs 1–2 IA, Co-op 2v2 (2H Alliés vs 2 IA), Hot-Seat 2–4H**, **IA Hybride RL Bomber-Prout + MCTS adaptatif**, Overwatch 6+, Moral/Ébranlement (`2D6`), prévisualisation Mathhammer et lancers D6 visibles. |
| [`assets/models_cc0/`](assets/models_cc0/) | **7 artefacts 3D `.glb` Quaternius (CC0 1.0 — Domaine public)** vérifiés par SHA-256 ([`data/assets_manifest.json`](data/assets_manifest.json)) et détaillés dans [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md). |
| [`tools/rl_agent.py`](tools/rl_agent.py) | **Moteur IA multi-agents RL + MCTS (100 % CPU)** inspiré de `xaviercallens/xgames` (*Bomber Prout*), `4Hammer`, `PettingZoo`, `TabletopGames` et `reinforce-tactics` — exporte la politique entraînée vers [`data/rl_policy_forge_rouge.json`](data/rl_policy_forge_rouge.json) (`tools/test_rl_agent.py`). |
| [`docs/IA_REINFORCEMENT_LEARNING.md`](docs/IA_REINFORCEMENT_LEARNING.md) | Documentation de l'intégration *Bomber Prout* (`xgames`) + 4 forks IA RL/MCTS. |
| [`web/xr.html`](web/xr.html) | **Prototype WebXR (Three.js)** pour tester la table 3D en MR/VR (échelle 1:1) directement depuis le navigateur Meta Quest 3S. |
| [`web/index.html`](web/index.html) | **Visualiseur tactique 3D autonome** (0 dépendance, hors ligne) : table 60×44", ruines gothiques, mesure en pouces, LoS bloquée par les murs, déplacement, Mathhammer temps réel, import JSON. |
| [`tools/mathhammer.py`](tools/mathhammer.py) | Calculateur de probabilités **exact + Monte Carlo** (stdlib Python) avec suite de tests (`tools/test_mathhammer.py`). |
| [`data/sample_army.json`](data/sample_army.json) | Exemple de deux armées fictives génériques (source unique synchronisée vers `godot_xr/data/`). |
| [`data/catalog_assets.json`](data/catalog_assets.json) | Catalogue JSON des dépôts GitHub vérifiés et des sources 3D CC0 / CC-BY. |
| [`scripts/`](scripts/) | Scripts PowerShell/Python : lancement Godot RTX 2070 avec vérification du verrou GPU, clonage des 5 forks MIT, détection ADB Quest 3S, sync des données. |
| [`docs/META_QUEST_3S_GUIDE.md`](docs/META_QUEST_3S_GUIDE.md) | Guide complet Meta Quest 3S (WebXR, PCVR RTX 2070, APK Android OpenXR). |
| [`docs/ARCHITECTURE_XR.md`](docs/ARCHITECTURE_XR.md) | Diagramme d'architecture (Mermaid) & choix techniques. |
| [`docs/FORKS_ET_REUTILISATION.md`](docs/FORKS_ET_REUTILISATION.md) | Liste des **5 forks MIT** sous `xaviercallens/*` et leur rôle. |
| [`docs/GITHUB_REPOS.md`](docs/GITHUB_REPOS.md) | Sélection vérifiée des meilleurs dépôts GitHub open source (alertes DMCA & spam incluses). |
| [`docs/ASSETS_3D_LIBRES.md`](docs/ASSETS_3D_LIBRES.md) | Guide complet des modèles 3D, textures PBR et HDRI **CC0 / CC-BY** (Quaternius, Kenney, Poly Pizza, Poly Haven, ambientCG, OpenGameArt, OpenForge/OpenLOCK). |

## Forks open source créés pour ce projet (MIT / Apache-2.0)
- [`xaviercallens/tabletop-club`](https://github.com/xaviercallens/tabletop-club) *(Godot 3D physics tabletop — MIT)*
- [`xaviercallens/godot-xr-tools`](https://github.com/xaviercallens/godot-xr-tools) *(Interactions VR/AR Godot — MIT)*
- [`xaviercallens/godot_openxr_vendors`](https://github.com/xaviercallens/godot_openxr_vendors) *(Extensions Meta Quest 3/3S OpenXR — MIT)*
- [`xaviercallens/Niemandsland`](https://github.com/xaviercallens/Niemandsland) *(Table 3D OnePageRules — MIT)*
- [`xaviercallens/MR-Godot-Template`](https://github.com/xaviercallens/MR-Godot-Template) *(Gabarit Mixed Reality Quest 3 — MIT)*
- [`xaviercallens/4Hammer`](https://github.com/xaviercallens/4Hammer) *(Actions légales wargame & `action_mask` — MIT)*
- [`xaviercallens/PettingZoo`](https://github.com/xaviercallens/PettingZoo) *(Interface multi-agents AEC 2–4J — MIT)*
- [`xaviercallens/TabletopGames`](https://github.com/xaviercallens/TabletopGames) *(MCTS / Expectiminimax plateau — MIT)*
- [`xaviercallens/reinforce-tactics`](https://github.com/xaviercallens/reinforce-tactics) *(Reward shaping & self-play RL tactique — Apache-2.0)*
- Architecture hybride RL + Heuristique portée depuis [`xaviercallens/xgames`](https://github.com/xaviercallens/xgames) (*Bomber Prout*).

## Démarrage rapide

```powershell
# 1. Installer les greffons MIT Godot (xr-tools + openxr-vendors v5.2.1) sur D:\
.\scripts\install_addons.ps1

# 2. Synchroniser les données et lancer les tests
python scripts/sync_data.py
python tools/test_mathhammer.py

# 3. Ouvrir le visualiseur 3D (index.html) ou WebXR Quest 3S (xr.html)
python -m http.server 8080 --directory web

# 4. Lancer la validation Godot headless ou ouvrir dans Godot 4.7.1
.\scripts\run_godot_pcvr.ps1 -HeadlessCheck
.\scripts\run_godot_pcvr.ps1 -Editor

# 5. Vérifier si le Meta Quest 3S est branché en USB
.\scripts\check_quest3s_adb.ps1

# 6. Cloner les 5 forks MIT dans third_party/
.\scripts\setup_forks.ps1
```

## Feuille de route
- [ ] Intégrer `godot_openxr_vendors` & `godot-xr-tools` dans `godot_xr/addons/` (préhension 3D des figurines, ancres spatiales sur table réelle).
- [ ] Remplacer les maillages procéduraux par des modèles **glTF / GLB CC0** (Quaternius *Animated Mech Pack* & *Modular Sci-Fi MegaKit*, Kenney *Castle/Space*).
- [ ] Ajouter le raycast de préhension VR + dés physiques 3D + sauvegarde de partie multijoueur.
- [ ] Exporter et tester le premier APK signé sur Meta Quest 3S.

## Licence
Code, documentation et scènes originales sous **licence MIT** (`LICENSE`).
