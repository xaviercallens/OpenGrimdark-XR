#!/usr/bin/env python3
"""OpenGrimdark-XR — Simulation locale complète (matrice de combat, LoS, portées & duels Monte Carlo).

Bibliothèque standard Python uniquement (MIT).
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from mathhammer import AttackProfile, exact_summary, monte_carlo  # noqa: E402


def seg_intersects_rect(ax: float, az: float, bx: float, bz: float, t: dict) -> bool:
    """Liang-Barsky dans le repère local pivoté du décor (identique à tabletop_xr.gd et web/index.html)."""
    rot = -float(t.get("rot", 0.0))
    cr, sr = math.cos(rot), math.sin(rot)
    tx, tz = float(t["x"]), float(t["z"])
    x0 = (ax - tx) * cr - (az - tz) * sr
    y0 = (ax - tx) * sr + (az - tz) * cr
    x1 = (bx - tx) * cr - (bz - tz) * sr
    y1 = (bx - tx) * sr + (bz - tz) * cr
    hx, hy = float(t.get("w", 2.0)) * 0.5, float(t.get("d", 2.0)) * 0.5
    t0, t1 = 0.0, 1.0
    dx, dy = x1 - x0, y1 - y0
    for p, q in ((-dx, x0 + hx), (dx, hx - x0), (-dy, y0 + hy), (dy, hy - y0)):
        if abs(p) < 1e-9:
            if q < 0.0:
                return False
        else:
            r = q / p
            if p < 0.0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 <= t1


def los_blockers(u: dict, v: dict, terrain: list[dict]) -> list[str]:
    return [
        t["id"]
        for t in terrain
        if float(t.get("h", 0.0)) >= 3.0 and seg_intersects_rect(u["x"], u["z"], v["x"], v["z"], t)
    ]


def profile_for(att: dict, defn: dict) -> AttackProfile:
    return AttackProfile(
        attacks=int(att["attacks"]),
        bs=int(att["bs"]),
        strength=int(att["strength"]),
        toughness=int(defn["toughness"]),
        ap=int(att["ap"]),
        damage=int(att["damage"]),
        save=int(defn["save"]),
        invuln=defn.get("invuln"),
        fnp=defn.get("fnp"),
        target_wounds=int(defn["wounds"]),
    )


def simulate_army_pair(army_path: pathlib.Path, mc_iters: int = 20000) -> dict:
    data = json.loads(army_path.read_text(encoding="utf-8"))
    units = data["units"]
    terrain = data["terrain"]
    results = []
    max_mc_err = 0.0

    for att in units:
        for defn in units:
            if att["faction"] == defn["faction"]:
                continue
            dist = math.hypot(att["x"] - defn["x"], att["z"] - defn["z"])
            blockers = los_blockers(att, defn, terrain)
            in_range = dist <= float(att["range_in"])
            prof = profile_for(att, defn)
            ex = exact_summary(prof)
            mc = monte_carlo(prof, iterations=mc_iters, seed=100 + len(results))
            err = abs(mc["mean_damage"] - ex["expected_damage"])
            max_mc_err = max(max_mc_err, err)
            results.append({
                "attacker": att["id"],
                "attacker_name": att["name"],
                "defender": defn["id"],
                "defender_name": defn["name"],
                "distance_in": round(dist, 3),
                "in_range": in_range,
                "los_blocked": bool(blockers),
                "blockers": blockers,
                "can_shoot": in_range and not blockers,
                "expected_damage": ex["expected_damage"],
                "expected_kills": ex["expected_kills_approx"],
                "mc_mean_damage": mc["mean_damage"],
                "mc_p50": mc["p50_damage"],
                "mc_p90": mc["p90_damage"],
                "mc_p_kill1": mc["p_at_least_1_kill"],
                "mc_abs_err": round(err, 4),
            })

    return {
        "schema": "open-grimdark.sim_report/1.0",
        "army_file": str(army_path.name),
        "mc_iterations_per_pair": mc_iters,
        "matchups_count": len(results),
        "clear_los_shots": sum(1 for r in results if r["can_shoot"]),
        "blocked_los_pairs": sum(1 for r in results if r["los_blocked"]),
        "max_mc_vs_exact_err": round(max_mc_err, 4),
        "matchups": results,
    }


def main() -> int:
    army = ROOT / "data" / "sample_army.json"
    out_json = ROOT / "data" / "sim_report_local.json"
    rep = simulate_army_pair(army, mc_iters=20000)

    print(f"=== Simulation locale OpenGrimdark-XR ({rep['matchups_count']} duels, {rep['mc_iterations_per_pair']} tirages MC chacun) ===")
    print(f"{'Attaquant':24s} -> {'Défenseur':20s} | {'Dist':>6s} | {'LoS':>8s} | {'Portée':>6s} | {'Exact':>6s} | {'MC':>6s} | {'P90':>3s} | {'P(>=1)':>6s}")
    print("-" * 108)
    for r in rep["matchups"]:
        los_s = "BLOQUÉE" if r["los_blocked"] else "OK"
        rng_s = "OUI" if r["in_range"] else "NON"
        print(
            f"{r['attacker_name']:24s} -> {r['defender_name']:20s} | "
            f"{r['distance_in']:5.1f}\" | {los_s:>8s} | {rng_s:>6s} | "
            f"{r['expected_damage']:6.2f} | {r['mc_mean_damage']:6.2f} | {r['mc_p90']:3d} | {r['mc_p_kill1']*100:5.1f}%"
        )
    print("-" * 108)
    print(f"Tirs valides (à portée + LoS OK) : {rep['clear_los_shots']} / {rep['matchups_count']}")
    print(f"Paires bloquées par décor        : {rep['blocked_los_pairs']} / {rep['matchups_count']}")
    print(f"Écart max MC vs Exact (dégâts)   : {rep['max_mc_vs_exact_err']:.4f} PV")

    out_json.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Rapport écrit : {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
