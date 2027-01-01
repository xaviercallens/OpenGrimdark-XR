# Licences tierces, moteurs 3D & droits d'utilisation (100 % Open Source / CC0 / MIT / Apache-2.0)

Ce fichier recense de manière exhaustive les moteurs open source, bibliothèques, forks et artefacts 3D inclus ou référencés par **`OpenGrimdark-XR`**, ainsi que leurs droits exacts d'utilisation commerciale et non commerciale.

> **Garantie PI :** Aucun fichier, modèle 3D, texture, texte de codex ou marque déposée appartenant à Games Workshop Ltd n'est présent dans ce dépôt.

---

## 1. Moteurs 3D & XR inclus / utilisés

| Composant | Version | Licence | Droits d'utilisation | Emplacement / Source |
|---|---|---|---|---|
| **Godot Engine** | `4.7.1-stable` | **MIT** | Libre : usage personnel, commercial, modification, redistribution. | https://godotengine.org/ |
| **Three.js** | `r172` | **MIT** | Libre : vendu/embarqué hors ligne dans `web/vendor/three/` avec notice `LICENSE`. | [`web/vendor/three/LICENSE`](web/vendor/three/LICENSE) · https://github.com/mrdoob/three.js |
| **Godot XR Tools** | fork MIT | **MIT** | Libre : interactions VR/MR Godot (installé localement via `scripts/install_addons.ps1`). | https://github.com/xaviercallens/godot-xr-tools |
| **Godot OpenXR Vendors** | `v5.2.1` | **MIT** | Libre : Passthrough & Hand Tracking Meta Quest 3 / 3S. | https://github.com/xaviercallens/godot_openxr_vendors |

---

## 2. Artefacts 3D embarqués (`assets/models_cc0/` & `godot_xr/assets/models_cc0/`)

Tous les modèles 3D `.glb` (glTF 2.0 binaire) embarqués sont créés par **Quaternius (Tomas Laulhé)** et publiés sous licence **CC0 1.0 Universal (Domaine public)** :
- **Droits :** utilisation libre (personnelle, éducative, commerciale), modification, redistribution et intégration dans des jeux open source ou commerciaux **sans aucune restriction** ni attribution obligatoire (nous créditons néanmoins l'auteur par transparence).
- **Empreintes SHA-256 vérifiées** dans [`data/assets_manifest.json`](data/assets_manifest.json).

| Fichier `.glb` | Rôle dans le jeu 3D | Auteur & Pack d'origine | Licence | Taille |
|---|---|---|---|---:|
| `azur_trooper.glb` | Combattants **Azur** (blindé léger / fusil) | Quaternius — *Cyberpunk Pack* (`Enemy_2Legs_Gun.glb`) | **CC0 1.0** | 324 Ko |
| `viride_brute.glb` | Combattants **Viride** (guerrier lourd) | Quaternius — *Cyberpunk Pack* (`Enemy_Large.glb`) | **CC0 1.0** | 431 Ko |
| `carapace_bio.glb` | Essaim **Carapace** (bio-éclaireur alien) | Quaternius — *Easy Enemies Pack* (`Spider.glb`) | **CC0 1.0** | 449 Ko |
| `acier_heavy.glb` | Vétérans **Acier** (tourelle / marcheur lourd) | Quaternius — *Cyberpunk Pack* (`Turret_Cannon.glb`) | **CC0 1.0** | 74 Ko |
| `ruin_wall.glb` | Ruines hautes bloquant la LoS (`≥ 3"`) | Quaternius — *Modular Sci-Fi Pack* (`Wall_1.glb`) | **CC0 1.0** | 65 Ko |
| `fan_vent.glb` | Barricades industrielles à turbine (`Couvert +1`) | Quaternius — *Modular Sci-Fi Pack* (`Details_Vent_3.glb`) | **CC0 1.0** | 23 Ko |
| `objective_pad.glb` | Marqueurs d'objectifs tactiques (`O1`, `O2`, `O3`) | Quaternius — *Modular Sci-Fi Pack* (`Props_Teleporter_1.glb`) | **CC0 1.0** | 40 Ko |

---

## 3. Forks GitHub & architectures IA réutilisées

| Dépôt forké / source | Licence | Usage dans `OpenGrimdark-XR` |
|---|---|---|
| [`xaviercallens/xgames`](https://github.com/xaviercallens/xgames) | Open source (auteur) | Architecture *Bomber Prout* `HybridAgent` (vote adaptatif RL + MCTS) & `BrowserModelLoader`. |
| [`xaviercallens/tabletop-club`](https://github.com/xaviercallens/tabletop-club) | **MIT** | Architecture plateau 3D Godot. |
| [`xaviercallens/Niemandsland`](https://github.com/xaviercallens/Niemandsland) | **MIT** | Conventions plateau escarmouche 3D agnostique. |
| [`xaviercallens/MR-Godot-Template`](https://github.com/xaviercallens/MR-Godot-Template) | **MIT** | Gabarit Réalité Mixte Quest 3 / 3S. |
| [`xaviercallens/4Hammer`](https://github.com/xaviercallens/4Hammer) | **MIT** | Masque strict d'actions légales (`action_mask`). |
| [`xaviercallens/PettingZoo`](https://github.com/xaviercallens/PettingZoo) | **MIT** | Interface multi-agents AEC (2–4 joueurs & Co-op 2v2). |
| [`xaviercallens/TabletopGames`](https://github.com/xaviercallens/TabletopGames) | **MIT** | Évaluation MCTS / Expectiminimax plateau. |
| [`xaviercallens/reinforce-tactics`](https://github.com/xaviercallens/reinforce-tactics) | **Apache-2.0** | *Reward shaping* tactique et *self-play*. |
