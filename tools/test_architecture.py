#!/usr/bin/env python3
"""OpenGrimdark-XR — Suite de validation architecturale 100% CPU (zéro GPU requis).

Valide :
  1. Contrats de schéma JSON (armées, terrains, catalogue, synchronisation data/ <-> godot_xr/data/)
  2. Hygiène dépôt / sécurité / PI (aucun secret, aucun chemin machine figé dans le code, .gitignore)
  3. Configuration Godot 4.7.1 OpenXR / Meta Quest 3S (project.godot, export_presets.cfg, scène .tscn)
  4. Invariants géométriques LoS (symétrie, rotation, couverture basse < 3", mur haut >= 3", 500 cas aléatoires)
  5. Cas limites & performance CPU Mathhammer (exact vs Monte Carlo)
  6. Structure HTML/WebXR (index.html, xr.html)
"""

from __future__ import annotations

import json
import math
import pathlib
import random
import re
import sys
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from mathhammer import AttackProfile, exact_summary, monte_carlo  # noqa: E402
from simulate_battle import los_blockers, seg_intersects_rect  # noqa: E402


class ArchitectureTests(unittest.TestCase):
    # --- 1. Contrats de schéma & synchronisation ---
    def test_army_schema_and_sync(self) -> None:
        for fname in ("sample_army.json", "landscape_red_forge.json"):
            src = ROOT / "data" / fname
            dst = ROOT / "godot_xr" / "data" / fname
            self.assertEqual(src.read_bytes(), dst.read_bytes(), f"data/{fname} and godot_xr/data/{fname} drifted")
            data = json.loads(src.read_text(encoding="utf-8"))
            bw, bh = float(data["board"]["width_in"]), float(data["board"]["height_in"])
            self.assertGreater(bw, 0)
            self.assertGreater(bh, 0)
            scale = float(data.get("mr_recommended_scale", 1.0 if bw <= 32.0 else 0.5))
            # Real-world MR scale fits on a standard desk (< 1.0 m x 0.7 m)
            self.assertLess(bw * 0.0254 * scale, 1.0)
            self.assertLess(bh * 0.0254 * scale, 0.7)

            seen_ids = set()
            factions = set()
            for u in data["units"]:
                self.assertNotIn(u["id"], seen_ids, f"Duplicate unit id {u['id']}")
                seen_ids.add(u["id"])
                factions.add(u["faction"])
                self.assertTrue(0 <= u["x"] <= bw and 0 <= u["z"] <= bh, f"Unit {u['id']} out of bounds")
                self.assertGreaterEqual(u["base_mm"], 20)
                self.assertGreaterEqual(u["models"], 1)
                self.assertGreaterEqual(u["wounds"], 1)
                self.assertGreaterEqual(u["toughness"], 1)
                self.assertRegex(u["color"], r"^#[0-9a-fA-F]{6}$")
            self.assertGreaterEqual(len(factions), 2, "Need at least 2 factions")

            seen_t = set()
            for t in data["terrain"]:
                self.assertNotIn(t["id"], seen_t)
                seen_t.add(t["id"])
                self.assertGreater(t["w"], 0)
                self.assertGreater(t["d"], 0)
                self.assertGreater(t["h"], 0)

    def test_catalog_and_licenses(self) -> None:
        cat = json.loads((ROOT / "data" / "catalog_assets.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cat["github_repos"]), 10)
        self.assertGreaterEqual(len(cat["free_3d_sources"]), 6)
        for r in cat["github_repos"]:
            self.assertTrue(r["url"].startswith("https://github.com/"))
            self.assertTrue(r.get("license"))
        for s in cat["free_3d_sources"]:
            self.assertTrue(s["url"].startswith("https://"))
            self.assertIn("CC", s["license"])
        self.assertTrue((ROOT / "LICENSE").exists())
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    # --- 2. Hygiène dépôt, sécurité & PI ---
    def test_gitignore_guards_heavy_and_binary_artifacts(self) -> None:
        gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for pat in ("godot_xr/.godot/", "godot_xr/addons/", "third_party/", "*.apk", "*.exe"):
            self.assertIn(pat, gi, f"Missing .gitignore rule: {pat}")

    def test_no_secrets_or_personal_paths_in_tracked_sources(self) -> None:
        secret_re = re.compile(r"(ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35})")
        for folder in ("tools", "godot_xr/scripts", "godot_xr/scenes", "godot_xr/tests", "web", "scripts", "data"):
            p = ROOT / folder
            if not p.exists():
                continue
            for f in p.rglob("*"):
                if not f.is_file() or f.suffix in (".png", ".jpg", ".glb", ".bin", ".so", ".dll"):
                    continue
                txt = f.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(secret_re.search(txt), f"Possible secret in {f}")
                if folder != "scripts":
                    self.assertNotIn("C:\\Users\\", txt, f"Hardcoded user path in {f}")

    # --- 3. Architecture Godot 4.7.1 OpenXR / Meta Quest 3S ---
    def test_godot_project_xr_config(self) -> None:
        proj = (ROOT / "godot_xr" / "project.godot").read_text(encoding="utf-8")
        for required in (
            'openxr/enabled=true',
            'viewport/transparent_bg=true',
            'common/physics_ticks_per_second=90',
            'textures/vram_compression/import_etc2_astc=true',
            'openxr/extensions/meta/passthrough=true',
            'run/main_scene="res://scenes/main_tabletop_xr.tscn"',
        ):
            self.assertIn(required, proj, f"Missing in project.godot: {required}")

        # Export presets include PCVR and Quest 3S Android OpenXR
        exp = (ROOT / "godot_xr" / "export_presets.cfg").read_text(encoding="utf-8")
        self.assertIn('platform="Windows Desktop"', exp)
        self.assertIn('platform="Android"', exp)
        self.assertIn('xr_features/xr_mode=1', exp)
        self.assertIn('xr_features/passthrough=1', exp)
        self.assertIn('architectures/arm64-v8a=true', exp)

        # Scene references exist on disk
        tscn = (ROOT / "godot_xr" / "scenes" / "main_tabletop_xr.tscn").read_text(encoding="utf-8")
        for ref in re.findall(r'path="res://([^"]+)"', tscn):
            self.assertTrue((ROOT / "godot_xr" / ref).exists(), f"Broken scene ref: res://{ref}")
        for node in ("XROrigin3D", "XRCamera3D", "LeftController3D", "RightController3D", "PointerRay", "TabletopRoot", "StatusLabel3D", "LosLine"):
            self.assertIn(f'name="{node}"', tscn, f"Missing node in scene: {node}")

    def test_web_xr_and_offline_html_structure(self) -> None:
        idx = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        p2d = (ROOT / "web" / "play2d.html").read_text(encoding="utf-8")
        p3d = (ROOT / "web" / "play3d.html").read_text(encoding="utf-8")
        xr = (ROOT / "web" / "xr.html").read_text(encoding="utf-8")
        # Offline 3D, 2D & WebXR views must have zero external http/https CDN dependencies
        self.assertNotIn("https://", idx, "web/index.html must stay 100% offline/self-contained")
        self.assertNotIn("https://", p2d, "web/play2d.html must stay 100% offline/self-contained")
        self.assertNotIn("https://", p3d, "web/play3d.html must stay 100% offline/self-contained")
        self.assertNotIn("https://", xr, "web/xr.html must use local vendored Three.js (zero CDN)")
        self.assertIn("Forge Rouge", p2d)
        for fac in ("Azur", "Viride", "Carapace", "Acier"):
            self.assertIn(fac, p2d, f"Missing 2-4 player faction {fac} in web/play2d.html")
            self.assertIn(fac, p3d, f"Missing 2-4 player faction {fac} in web/play3d.html")
        for marker in ("buildBoardTexture", "RL_POLICY", "4p_2h_2ai_coop", "triggerOverwatchOnMove", "testMoralBattleshock", "mathhammerPreview", "factionIconSVG"):
            self.assertIn(marker, p2d, f"Missing expected feature {marker} in web/play2d.html")
        for marker in ("GLTFLoader", "OrbitControls", "SkeletonUtils", "buildGrimdarkMiniature3D", "RL_POLICY", "4p_2h_2ai_coop", "azur_trooper.glb", "immersive-ar"):
            self.assertIn(marker, p3d, f"Missing expected 3D feature {marker} in web/play3d.html")
        # Validate vendored Three.js MIT & CC0 GLB asset manifest + SHA-256
        import hashlib
        self.assertTrue((ROOT / "web" / "vendor" / "three" / "LICENSE").exists())
        self.assertTrue((ROOT / "web" / "vendor" / "three" / "SkeletonUtils.js").exists())
        self.assertTrue((ROOT / "THIRD_PARTY_LICENSES.md").exists())
        manifest = json.loads((ROOT / "data" / "assets_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["engine_vendor"]["license"], "MIT")
        self.assertEqual(len(manifest["models_cc0"]), 7)
        for m in manifest["models_cc0"]:
            self.assertEqual(m["license"], "CC0-1.0")
            p_web = ROOT / m["file"]
            p_gd = ROOT / m["godot_file"]
            self.assertTrue(p_web.exists() and p_gd.exists(), f"Missing GLB: {m['file']}")
            raw = p_web.read_bytes()
            self.assertEqual(raw[:4], b"glTF", f"Invalid GLB header: {m['file']}")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), m["sha256"], f"SHA-256 mismatch: {m['file']}")
            self.assertEqual(raw, p_gd.read_bytes(), f"Godot GLB drifted: {m['godot_file']}")
        # Validate trained RL policy JSON artifact
        rl_pol = json.loads((ROOT / "data" / "rl_policy_forge_rouge.json").read_text(encoding="utf-8"))
        self.assertEqual(rl_pol["schema"], "open-grimdark.rl_policy/1.0")
        self.assertEqual(len(rl_pol["actions"]), 5)
        self.assertEqual(len(rl_pol["weights"]), 5)
        self.assertGreaterEqual(rl_pol["training_stats"]["hybrid_win_rate_vs_random"], 0.7)
        self.assertIn("immersive-ar", xr)
        self.assertIn("immersive-vr", xr)
        self.assertIn("renderer.xr.enabled = true", xr)

    # --- 4. Invariants géométriques LoS (500 cas aléatoires) ---
    def test_los_geometry_symmetry_and_height_rules(self) -> None:
        rng = random.Random(2027)
        for _ in range(500):
            ax, az = rng.uniform(0, 60), rng.uniform(0, 44)
            bx, bz = rng.uniform(0, 60), rng.uniform(0, 44)
            t = {
                "id": "rand",
                "x": rng.uniform(10, 50),
                "z": rng.uniform(10, 34),
                "w": rng.uniform(2, 12),
                "d": rng.uniform(2, 10),
                "h": rng.uniform(0.5, 9.0),
                "rot": rng.uniform(-math.pi, math.pi),
            }
            self.assertEqual(
                seg_intersects_rect(ax, az, bx, bz, t),
                seg_intersects_rect(bx, bz, ax, az, t),
                "LoS intersection must be symmetric",
            )
            if t["h"] < 3.0:
                self.assertEqual(los_blockers({"x": ax, "z": az}, {"x": bx, "z": bz}, [t]), [])

        # Degenerate zero-length ray inside vs outside
        box = {"id": "pillar", "x": 30, "z": 22, "w": 4, "d": 4, "h": 6.0, "rot": 0.0}
        self.assertTrue(seg_intersects_rect(30, 22, 30, 22, box))
        self.assertFalse(seg_intersects_rect(5, 5, 5, 5, box))

    # --- 5. Cas limites Mathhammer & benchmark CPU ---
    def test_mathhammer_edge_cases_and_cpu_throughput(self) -> None:
        # Zero attacks -> zero damage
        z = exact_summary(AttackProfile(attacks=0, bs=3, strength=4, toughness=4))
        self.assertEqual(z["expected_damage"], 0.0)
        # Invuln worse than modified save should NOT be picked
        s = exact_summary(AttackProfile(attacks=10, bs=3, strength=4, toughness=4, ap=0, save=2, invuln=5))
        self.assertEqual(s["best_save"], 2.0)
        # High AP makes armor save impossible (>6) if no invuln
        u = exact_summary(AttackProfile(attacks=10, bs=3, strength=4, toughness=4, ap=-5, save=3, invuln=None))
        self.assertGreater(u["best_save"], 6.0)
        self.assertAlmostEqual(u["expected_unsaved"], u["expected_wounds"], places=4)
        # Reroll all hits & wounds + FNP matches MC
        p = AttackProfile(
            attacks=8, bs=4, strength=5, toughness=5, ap=-2, damage=2, save=3, invuln=4,
            fnp=5, target_wounds=2, reroll_hits="all", reroll_wounds="1",
        )
        ex = exact_summary(p)
        mc = monte_carlo(p, iterations=30000, seed=99)
        self.assertAlmostEqual(mc["mean_damage"], ex["expected_damage"], delta=0.12)

        # CPU throughput benchmark (10,000 exact evaluations)
        t0 = time.perf_counter()
        for _ in range(10000):
            exact_summary(p)
        ms = (time.perf_counter() - t0) * 1000.0
        print(f"\n[CPU BENCH] Python 10,000 exact_summary: {ms:.1f} ms ({10000 / (ms / 1000.0):,.0f} eval/s)")
        self.assertLess(ms, 2000.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
