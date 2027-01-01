#!/usr/bin/env python3
"""Synchronise data/sample_army.json -> godot_xr/data/sample_army.json (source unique de vérité)."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "sample_army.json"
DST = ROOT / "godot_xr" / "data" / "sample_army.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Vérifie l'égalité sans écrire")
    args = ap.parse_args()
    if args.check:
        if not DST.exists() or SRC.read_bytes() != DST.read_bytes():
            print("DRIFT: godot_xr/data/sample_army.json diffère de data/sample_army.json")
            return 1
        print("OK: data/ et godot_xr/data/ sont synchronisés")
        return 0
    DST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC, DST)
    print(f"Copié : {SRC} -> {DST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
