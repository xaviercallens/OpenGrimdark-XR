#!/usr/bin/env python3
"""OpenGrimdark 40K — Calculateur Mathhammer (exact + Monte Carlo).

Bibliothèque standard Python uniquement (MIT). Aucune règle ni texte propriétaire inclus.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from dataclasses import dataclass, asdict


def wound_target(strength: int, toughness: int) -> int:
    """Seuil classique sur D6 pour blesser (Force vs Endurance)."""
    if strength >= 2 * toughness:
        return 2
    if strength > toughness:
        return 3
    if strength == toughness:
        return 4
    if 2 * strength <= toughness:
        return 6
    return 5


def d6_prob(target: int) -> float:
    """Probabilité de faire >= target sur 1D6 (1 compte toujours comme échec en hit/wound)."""
    if target <= 2:
        return 5.0 / 6.0
    if target > 6:
        return 0.0
    return (7 - target) / 6.0


def apply_reroll(p: float, reroll: str | None) -> float:
    """Applique une relance ('1' = relance des 1, 'all' = relance de tous les échecs)."""
    if reroll == "1":
        return p + (1.0 / 6.0) * p
    if reroll == "all":
        return p + (1.0 - p) * p
    return p


@dataclass(frozen=True)
class AttackProfile:
    attacks: int
    bs: int
    strength: int
    toughness: int
    ap: int = 0
    damage: int = 1
    save: int = 4
    invuln: int | None = None
    fnp: int | None = None
    target_wounds: int = 1
    reroll_hits: str | None = None
    reroll_wounds: str | None = None
    lethal_hits: bool = False
    sustained_hits: int = 0


def exact_summary(prof: AttackProfile) -> dict[str, float]:
    """Calcul analytique espéré (touches, blessures, échecs sauvegarde, dégâts, figurines tuées)."""
    p_hit_base = d6_prob(prof.bs)
    p_crit = 1.0 / 6.0
    # Probabilité d'une touche normale / critique (en tenant compte des relances)
    if prof.reroll_hits == "1":
        rr = 1.0 / 6.0
        p_hit = p_hit_base + rr * p_hit_base
        p_crit_eff = p_crit + rr * p_crit
    elif prof.reroll_hits == "all":
        rr = 1.0 - p_hit_base
        p_hit = p_hit_base + rr * p_hit_base
        p_crit_eff = p_crit + rr * p_crit
    else:
        p_hit = p_hit_base
        p_crit_eff = p_crit

    extra_hits_from_sustained = p_crit_eff * max(0, prof.sustained_hits)
    w_target = wound_target(prof.strength, prof.toughness)
    p_wound = apply_reroll(d6_prob(w_target), prof.reroll_wounds)

    if prof.lethal_hits:
        auto_wounds = p_crit_eff
        normal_hits = (p_hit - p_crit_eff) + extra_hits_from_sustained
    else:
        auto_wounds = 0.0
        normal_hits = p_hit + extra_hits_from_sustained

    p_wound_per_attack = auto_wounds + normal_hits * p_wound

    # Sauvegarde : AP négatif (ex: -2) aggrave la sauvegarde
    modified_save = prof.save - prof.ap if prof.ap < 0 else prof.save
    best_save = min(modified_save, prof.invuln) if prof.invuln is not None else modified_save
    p_save = d6_prob(best_save) if best_save <= 6 else 0.0
    p_unsaved = p_wound_per_attack * (1.0 - p_save)

    p_fnp_fail = (1.0 - d6_prob(prof.fnp)) if prof.fnp is not None else 1.0
    eff_damage_per_unsaved = prof.damage * p_fnp_fail

    exp_hits = prof.attacks * (p_hit + extra_hits_from_sustained)
    exp_wounds = prof.attacks * p_wound_per_attack
    exp_unsaved = prof.attacks * p_unsaved
    exp_damage = exp_unsaved * eff_damage_per_unsaved

    # Estimation simple des figurines tuées (sans débordement sur cible multi-PV)
    if prof.fnp is None:
        shots_to_kill = math.ceil(prof.target_wounds / max(1, prof.damage))
        eff_wounds_cap = prof.damage
    else:
        shots_to_kill = max(1.0, prof.target_wounds / max(1e-9, eff_damage_per_unsaved))
        eff_wounds_cap = eff_damage_per_unsaved
    exp_kills = exp_unsaved / shots_to_kill if shots_to_kill > 0 else 0.0

    return {
        "wound_target": float(w_target),
        "best_save": float(best_save),
        "p_hit_per_attack": round(p_hit + extra_hits_from_sustained, 5),
        "p_wound_per_attack": round(p_wound_per_attack, 5),
        "p_unsaved_per_attack": round(p_unsaved, 5),
        "expected_hits": round(exp_hits, 4),
        "expected_wounds": round(exp_wounds, 4),
        "expected_unsaved": round(exp_unsaved, 4),
        "expected_damage": round(exp_damage, 4),
        "expected_kills_approx": round(exp_kills, 4),
        "eff_damage_per_unsaved": round(eff_wounds_cap, 4),
    }


def monte_carlo(prof: AttackProfile, iterations: int = 10000, seed: int = 42) -> dict[str, float]:
    """Simulation Monte Carlo fidèle aux lancers de D6 et au non-débordement des dégâts."""
    rng = random.Random(seed)
    w_target = wound_target(prof.strength, prof.toughness)
    modified_save = prof.save - prof.ap if prof.ap < 0 else prof.save
    best_save = min(modified_save, prof.invuln) if prof.invuln is not None else modified_save

    total_kills = 0
    total_dmg = 0
    samples_dmg: list[int] = []

    for _ in range(iterations):
        auto_wounds = 0
        normal_hits = 0
        for _ in range(prof.attacks):
            r = rng.randint(1, 6)
            if r == 1 and prof.reroll_hits in ("1", "all"):
                r = rng.randint(1, 6)
            elif r < prof.bs and prof.reroll_hits == "all":
                r = rng.randint(1, 6)
            if r == 6:
                if prof.lethal_hits:
                    auto_wounds += 1
                else:
                    normal_hits += 1
                normal_hits += max(0, prof.sustained_hits)
            elif r >= prof.bs and r >= 2:
                normal_hits += 1

        wounds = auto_wounds
        for _ in range(normal_hits):
            r = rng.randint(1, 6)
            if r == 1 and prof.reroll_wounds in ("1", "all"):
                r = rng.randint(1, 6)
            elif r < w_target and prof.reroll_wounds == "all":
                r = rng.randint(1, 6)
            if r >= w_target and r >= 2:
                wounds += 1

        unsaved = 0
        for _ in range(wounds):
            if best_save > 6:
                unsaved += 1
            else:
                r = rng.randint(1, 6)
                if r < best_save or r == 1:
                    unsaved += 1

        dmg_done = 0
        kills = 0
        hp = prof.target_wounds
        for _ in range(unsaved):
            d = prof.damage
            if prof.fnp is not None:
                kept = 0
                for _ in range(d):
                    if rng.randint(1, 6) < prof.fnp:
                        kept += 1
                d = kept
            dmg_done += d
            hp -= d
            if hp <= 0:
                kills += 1
                hp = prof.target_wounds

        total_dmg += dmg_done
        total_kills += kills
        samples_dmg.append(dmg_done)

    samples_dmg.sort()
    return {
        "iterations": iterations,
        "mean_damage": round(total_dmg / iterations, 4),
        "mean_kills": round(total_kills / iterations, 4),
        "p50_damage": samples_dmg[iterations // 2],
        "p90_damage": samples_dmg[int(iterations * 0.9)],
        "p_at_least_1_kill": round(sum(1 for d in samples_dmg if d >= prof.target_wounds) / iterations, 4),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Calculateur Mathhammer OpenGrimdark (exact + Monte Carlo)")
    ap.add_argument("--attacks", type=int, default=10)
    ap.add_argument("--bs", type=int, default=3)
    ap.add_argument("--strength", type=int, default=4)
    ap.add_argument("--toughness", type=int, default=4)
    ap.add_argument("--ap", type=int, default=0, help="PA négative, ex: -1, -2")
    ap.add_argument("--damage", type=int, default=1)
    ap.add_argument("--save", type=int, default=4)
    ap.add_argument("--invuln", type=int, default=None)
    ap.add_argument("--fnp", type=int, default=None)
    ap.add_argument("--target-wounds", type=int, default=1)
    ap.add_argument("--reroll-hits", choices=["1", "all"], default=None)
    ap.add_argument("--reroll-wounds", choices=["1", "all"], default=None)
    ap.add_argument("--lethal-hits", action="store_true")
    ap.add_argument("--sustained-hits", type=int, default=0)
    ap.add_argument("--mc", type=int, default=0, help="Nombre d'itérations Monte Carlo (0 = exact seul)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    prof = AttackProfile(
        attacks=args.attacks,
        bs=args.bs,
        strength=args.strength,
        toughness=args.toughness,
        ap=args.ap,
        damage=args.damage,
        save=args.save,
        invuln=args.invuln,
        fnp=args.fnp,
        target_wounds=args.target_wounds,
        reroll_hits=args.reroll_hits,
        reroll_wounds=args.reroll_wounds,
        lethal_hits=args.lethal_hits,
        sustained_hits=args.sustained_hits,
    )
    out = {"profile": asdict(prof), "exact": exact_summary(prof)}
    if args.mc > 0:
        out["monte_carlo"] = monte_carlo(prof, iterations=args.mc, seed=args.seed)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
