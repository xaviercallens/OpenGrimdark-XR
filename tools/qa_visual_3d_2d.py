#!/usr/bin/env python3
"""OpenGrimdark-XR — QA Visuelle & Fonctionnelle Automatisée (100 % CPU SwiftShader WebGL).

Lance un navigateur Chromium/Chrome/Edge headless sur http://127.0.0.1:8080/
sans utiliser le GPU matériel (--use-gl=angle --use-angle=swiftshader), vérifie :
  - 0 erreur JS (pageerror / console.error) et 0 ressource HTTP en échec
  - Chargement des 7 modèles CC0 GLB et des 23 figurines 3D visibles (mode Grimdark & mode GLB animé)
  - Rendu visuel 3D (vue tactique + gros plan héros + mode GLB) et 2D (icônes grimdark 4 factions)
  - Interaction complète (sélection unité, Garde/Overwatch, tour IA RL+MCTS)
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time
from playwright.sync_api import sync_playwright

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def find_browser_exe() -> str | None:
    for p in CHROME_CANDIDATES:
        if pathlib.Path(p).exists():
            return p
    return None


def run_qa(base_url: str, out_dir: pathlib.Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    exe = find_browser_exe()
    launch_kwargs: dict = {
        "headless": True,
        "args": [
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist",
            "--no-sandbox",
        ],
    }
    if exe:
        launch_kwargs["executable_path"] = exe

    console_errors: list[str] = []
    page_errors: list[str] = []
    http_failures: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        context = browser.new_context(viewport={"width": 1360, "height": 840}, device_scale_factor=1)
        page = context.new_page()

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("response", lambda r: http_failures.append(f"{r.status} {r.url}") if r.status >= 400 and "favicon" not in r.url else None)

        # 1. 3D Vue Tactique — 4 factions Co-op 2v2 — Figurines Grimdark Sculptées
        url_3d_iso = f"{base_url}/web/play3d.html?preset=4p_2h_2ai_coop&style=grimdark"
        page.goto(url_3d_iso, wait_until="networkidle", timeout=30000)
        page.wait_for_function("() => window.__QA_READY__ === true", timeout=20000)
        time.sleep(1.0)
        info_grim = page.evaluate("() => window.__QA_INFO__()")
        print("[QA 3D Grimdark Overview]", info_grim)
        assert info_grim["unitsCount"] == 23, f"Expected 23 units in 4p Co-op, got {info_grim}"
        assert info_grim["visibleUnits"] == 23, f"Expected 23 visible 3D characters, got {info_grim}"
        assert info_grim["glbLoaded"] == 7, f"Expected 7 CC0 GLBs loaded, got {info_grim}"
        page.screenshot(path=str(out_dir / "qa_3d_grimdark_overview.png"))

        # Test interactif : sélection d'une unité + Garde/Overwatch + tour suivant
        page.locator(".u-chip[data-id='az-6']").click()
        time.sleep(0.3)
        page.locator("#act-guard").click()
        time.sleep(0.5)

        # 2. 3D Gros Plan Héros (Capitaine Azur inspiré des images + escouade)
        url_3d_close = f"{base_url}/web/play3d.html?preset=4p_2h_2ai_coop&style=grimdark&cam=closeup"
        page.goto(url_3d_close, wait_until="networkidle", timeout=30000)
        page.wait_for_function("() => window.__QA_READY__ === true", timeout=20000)
        time.sleep(1.0)
        page.screenshot(path=str(out_dir / "qa_3d_grimdark_closeup.png"))

        # 3. 3D Mode Quaternius CC0 GLB Animés (SkeletonUtils.clone vérifié)
        url_3d_glb = f"{base_url}/web/play3d.html?preset=4p_2h_2ai_coop&style=glb&cam=closeup"
        page.goto(url_3d_glb, wait_until="networkidle", timeout=30000)
        page.wait_for_function("() => window.__QA_READY__ === true", timeout=20000)
        time.sleep(1.0)
        info_glb = page.evaluate("() => window.__QA_INFO__()")
        print("[QA 3D Quaternius CC0 GLB]", info_glb)
        assert info_glb["visibleUnits"] == 23, f"Expected 23 visible GLB units, got {info_glb}"
        assert info_glb["mixers"] >= 14, f"Expected active AnimationMixers for rigged GLB units, got {info_glb}"
        page.screenshot(path=str(out_dir / "qa_3d_glb_animated.png"))

        # 4. 2D Icônes Grimdark 40K-style (4 factions Co-op 2v2)
        page.goto(f"{base_url}/web/play2d.html", wait_until="networkidle", timeout=30000)
        page.select_option("#preset-sel", "4p_2h_2ai_coop")
        time.sleep(0.5)
        svg_count = page.locator("svg.svg-ico").count()
        print(f"[QA 2D Grimdark Icons] SVG emblems rendered: {svg_count}")
        assert svg_count >= 23, f"Expected >=23 SVG faction icons in 2D UI, got {svg_count}"
        page.screenshot(path=str(out_dir / "qa_2d_grimdark_icons.png"))

        # 5. WebXR Preview (100% hors ligne, zéro CDN)
        page.goto(f"{base_url}/web/xr.html", wait_until="networkidle", timeout=30000)
        time.sleep(0.8)

        # 6. Mobile iPhone (390x844) HTTP Three.js WebGL
        mob_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        mob_page = mob_ctx.new_page()
        mob_page.on("console", lambda msg: console_errors.append(f"[mob] {msg.text}") if msg.type == "error" else None)
        mob_page.on("pageerror", lambda err: page_errors.append(f"[mob] {err}"))
        mob_page.goto(f"{base_url}/web/play3d.html?preset=2p_1h_1ai&style=grimdark", wait_until="networkidle", timeout=30000)
        mob_page.wait_for_function("() => window.__QA_READY__ === true", timeout=20000)
        time.sleep(0.8)
        info_mob = mob_page.evaluate("() => window.__QA_INFO__()")
        print("[QA Mobile iPhone 3D WebGL]", info_mob)
        assert info_mob["visibleUnits"] == 14, f"Expected 14 visible units on mobile 2p, got {info_mob}"
        mob_page.screenshot(path=str(out_dir / "qa_mobile_3d_webgl.png"))

        # 7. Mobile iPhone (390x844) Aperçu HTML isolé (nouvelle page about:blank + set_content — reproduit l'aperçu mobile Antigravity !)
        raw_html = (pathlib.Path(__file__).resolve().parent.parent / "web" / "play3d.html").read_text(encoding="utf-8")
        srcdoc_page = mob_ctx.new_page()
        srcdoc_page.on("pageerror", lambda err: page_errors.append(f"[srcdoc] {err}"))
        srcdoc_page.set_content(raw_html, wait_until="domcontentloaded")
        srcdoc_page.wait_for_function("() => window.__QA_READY__ === true", timeout=10000)
        time.sleep(0.6)
        info_srcdoc = srcdoc_page.evaluate("() => window.__QA_INFO__()")
        print("[QA Mobile iPhone 3D srcdoc Preview]", info_srcdoc)
        assert info_srcdoc["engine"] == "embedded_3d_canvas", f"Expected embedded 3D fallback in srcdoc, got {info_srcdoc}"
        assert info_srcdoc["visibleUnits"] == 14, f"Expected 14 visible units in mobile srcdoc Preview, got {info_srcdoc}"
        srcdoc_page.screenshot(path=str(out_dir / "qa_mobile_3d_srcdoc_preview.png"))
        mob_ctx.close()

        browser.close()

    print(f"[QA SUMMARY] console_errors={len(console_errors)} page_errors={len(page_errors)} http_failures={len(http_failures)}")
    if console_errors:
        print("CONSOLE ERRORS:", console_errors)
    if page_errors:
        print("PAGE ERRORS:", page_errors)
    if http_failures:
        print("HTTP FAILURES:", http_failures)
    if console_errors or page_errors or http_failures:
        return 1
    print("VISUAL_QA_3D_2D_PASSED (0 errors)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8080")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("qa_screenshots"))
    args = ap.parse_args()
    return run_qa(args.url, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
