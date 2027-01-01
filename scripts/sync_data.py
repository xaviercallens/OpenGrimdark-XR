#!/usr/bin/env python3
"""Synchronise data/*.json (armées et paysages) vers godot_xr/data/ (source unique de vérité)."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = ["sample_army.json", "landscape_red_forge.json"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Vérifie l'égalité sans écrire")
    args = ap.parse_args()
    drifted = False
    for name in FILES:
        src = ROOT / "data" / name
        dst = ROOT / "godot_xr" / "data" / name
        if args.check:
            if not dst.exists() or src.read_bytes() != dst.read_bytes():
                print(f"DRIFT: godot_xr/data/{name} diffère de data/{name}")
                drifted = True
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(f"Copié : {src} -> {dst}")
    if args.check and not drifted:
        print(f"OK: {len(FILES)} fichiers data/ et godot_xr/data/ sont synchronisés")
    return 1 if drifted else 0


if __name__ == "__main__":
    raise SystemExit(main())
