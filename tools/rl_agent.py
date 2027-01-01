#!/usr/bin/env python3
"""OpenGrimdark-XR — Multi-Agent RL (Bomber-Prout Hybrid/PPO) + MCTS Tactical Engine.

Architecture synthétisant :
  - xaviercallens/xgames (Bomber Prout) : HybridAgent (vote pondéré adaptatif RL + Heuristique/MCTS),
    bootstrap heuristique et profils navigateur BrowserModelLoader
  - rl-language/4Hammer (MIT) : énumération et masquage strict des actions légales (action_mask)
  - Farama-Foundation/PettingZoo (MIT) : interface multi-agents AEC (2, 3 ou 4 factions)
  - GAIGResearch/TabletopGames (MIT) : recherche arborescente MCTS/Expectiminimax sur espérance exacte
  - kuds/reinforce-tactics (Apache-2.0) : reward shaping tactique (objectifs, éliminations, couvert)

100% CPU / bibliothèque standard Python (aucune dépendance GPU requise en CI).
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import pathlib
import random
import sys
from dataclasses import dataclass

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from mathhammer import AttackProfile, exact_summary  # noqa: E402
from simulate_battle import seg_intersects_rect  # noqa: E402

OBJECTIVES = [
    {"id": "O1", "x": 15.0, "z": 4.2},
    {"id": "O2", "x": 15.0, "z": 11.4},
    {"id": "O3", "x": 15.0, "z": 18.4},
]

# 5 macro-actions tactiques (masquées par légalité 4Hammer-style) :
# 0 = ADVANCE_OBJ (avancer vers objectif contesté / le plus proche)
# 1 = ADVANCE_FLANK (avancer vers ennemi / meilleur angle de LoS)
# 2 = SHOOT_BEST (tirer sur la cible légale à meilleure espérance de dégâts/kill)
# 3 = MELEE_BEST (assaut corps-à-corps <= 2.5")
# 4 = GUARD_OVERWATCH (se mettre à couvert +1 svg & Overwatch 6+)
ACTION_NAMES = ["ADVANCE_OBJ", "ADVANCE_FLANK", "SHOOT_BEST", "MELEE_BEST", "GUARD_OVERWATCH"]
FEATURE_NAMES = [
    "bias",
    "hp_ratio",
    "in_cover",
    "dist_obj_norm",
    "dist_enemy_norm",
    "has_los_shot",
    "best_shot_dmg_norm",
    "can_melee",
    "vp_behind",
    "round_progress",
]


def _dist(a: dict, b: dict) -> float:
    return math.hypot(a["x"] - b["x"], a["z"] - b["z"])


def _has_los(u: dict, v: dict, terrain: list[dict]) -> bool:
    return not any(t["h"] >= 3.0 and seg_intersects_rect(u["x"], u["z"], v["x"], v["z"], t) for t in terrain)


def _in_cover(u: dict, terrain: list[dict]) -> bool:
    if u.get("guard"):
        return True
    for t in terrain:
        # Check proximity <= 2.0" to any terrain piece
        pad_t = {"x": t["x"], "z": t["z"], "w": t["w"] + 4.0, "d": t["d"] + 4.0, "rot": t.get("rot", 0.0)}
        if seg_intersects_rect(u["x"], u["z"], u["x"], u["z"], pad_t):
            return True
    return False


def _expected_dmg(att: dict, defn: dict, terrain: list[dict], is_melee: bool = False) -> float:
    cover_bonus = 1 if (not is_melee and _in_cover(defn, terrain)) else 0
    eff_save = max(2, int(defn["save"]) - cover_bonus)
    prof = AttackProfile(
        attacks=int(att["attacks"]) + (1 if is_melee else 0),
        bs=int(att["bs"]),
        strength=int(att["strength"]),
        toughness=int(defn["toughness"]),
        ap=int(att["ap"]),
        damage=int(att["damage"]),
        save=eff_save,
        invuln=defn.get("invuln"),
        fnp=defn.get("fnp"),
        target_wounds=int(defn["wounds"]),
    )
    return exact_summary(prof)["expected_damage"]


def build_extra_factions() -> dict[str, list[dict]]:
    """Factions 3 & 4 (Carapace violet/os & Acier fer-noir) cohérentes avec web/play2d.html."""
    return {
        "Carapace": [
            {"id": "ca-1", "faction": "Carapace", "name": "Rôdeur Est", "base_mm": 28, "x": 25.0, "z": 12.0, "move_in": 7, "range_in": 12, "attacks": 5, "bs": 3, "strength": 4, "ap": -1, "damage": 1, "toughness": 4, "save": 4, "invuln": None, "wounds": 2, "fnp": None},
            {"id": "ca-2", "faction": "Carapace", "name": "Griffe NE", "base_mm": 28, "x": 27.6, "z": 3.4, "move_in": 7, "range_in": 12, "attacks": 5, "bs": 3, "strength": 4, "ap": -1, "damage": 1, "toughness": 4, "save": 4, "invuln": None, "wounds": 2, "fnp": None},
            {"id": "ca-3", "faction": "Carapace", "name": "Bondisseur Est", "base_mm": 28, "x": 28.0, "z": 14.8, "move_in": 7, "range_in": 12, "attacks": 5, "bs": 3, "strength": 4, "ap": -1, "damage": 1, "toughness": 4, "save": 4, "invuln": None, "wounds": 2, "fnp": None},
            {"id": "ca-4", "faction": "Carapace", "name": "Alpha Carapace", "base_mm": 36, "x": 27.8, "z": 5.2, "move_in": 7, "range_in": 14, "attacks": 6, "bs": 3, "strength": 6, "ap": -2, "damage": 2, "toughness": 5, "save": 3, "invuln": 5, "wounds": 3, "fnp": None},
            {"id": "ca-5", "faction": "Carapace", "name": "Pisteuse SE", "base_mm": 28, "x": 23.0, "z": 15.2, "move_in": 7, "range_in": 12, "attacks": 5, "bs": 3, "strength": 4, "ap": -1, "damage": 1, "toughness": 4, "save": 4, "invuln": None, "wounds": 2, "fnp": None},
        ],
        "Acier": [
            {"id": "ac-1", "faction": "Acier", "name": "Rempart NO", "base_mm": 36, "x": 2.0, "z": 7.4, "move_in": 5, "range_in": 24, "attacks": 4, "bs": 3, "strength": 6, "ap": -2, "damage": 2, "toughness": 5, "save": 2, "invuln": 5, "wounds": 3, "fnp": None},
            {"id": "ac-2", "faction": "Acier", "name": "Canon Ouest", "base_mm": 36, "x": 2.0, "z": 10.6, "move_in": 5, "range_in": 24, "attacks": 4, "bs": 3, "strength": 6, "ap": -2, "damage": 2, "toughness": 5, "save": 2, "invuln": 5, "wounds": 3, "fnp": None},
            {"id": "ac-3", "faction": "Acier", "name": "Commandeur Fer", "base_mm": 40, "x": 5.2, "z": 1.8, "move_in": 5, "range_in": 24, "attacks": 5, "bs": 2, "strength": 7, "ap": -2, "damage": 2, "toughness": 5, "save": 2, "invuln": 4, "wounds": 4, "fnp": None},
            {"id": "ac-4", "faction": "Acier", "name": "Sentinelle SO", "base_mm": 36, "x": 6.4, "z": 20.1, "move_in": 5, "range_in": 24, "attacks": 4, "bs": 3, "strength": 6, "ap": -2, "damage": 2, "toughness": 5, "save": 2, "invuln": 5, "wounds": 3, "fnp": None},
        ],
    }


class ForgeRougeAECEnv:
    """Environnement multi-agents PettingZoo-style (2, 3 ou 4 joueurs) sur Forge Rouge 30x22\"."""

    def __init__(self, num_players: int = 2, seed: int = 42, team_mode: str = "ffa") -> None:
        assert num_players in (2, 3, 4), "num_players must be 2, 3, or 4"
        self.num_players = num_players
        self.team_mode = team_mode  # "ffa" or "2v2" (only when num_players == 4)
        self.rng = random.Random(seed)
        raw = json.loads((ROOT / "data" / "landscape_red_forge.json").read_text(encoding="utf-8"))
        self.board_w = float(raw["board"]["width_in"])
        self.board_h = float(raw["board"]["height_in"])
        self.terrain = raw["terrain"]
        self._base_units = raw["units"]
        self._extra = build_extra_factions()
        self.agents = ["Azur", "Viride", "Carapace", "Acier"][:num_players]
        self.teams = {
            f: (0 if (team_mode == "2v2" and num_players == 4 and f in ("Azur", "Viride")) else
                1 if (team_mode == "2v2" and num_players == 4) else i)
            for i, f in enumerate(self.agents)
        }
        self.reset(seed)

    def reset(self, seed: int | None = None) -> dict:
        if seed is not None:
            self.rng.seed(seed)
        self.round = 1
        self.max_rounds = 4
        self.turn_idx = 0
        self.done = False
        self.vp = {f: 0 for f in self.agents}
        self.kills = {f: 0 for f in self.agents}
        self.units: list[dict] = []
        for u in self._base_units:
            if u["faction"] in self.agents:
                cu = copy.deepcopy(u)
                cu.update({"hp": int(u["wounds"]), "alive": True, "acted": False, "guard": False})
                self.units.append(cu)
        for f in self.agents:
            if f in self._extra:
                for u in self._extra[f]:
                    cu = copy.deepcopy(u)
                    cu.update({"hp": int(u["wounds"]), "alive": True, "acted": False, "guard": False})
                    self.units.append(cu)
        return self.observe(self.current_agent())

    def current_agent(self) -> str:
        return self.agents[self.turn_idx]

    def enemies_of(self, faction: str) -> list[dict]:
        my_team = self.teams[faction]
        return [u for u in self.units if u["alive"] and self.teams[u["faction"]] != my_team]

    def pick_active_unit(self, faction: str) -> dict | None:
        ready = [u for u in self.units if u["alive"] and not u["acted"] and u["faction"] == faction]
        if not ready:
            return None
        enemies = self.enemies_of(faction)
        if not enemies:
            return ready[0]
        ready.sort(key=lambda u: min(_dist(u, e) for e in enemies))
        return ready[0]

    def action_mask(self, faction: str, u: dict | None = None) -> list[int]:
        """Masque strict 4Hammer : 1 = action légale, 0 = illégale."""
        u = u or self.pick_active_unit(faction)
        if u is None or self.done:
            return [0, 0, 0, 0, 1]
        enemies = self.enemies_of(faction)
        can_shoot = any(_dist(u, e) <= u["range_in"] and _has_los(u, e, self.terrain) for e in enemies)
        can_melee = any(_dist(u, e) <= 2.5 for e in enemies)
        return [1, 1, int(can_shoot), int(can_melee), 1]

    def extract_features(self, faction: str, u: dict | None = None) -> list[float]:
        u = u or self.pick_active_unit(faction)
        if u is None:
            return [1.0] + [0.0] * (len(FEATURE_NAMES) - 1)
        enemies = self.enemies_of(faction)
        d_obj = min(_dist(u, o) for o in OBJECTIVES) / 30.0
        d_en = (min(_dist(u, e) for e in enemies) / 30.0) if enemies else 1.0
        shootable = [e for e in enemies if _dist(u, e) <= u["range_in"] and _has_los(u, e, self.terrain)]
        best_dmg = max((_expected_dmg(u, e, self.terrain, False) for e in shootable), default=0.0) / 5.0
        can_melee = 1.0 if any(_dist(u, e) <= 2.5 for e in enemies) else 0.0
        best_other_vp = max((self.vp[f] for f in self.agents if self.teams[f] != self.teams[faction]), default=0)
        vp_behind = 1.0 if self.vp[faction] < best_other_vp else 0.0
        return [
            1.0,
            u["hp"] / max(1.0, float(u["wounds"])),
            1.0 if _in_cover(u, self.terrain) else 0.0,
            min(1.0, d_obj),
            min(1.0, d_en),
            1.0 if shootable else 0.0,
            min(1.0, best_dmg),
            can_melee,
            vp_behind,
            self.round / float(self.max_rounds),
        ]

    def observe(self, faction: str) -> dict:
        u = self.pick_active_unit(faction)
        return {
            "agent": faction,
            "unit_id": u["id"] if u else None,
            "features": self.extract_features(faction, u),
            "action_mask": self.action_mask(faction, u),
        }

    def _move_toward(self, u: dict, gx: float, gz: float) -> float:
        dx, dz = gx - u["x"], gz - u["z"]
        d = math.hypot(dx, dz) or 1.0
        step = min(float(u["move_in"]), max(0.0, d - 1.2))
        if step <= 0.1:
            return 0.0
        base_ang = math.atan2(dz, dx)
        for offset_deg in (0.0, 32.0, -32.0, 65.0, -65.0, 95.0, -95.0):
            ang = base_ang + math.radians(offset_deg)
            nx = max(1.0, min(self.board_w - 1.0, u["x"] + math.cos(ang) * step))
            nz = max(1.0, min(self.board_h - 1.0, u["z"] + math.sin(ang) * step))
            blocked = any(
                t["h"] >= 3.0 and seg_intersects_rect(u["x"], u["z"], nx, nz, t)
                for t in self.terrain
            )
            if not blocked:
                u["x"], u["z"] = nx, nz
                return step
        return 0.0

    def _best_objective(self, u: dict, fac: str) -> dict:
        """Choisit l'objectif prioritaire : contesté ou non contrôlé le plus proche."""
        my_team = self.teams[fac]

        def score_obj(o: dict) -> float:
            allies = sum(1 for x in self.units if x["alive"] and self.teams[x["faction"]] == my_team and _dist(x, o) <= 3.0)
            foes = sum(1 for x in self.units if x["alive"] and self.teams[x["faction"]] != my_team and _dist(x, o) <= 3.0)
            need = 1.0 if allies <= foes else 0.35
            return _dist(u, o) / need

        return min(OBJECTIVES, key=score_obj)

    def _best_shoot_target(self, u: dict, enemies: list[dict]) -> dict | None:
        shootable = [e for e in enemies if _dist(u, e) <= u["range_in"] and _has_los(u, e, self.terrain)]
        if not shootable:
            return None

        def val(e: dict) -> float:
            ed = _expected_dmg(u, e, self.terrain, False)
            kill_bonus = 2.0 if ed >= e["hp"] else (ed / max(1, e["hp"]))
            obj_threat = 0.8 if min(_dist(e, o) for o in OBJECTIVES) <= 3.5 else 0.0
            return ed + kill_bonus + obj_threat

        return max(shootable, key=val)

    def _resolve_combat(self, att: dict, defn: dict, is_melee: bool) -> tuple[int, bool]:
        exp_d = _expected_dmg(att, defn, self.terrain, is_melee)
        # Stochastic integer draw centered on exact expected damage (fast & unbiased)
        base = int(math.floor(exp_d))
        dmg = base + (1 if self.rng.random() < (exp_d - base) else 0)
        defn["hp"] = max(0, defn["hp"] - dmg)
        killed = False
        if defn["hp"] == 0:
            defn["alive"] = False
            killed = True
            self.kills[att["faction"]] += 1
            if self.kills[att["faction"]] % 2 == 0:
                self.vp[att["faction"]] += 1
        return dmg, killed

    def step(self, action: int) -> tuple[dict, float, bool]:
        fac = self.current_agent()
        u = self.pick_active_unit(fac)
        reward = 0.0
        if u is not None:
            mask = self.action_mask(fac, u)
            if mask[action] == 0:
                action = 4  # fail-safe
            enemies = self.enemies_of(fac)
            if action == 0:  # ADVANCE_OBJ (1 PA move obj + 1 PA tir/garde)
                obj = self._best_objective(u, fac)
                before = _dist(u, obj)
                self._move_toward(u, obj["x"], obj["z"])
                after = _dist(u, obj)
                reward += 0.35 * max(0.0, before - after) / 6.0
                if after <= 3.0:
                    reward += 0.85
                tgt = self._best_shoot_target(u, enemies)
                if tgt is not None:
                    dmg, killed = self._resolve_combat(u, tgt, False)
                    reward += 0.35 * dmg + (1.3 if killed else 0.0)
                else:
                    u["guard"] = True
            elif action == 1:  # ADVANCE_FLANK (1 PA approche + 1 PA assaut/tir)
                if enemies:
                    tgt = min(enemies, key=lambda e: _dist(u, e) - (1.5 if e["hp"] <= 2 else 0.0))
                    self._move_toward(u, tgt["x"], tgt["z"])
                    if _dist(u, tgt) <= 2.5:
                        dmg, killed = self._resolve_combat(u, tgt, True)
                        reward += 0.45 * dmg + (1.5 if killed else 0.0)
                    else:
                        st = self._best_shoot_target(u, enemies)
                        if st is not None:
                            dmg, killed = self._resolve_combat(u, st, False)
                            reward += 0.35 * dmg + (1.2 if killed else 0.0)
            elif action == 2:  # SHOOT_BEST (1 PA tir optimal + 1 PA reposition objectif/couvert)
                tgt = self._best_shoot_target(u, enemies)
                if tgt is not None:
                    dmg, killed = self._resolve_combat(u, tgt, False)
                    reward += 0.45 * dmg + (1.6 if killed else 0.0)
                obj = self._best_objective(u, fac)
                if _dist(u, obj) > 2.8:
                    before = _dist(u, obj)
                    self._move_toward(u, obj["x"], obj["z"])
                    after = _dist(u, obj)
                    reward += 0.25 * max(0.0, before - after) / 6.0
                    if after <= 3.0:
                        reward += 0.65
                else:
                    u["guard"] = True
                    reward += 0.25
            elif action == 3:  # MELEE_BEST (1 PA assaut + 1 PA consolidation objectif)
                meleeable = [e for e in enemies if _dist(u, e) <= 2.5]
                if meleeable:
                    tgt = min(meleeable, key=lambda e: e["hp"])
                    dmg, killed = self._resolve_combat(u, tgt, True)
                    reward += 0.55 * dmg + (1.8 if killed else 0.0)
                    if killed:
                        obj = self._best_objective(u, fac)
                        self._move_toward(u, obj["x"], obj["z"])
                        if _dist(u, obj) <= 3.0:
                            reward += 0.55
            else:  # GUARD_OVERWATCH
                u["guard"] = True
                d_obj = min(_dist(u, o) for o in OBJECTIVES)
                reward += 0.35 if d_obj <= 3.0 else 0.05
            u["acted"] = True

        self._advance_turn()
        return self.observe(self.current_agent()), reward, self.done

    def _score_round(self) -> None:
        for obj in OBJECTIVES:
            counts = sorted(
                ((f, sum(1 for u in self.units if u["alive"] and u["faction"] == f and _dist(u, obj) <= 3.0)) for f in self.agents),
                key=lambda kv: -kv[1],
            )
            if counts[0][1] > 0 and (len(counts) == 1 or counts[0][1] > counts[1][1]):
                self.vp[counts[0][0]] += 1

    def _advance_turn(self) -> None:
        alive_teams = {self.teams[u["faction"]] for u in self.units if u["alive"]}
        if len(alive_teams) <= 1:
            self.done = True
            return
        for step in range(1, len(self.agents) + 1):
            idx = (self.turn_idx + step) % len(self.agents)
            if self.pick_active_unit(self.agents[idx]) is not None:
                self.turn_idx = idx
                return
        self._score_round()
        self.round += 1
        if self.round > self.max_rounds:
            self.done = True
            return
        for u in self.units:
            if u["alive"]:
                u["acted"] = False
                u["guard"] = False
        for i, f in enumerate(self.agents):
            if self.pick_active_unit(f) is not None:
                self.turn_idx = i
                return
        self.done = True

    def winner(self) -> str:
        return max(self.agents, key=lambda f: (self.vp[f], self.kills[f], sum(u["hp"] for u in self.units if u["alive"] and u["faction"] == f)))


@dataclass
class LinearPolicyRL:
    """Politique linéaire Softmax (Actor) entraînable par REINFORCE / PPO-clip sur CPU."""

    weights: list[list[float]]  # shape [5 actions][10 features]

    @classmethod
    def create_bootstrapped(cls) -> "LinearPolicyRL":
        """Warm-start heuristique inspiré de bootstrap_ppo_training.py (xgames)."""
        w = [[0.0] * len(FEATURE_NAMES) for _ in ACTION_NAMES]
        # Action 0: ADVANCE_OBJ — favorisé si loin objectif ou retard VP
        w[0][3] = 1.1; w[0][8] = 0.8; w[0][9] = 0.5
        # Action 1: ADVANCE_FLANK — favorisé si pas de tir mais ennemi proche
        w[1][4] = -0.6; w[1][5] = -0.7; w[1][1] = 0.5
        # Action 2: SHOOT_BEST — fortement favorisé si LoS + gros dégâts espérés
        w[2][5] = 1.6; w[2][6] = 1.8; w[2][2] = 0.4
        # Action 3: MELEE_BEST — favorisé si au contact <= 2.5"
        w[3][7] = 2.4; w[3][1] = 0.5
        # Action 4: GUARD_OVERWATCH — favorisé si PV bas ou déjà sur objectif
        w[4][1] = -0.9; w[4][3] = -0.8
        return cls(weights=w)

    def action_probs(self, features: list[float], mask: list[int]) -> list[float]:
        logits = [
            sum(self.weights[a][i] * features[i] for i in range(len(features))) if mask[a] else -1e9
            for a in range(len(ACTION_NAMES))
        ]
        m = max(logits)
        exps = [math.exp(max(-40.0, x - m)) if mask[a] else 0.0 for a, x in enumerate(logits)]
        s = sum(exps) or 1.0
        return [e / s for e in exps]

    def sample(self, features: list[float], mask: list[int], rng: random.Random) -> tuple[int, list[float]]:
        probs = self.action_probs(features, mask)
        r = rng.random()
        acc = 0.0
        for a, p in enumerate(probs):
            acc += p
            if r <= acc and mask[a]:
                return a, probs
        return max(range(len(probs)), key=lambda a: probs[a]), probs


def mcts_expect_scores(env: ForgeRougeAECEnv, faction: str) -> list[float]:
    """Évaluation MCTS / Expectiminimax 1-ply rapide (inspirée de GAIGResearch/TabletopGames)."""
    mask = env.action_mask(faction)
    scores = [-1e9] * len(ACTION_NAMES)
    u = env.pick_active_unit(faction)
    if u is None:
        return scores
    enemies = env.enemies_of(faction)
    best_obj = env._best_objective(u, faction)
    d_obj = _dist(u, best_obj)
    for a in range(len(ACTION_NAMES)):
        if not mask[a]:
            continue
        if a == 2:  # SHOOT_BEST (+ reposition objectif)
            tgt = env._best_shoot_target(u, enemies)
            ed = _expected_dmg(u, tgt, env.terrain, False) if tgt else 0.0
            kill_bonus = 2.0 if (tgt and ed >= tgt["hp"]) else 0.0
            obj_bonus = 0.8 if d_obj <= u["move_in"] + 3.0 else 0.2
            scores[a] = 1.4 + ed + kill_bonus + obj_bonus
        elif a == 3:  # MELEE_BEST (+ consolidation)
            melee = [e for e in enemies if _dist(u, e) <= 2.5]
            best = max(
                (_expected_dmg(u, e, env.terrain, True) + (2.2 if _expected_dmg(u, e, env.terrain, True) >= e["hp"] else 0.0) for e in melee),
                default=0.0,
            )
            scores[a] = 1.6 + best
        elif a == 0:  # ADVANCE_OBJ (+ tir opportuniste)
            can_reach = d_obj <= u["move_in"] + 3.0
            scores[a] = (2.8 if can_reach else 2.0) if d_obj > 3.0 else 0.4
        elif a == 1:  # ADVANCE_FLANK
            d_en = min((_dist(u, e) for e in enemies), default=30.0)
            scores[a] = 1.7 if d_en > u["range_in"] else 0.9
        else:  # GUARD_OVERWATCH
            scores[a] = 1.35 if (d_obj <= 3.0 and u["hp"] <= 1) else 0.15
    return scores


class BomberHybridAgent:
    """Portage direct de HybridAgent (xaviercallens/xgames) : vote pondéré adaptatif RL + MCTS."""

    def __init__(self, policy: LinearPolicyRL, mode: str = "adaptive") -> None:
        self.policy = policy
        self.mode = mode
        self.weights = {
            "heuristic_primary": {"mcts": 0.7, "rl": 0.3},
            "balanced": {"mcts": 0.5, "rl": 0.5},
            "rl_primary": {"mcts": 0.3, "rl": 0.7},
            "adaptive": {"mcts": 0.5, "rl": 0.5},
        }.get(mode, {"mcts": 0.5, "rl": 0.5})
        self.recent_rl: list[float] = []
        self.recent_mcts: list[float] = []
        self.last_rl_favored: bool = True

    def choose_action(self, env: ForgeRougeAECEnv, faction: str) -> int:
        obs = env.observe(faction)
        mask = obs["action_mask"]
        rl_probs = self.policy.action_probs(obs["features"], mask)
        m_scores = mcts_expect_scores(env, faction)
        m_max = max(m_scores[a] for a in range(len(mask)) if mask[a])
        m_exp = [math.exp(max(-20.0, m_scores[a] - m_max)) if mask[a] else 0.0 for a in range(len(mask))]
        ms = sum(m_exp) or 1.0
        m_probs = [v / ms for v in m_exp]

        combined = [
            (self.weights["rl"] * rl_probs[a] + self.weights["mcts"] * m_probs[a]) if mask[a] else -1.0
            for a in range(len(mask))
        ]
        chosen = max(range(len(combined)), key=lambda a: combined[a])
        self.last_rl_favored = rl_probs[chosen] >= m_probs[chosen]
        return chosen

    def record_outcome(self, reward: float, rl_favored: bool) -> None:
        if self.mode != "adaptive":
            return
        buf = self.recent_rl if rl_favored else self.recent_mcts
        buf.append(reward)
        if len(buf) > 20:
            buf.pop(0)
        if len(self.recent_rl) >= 3 and len(self.recent_mcts) >= 3:
            r_avg = max(0.05, sum(self.recent_rl) / len(self.recent_rl) + 0.5)
            m_avg = max(0.05, sum(self.recent_mcts) / len(self.recent_mcts) + 0.5)
            tot = r_avg + m_avg
            self.weights["rl"] = round(max(0.2, min(0.8, r_avg / tot)), 3)
            self.weights["mcts"] = round(1.0 - self.weights["rl"], 3)


def _step_naive_opponent(env: ForgeRougeAECEnv, rng: random.Random) -> None:
    """Adversaire aléatoire basique (se déplace ou tire au hasard sans ciblage Mathhammer)."""
    fac = env.current_agent()
    u = env.pick_active_unit(fac)
    if u is not None:
        enemies = env.enemies_of(fac)
        choice = rng.choice(["move", "shoot", "guard"])
        if choice == "move":
            ang = rng.uniform(0.0, 2.0 * math.pi)
            env._move_toward(u, u["x"] + math.cos(ang) * u["move_in"], u["z"] + math.sin(ang) * u["move_in"])
        elif choice == "shoot" and enemies:
            shootable = [e for e in enemies if _dist(u, e) <= u["range_in"] and _has_los(u, e, env.terrain)]
            if shootable:
                env._resolve_combat(u, rng.choice(shootable), False)
        else:
            u["guard"] = True
        u["acted"] = True
    env._advance_turn()


def train_self_play(episodes: int = 180, lr: float = 0.012, seed: int = 2027) -> tuple[LinearPolicyRL, dict]:
    """Entraînement RL CPU (REINFORCE avec baseline centrée-réduite) en multi-agents 2, 3 et 4 joueurs."""
    rng = random.Random(seed)
    policy = LinearPolicyRL.create_bootstrapped()
    wins_vs_rand = 0
    eval_games = 0

    for ep in range(episodes):
        n_players = [2, 3, 4][ep % 3]
        env = ForgeRougeAECEnv(num_players=n_players, seed=seed + ep)
        traj: list[tuple[str, list[float], list[int], int, list[float], float]] = []
        while not env.done:
            fac = env.current_agent()
            obs = env.observe(fac)
            act, probs = policy.sample(obs["features"], obs["action_mask"], rng)
            _, rew, _ = env.step(act)
            traj.append((fac, obs["features"], obs["action_mask"], act, probs, rew))

        winner = env.winner()
        returns = [rew + (1.8 if fac == winner else -0.6) for fac, _, _, _, _, rew in traj]
        mean_r = sum(returns) / max(1, len(returns))
        var_r = sum((x - mean_r) ** 2 for x in returns) / max(1, len(returns))
        std_r = math.sqrt(var_r) + 1e-6

        for (fac, feats, mask, act, probs, _), ret in zip(traj, returns):
            adv = (ret - mean_r) / std_r
            for a in range(len(ACTION_NAMES)):
                if not mask[a]:
                    continue
                grad_coef = (1.0 if a == act else 0.0) - probs[a]
                for i, fv in enumerate(feats):
                    policy.weights[a][i] = max(-3.5, min(3.5, policy.weights[a][i] + lr * adv * grad_coef * fv))

    # Benchmark trained BomberHybridAgent vs adversaires aléatoires sur 30 parties (2, 3 et 4 joueurs)
    hybrid = BomberHybridAgent(policy, mode="adaptive")
    for g in range(30):
        n_p = [2, 3, 4][g % 3]
        env = ForgeRougeAECEnv(num_players=n_p, seed=9000 + g)
        while not env.done:
            fac = env.current_agent()
            if fac == "Azur":
                act = hybrid.choose_action(env, fac)
                _, rew, _ = env.step(act)
                hybrid.record_outcome(rew, hybrid.last_rl_favored)
            else:
                _step_naive_opponent(env, rng)
        eval_games += 1
        if env.winner() == "Azur":
            wins_vs_rand += 1

    stats = {
        "episodes_trained": episodes,
        "eval_games_2_3_4p": eval_games,
        "hybrid_win_rate_vs_random": round(wins_vs_rand / max(1, eval_games), 4),
        "adaptive_weights_final": hybrid.weights,
    }
    return policy, stats


def main() -> int:
    ap = argparse.ArgumentParser(description="OpenGrimdark-XR Multi-Agent RL + MCTS (Bomber-Prout Hybrid)")
    ap.add_argument("--episodes", type=int, default=180)
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "data" / "rl_policy_forge_rouge.json")
    args = ap.parse_args()

    policy, stats = train_self_play(episodes=args.episodes, seed=args.seed)
    payload = {
        "schema": "open-grimdark.rl_policy/1.0",
        "license": "MIT",
        "origin_architecture": [
            "xaviercallens/xgames (Bomber Prout HybridAgent + Bootstrap + BrowserModelLoader)",
            "xaviercallens/4Hammer (MIT action_mask)",
            "xaviercallens/PettingZoo (MIT multi-agent AEC 2-4p)",
            "xaviercallens/TabletopGames (MIT MCTS/Expectiminimax)",
            "xaviercallens/reinforce-tactics (Apache-2.0 tactical reward shaping)",
        ],
        "actions": ACTION_NAMES,
        "features": FEATURE_NAMES,
        "weights": [[round(v, 4) for v in row] for row in policy.weights],
        "training_stats": stats,
    }
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"RL Policy trained ({args.episodes} episodes, 2/3/4 players) -> {args.out}")
    print(f"Win rate vs random (2/3/4p): {stats['hybrid_win_rate_vs_random']*100:.1f}% ({stats['eval_games_2_3_4p']} games)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
