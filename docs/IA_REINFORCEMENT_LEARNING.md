# Intelligence Artificielle & Reinforcement Learning — OpenGrimdark-XR

Ce module combine votre projet open source de Reinforcement Learning **Bomber Prout** ([`xaviercallens/xgames`](https://github.com/xaviercallens/xgames)) avec les meilleurs frameworks IA wargame/tabletop forkés sous licences permissives (**MIT / Apache-2.0**).

## 1. Sources réutilisées & forks créés

| Dépôt / Fork | Licence | Apport direct dans `OpenGrimdark-XR` |
|---|---|---|
| [`xaviercallens/xgames`](https://github.com/xaviercallens/xgames) *(Bomber Prout RL)* | Projet propriétaire public de l'auteur | Architecture **`HybridAgent`** (vote pondéré adaptatif RL + Heuristique/MCTS), **bootstrap heuristique** (`bootstrap_ppo_training.py`) et **adaptation mobile/desktop** (`BrowserModelLoader`). |
| [`xaviercallens/4Hammer`](https://github.com/xaviercallens/4Hammer) *(fork `rl-language/4Hammer`)* | **MIT** | Énumération d'actions légales et masquage strict (`action_mask`) adapté aux phases d'escarmouche type 40K. |
| [`xaviercallens/PettingZoo`](https://github.com/xaviercallens/PettingZoo) *(fork `Farama-Foundation/PettingZoo`)* | **MIT** | Interface multi-agents AEC (`reset` / `observe` / `step` / `agents`) gérant **2, 3 et 4 joueurs** ainsi que le **Co-op 2v2**. |
| [`xaviercallens/TabletopGames`](https://github.com/xaviercallens/TabletopGames) *(fork `GAIGResearch/TabletopGames`)* | **MIT** | Évaluation tactique **MCTS / Expectiminimax** sur espérance Mathhammer exacte. |
| [`xaviercallens/reinforce-tactics`](https://github.com/xaviercallens/reinforce-tactics) *(fork `kuds/reinforce-tactics`)* | **Apache-2.0** | Reward shaping tour par tour (contrôle d'objectifs, focus d'élimination, conservation du couvert). |

## 2. Comment fonctionne l'IA dans `tools/rl_agent.py` et `web/play2d.html`

1. **5 macro-actions masquées (`action_mask`) :** `ADVANCE_OBJ`, `ADVANCE_FLANK`, `SHOOT_BEST`, `MELEE_BEST`, `GUARD_OVERWATCH`.
2. **10 caractéristiques tactiques normalisées :** santé (`hp_ratio`), couvert, distance objectif, distance ennemi, LoS tir disponible, espérance de dégâts normalisée, contact mêlée, retard de PV, avancement du tour.
3. **Entraînement CPU self-play (REINFORCE + warm-start heuristique) :**
   ```powershell
   python tools/rl_agent.py --episodes 180 --out data/rl_policy_forge_rouge.json
   python tools/test_rl_agent.py
   ```
4. **Exécution temps réel sur mobile & navigateur (`web/play2d.html`) :**
   - **3 cerveaux IA sélectionnables :** `RL Bomber-Prout + MCTS (Adaptatif)`, `MCTS Tactique` et `Heuristique`.
   - **Poids adaptatifs en direct** (exactement comme `HybridAgent._update_adaptive_weights()` de `xgames`) : le mélange RL / MCTS s'ajuste automatiquement pendant la partie selon les dégâts/captures réussis.
   - **Modes de jeu complets (2 à 4 joueurs) :** `1H vs 1 IA`, `2H`, `1H vs 2 IA`, `2H vs 1 IA`, `3H`, `1H vs 3 IA`, `2H vs 2 IA` (chacun pour soi), **`2H Alliés vs 2 IA` (Co-op 2v2)**, `4H`, plus bascule individuelle Humain/IA et Alliance par camp.
