# Forks GitHub & plan de réutilisation (100 % MIT / Apache-2.0)

Neuf dépôts open source **sous licence MIT ou Apache-2.0** ont été **forkés** sous `xaviercallens/*` pour alimenter `OpenGrimdark-XR` (clonables à la demande dans `third_party/` via `.\scripts\setup_forks.ps1`), complétés par l'architecture RL maison de [`xaviercallens/xgames`](https://github.com/xaviercallens/xgames) (*Bomber Prout*).

## 1. Forks 3D / XR / Meta Quest 3S (MIT)

| Fork | Dépôt d'origine | Étoiles | Licence | Rôle dans `OpenGrimdark-XR` |
|---|---|---:|---|---|
| [`xaviercallens/tabletop-club`](https://github.com/xaviercallens/tabletop-club) | `drwhut/tabletop-club` | 1 517 | **MIT** | Référence architecture **Godot** : physique de dés/figurines, import de modèles, réseau multijoueur. |
| [`xaviercallens/godot-xr-tools`](https://github.com/xaviercallens/godot-xr-tools) | `GodotVR/godot-xr-tools` | 763 | **MIT** | Briques VR/AR Godot : préhension de figurines (*pickup*), pointeur laser, locomotion, UI 3D. |
| [`xaviercallens/godot_openxr_vendors`](https://github.com/xaviercallens/godot_openxr_vendors) | `GodotVR/godot_openxr_vendors` | 207 | **MIT** | Greffon OpenXR officiel pour **Meta Quest 3 / 3S** : Passthrough, Hand Tracking, ancres spatiales. |
| [`xaviercallens/Niemandsland`](https://github.com/xaviercallens/Niemandsland) | `DutchMaxwell/Niemandsland` | 9 | **MIT** | Table 3D fan-made compatible systèmes agnostiques (*OnePageRules*), solo IA / hot-seat / en ligne. |
| [`xaviercallens/MR-Godot-Template`](https://github.com/xaviercallens/MR-Godot-Template) | `afjk/MR-Godot-Template` | 1 | **MIT** | Gabarit **Réalité Mixte Godot 4** pour Quest 3 : bascule alpha-blend, squelette mains, panneaux `SubViewport`. |

## 2. Forks IA / Reinforcement Learning & MCTS (MIT / Apache-2.0)

| Fork / Source | Dépôt d'origine | Licence | Rôle dans `OpenGrimdark-XR` (`tools/rl_agent.py` & `web/play2d.html`) |
|---|---|---|---|
| [`xaviercallens/xgames`](https://github.com/xaviercallens/xgames) | Dépôt public Bomber Prout | Open | Architecture **`HybridAgent`** (vote pondéré adaptatif RL + Heuristique/MCTS), bootstrap heuristique & `BrowserModelLoader` (adaptation mobile/desktop). |
| [`xaviercallens/4Hammer`](https://github.com/xaviercallens/4Hammer) | `rl-language/4Hammer` | **MIT** | Modélisation d'actions légales de wargame & **`action_mask`** strict (aucune action illégale). |
| [`xaviercallens/PettingZoo`](https://github.com/xaviercallens/PettingZoo) | `Farama-Foundation/PettingZoo` | **MIT** | Interface multi-agents séquentielle **AEC** pour 2, 3 ou 4 factions (FFA et Co-op 2v2). |
| [`xaviercallens/TabletopGames`](https://github.com/xaviercallens/TabletopGames) | `GAIGResearch/TabletopGames` | **MIT** | Évaluation tactique **MCTS / Expectiminimax** sur espérance de dégâts Mathhammer et prise d'objectifs. |
| [`xaviercallens/reinforce-tactics`](https://github.com/xaviercallens/reinforce-tactics) | `kuds/reinforce-tactics` | **Apache-2.0** | *Reward shaping* tactique (objectifs, éliminations, couvert) et *self-play* CPU. |

## Pourquoi ces choix ?
- **Zéro risque de licence :** tous les forks sont sous **MIT** ou **Apache-2.0**, compatibles avec un projet public MIT.
- **Écosystème unifié Godot 4 + Web 2D :** fonctionne en 100 % CPU (`tools/rl_agent.py`) et s'exécute nativement hors ligne dans `web/play2d.html` sur mobile comme sur desktop.
- **Sécurité :** aucun dépôt suspect (`*-trainer-guide`, compilations sans licence ou dépôts sous DMCA) n'a été forké.
