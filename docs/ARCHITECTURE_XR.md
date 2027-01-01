# Architecture OpenGrimdark-XR

```mermaid
flowchart TB
    Q3S["Meta Quest 3S\n(Passthrough MR + Contrôleurs / Mains)"]
    WEB["web/xr.html (WebXR Three.js)\n& web/index.html (Hors ligne)"]
    GODOT["godot_xr/ (Godot 4.7.1 + OpenXR)\nPCVR RTX 2070 ou APK autonome"]
    DATA["data/sample_army.json\n& data/catalog_assets.json"]
    MATH["tools/mathhammer.py\n& godot_xr/scripts/mathhammer.gd"]
    CC0["Assets 3D libres CC0 / CC-BY\n(Quaternius, Kenney, Poly Haven, ambientCG)"]
    FORKS["Forks MIT (xaviercallens/*)\ntabletop-club · godot-xr-tools\ngodot_openxr_vendors · Niemandsland · MR-Godot-Template"]

    Q3S <-->|OpenXR Alpha-Blend| GODOT
    Q3S <-->|WebXR immersive-ar/vr| WEB
    DATA --> GODOT
    DATA --> WEB
    MATH --> GODOT
    MATH --> WEB
    CC0 --> GODOT
    CC0 --> WEB
    FORKS -.->|réutilisation modulaire| GODOT
```

## Principes techniques
- **Source unique de données :** `data/sample_army.json` est synchronisé vers `godot_xr/data/sample_army.json` par `scripts/sync_data.py` (vérifié en CI).
- **Double moteur :**
  - **Godot 4.7.1 + OpenXR** pour les sessions PCVR (RTX 2070) et l'APK autonome Quest 3S avec physique 3D, suivi de mains et *alpha-blend passthrough*.
  - **Web (HTML/WebXR)** pour le test instantané sans compilation.
- **Échelle réelle :** `1 pouce = 0,0254 m`. Facteur par défaut `0,5×` (table `60×44"` → `76×56 cm`), parfait sur un bureau domestique en Réalité Mixte.
- **100 % open source & IP-safe :** aucune dépendance vers des assets ou textes Games Workshop.
