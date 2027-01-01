#!/usr/bin/env python3
"""OpenGrimdark-XR — Contrôle de parité inter-moteurs (Python vs Godot 4.7.1 vs Web JS)."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run_web_js_matchups() -> list[dict]:
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    m_seg = re.search(r"function segIntersectsRect[\s\S]*?\n\}", html)
    m_mh = re.search(r"function mathhammer[\s\S]*?\n\}", html)
    assert m_seg and m_mh, "Could not extract JS functions from web/index.html"
    army = json.loads((ROOT / "data" / "sample_army.json").read_text(encoding="utf-8"))
    harness = f"""
const data = {json.dumps(army)};
{m_seg.group(0)}
{m_mh.group(0)}
const rows = [];
for (const att of data.units) {{
  for (const def of data.units) {{
    if (att.faction === def.faction) continue;
    const dist = Math.hypot(att.x - def.x, att.z - def.z);
    const blocked = data.terrain.some(t => t.h >= 3.0 && segIntersectsRect(att.x, att.z, def.x, def.z, t));
    const mh = mathhammer(att, def);
    rows.push({{
      attacker: att.id,
      defender: def.id,
      distance_in: Number(dist.toFixed(3)),
      los_blocked: blocked,
      expected_damage: Number(mh.expDmg.toFixed(4)),
      expected_kills: Number(mh.expKills.toFixed(4)),
    }});
  }}
}}
console.log(JSON.stringify(rows));
"""
    with tempfile.NamedTemporaryFile(suffix=".js", mode="w", encoding="utf-8", delete=False) as tf:
        tf.write(harness)
        js_path = pathlib.Path(tf.name)
    try:
        out = subprocess.check_output(["node", str(js_path)], text=True)
        return json.loads(out)
    finally:
        js_path.unlink(missing_ok=True)


def main() -> int:
    py_rep = json.loads((ROOT / "data" / "sim_report_local.json").read_text(encoding="utf-8"))
    py_map = {(r["attacker"], r["defender"]): r for r in py_rep["matchups"]}

    gd_rows = json.loads((ROOT / "data" / "sim_godot_crosscheck.json").read_text(encoding="utf-8"))
    gd_map = {(r["attacker"], r["defender"]): r for r in gd_rows}

    js_rows = run_web_js_matchups()
    js_map = {(r["attacker"], r["defender"]): r for r in js_rows}

    mismatches = 0
    max_dmg_delta = 0.0
    max_dist_delta = 0.0

    for key, py_r in py_map.items():
        gd_r = gd_map.get(key)
        js_r = js_map.get(key)
        if not gd_r or not js_r:
            print(f"FAIL missing matchup {key}")
            mismatches += 1
            continue
        if py_r["los_blocked"] != gd_r["los_blocked"] or py_r["los_blocked"] != js_r["los_blocked"]:
            print(f"FAIL LoS mismatch {key}: py={py_r['los_blocked']} gd={gd_r['los_blocked']} js={js_r['los_blocked']}")
            mismatches += 1
        d_gd = abs(py_r["expected_damage"] - gd_r["expected_damage"])
        d_js = abs(py_r["expected_damage"] - js_r["expected_damage"])
        x_gd = abs(py_r["distance_in"] - gd_r["distance_in"])
        x_js = abs(py_r["distance_in"] - js_r["distance_in"])
        max_dmg_delta = max(max_dmg_delta, d_gd, d_js)
        max_dist_delta = max(max_dist_delta, x_gd, x_js)
        if max(d_gd, d_js) > 0.002 or max(x_gd, x_js) > 0.002:
            print(f"FAIL numeric delta {key}: dmg=({d_gd:.5f}, {d_js:.5f}) dist=({x_gd:.5f}, {x_js:.5f})")
            mismatches += 1

    print(f"Matchups comparés : {len(py_map)} (Python vs Godot 4.7.1 vs Web JS)")
    print(f"Écart max distance : {max_dist_delta:.5f}\"")
    print(f"Écart max dégâts   : {max_dmg_delta:.5f} PV")
    print(f"Divergences LoS    : {mismatches}")
    if mismatches:
        return 1
    print("PARITY_3WAY_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
