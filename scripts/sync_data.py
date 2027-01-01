#!/usr/bin/env python3
"""Synchronise data/*.json (armées et paysages) vers godot_xr/data/ (source unique de vérité)."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["sample_army.json", "landscape_red_forge.json", "rl_policy_forge_rouge.json", "assets_manifest.json"]
MODEL_FILES = [
    "azur_trooper.glb",
    "viride_brute.glb",
    "carapace_bio.glb",
    "acier_heavy.glb",
    "ruin_wall.glb",
    "fan_vent.glb",
    "objective_pad.glb",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Vérifie l'égalité sans écrire")
    args = ap.parse_args()
    drifted = False
    pairs = [(ROOT / "data" / n, ROOT / "godot_xr" / "data" / n) for n in FILES] + [
        (ROOT / "assets" / "models_cc0" / n, ROOT / "godot_xr" / "assets" / "models_cc0" / n) for n in MODEL_FILES
    ]
    for src, dst in pairs:
        if args.check:
            if not dst.exists() or src.read_bytes() != dst.read_bytes():
                print(f"DRIFT: {dst.relative_to(ROOT)} diffère de {src.relative_to(ROOT)}")
                drifted = True
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(f"Copié : {src.relative_to(ROOT)} -> {dst.relative_to(ROOT)}")
    if args.check and not drifted:
        print(f"OK: {len(pairs)} fichiers data/ & models_cc0/ sont synchronisés avec godot_xr/")
    return 1 if drifted else 0


if __name__ == "__main__":
    raise SystemExit(main())
