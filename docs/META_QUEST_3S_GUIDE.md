# Guide Meta Quest 3S — Réalité Mixte (Passthrough) & PCVR RTX 2070

Ce projet prend en charge **trois modes d'exécution** sur **Meta Quest 3S** :

## Mode 1 — Aperçu immédiat dans le navigateur du Quest 3S (**WebXR**, 0 installation)
1. Sur votre PC (`XAVGAMSRV`), servez le dossier du projet en **HTTPS** (ex. via un proxy local ou hébergement GitHub Pages de ce dépôt public).
2. Ouvrez `web/xr.html` dans **Meta Quest Browser**.
3. Cliquez sur **« Entrer en MR (Passthrough) »** (mode *alpha-blend* sur votre table réelle) ou **« Entrer en VR »**.
4. La table 60×44" s'affiche à l'échelle **`0,5×` (76×56 cm)** à hauteur de table (`0,76 m`).

> En mode hors ligne sans CDN, utilisez `web/index.html` (visualiseur 3D autonome 100 % sans dépendance).

## Mode 2 — PCVR haute qualité sur **RTX 2070 (8 GiB)** via **Godot 4.7.1 + OpenXR**
1. Connectez le **Meta Quest 3S** au PC via **Meta Quest Link (câble USB-C)**, **Air Link** ou **Virtual Desktop**.
2. Vérifiez que le runtime OpenXR actif sur Windows est **Meta Quest Link** ou **Virtual Desktop OpenXR / SteamVR**. *(Sur `XAVGAMSRV`, le runtime **`Oculus 1.207.0` / OpenXR `1.1.54`** est déjà détecté automatiquement par Godot 4.7.1.)*
3. Vérifiez que la RTX 2070 est libre (si un autre job partagé tourne sur `XAVGAMSRV`) :
   ```powershell
   agora-gpu-plan.cmd status
   ```
4. Lancez le projet Godot :
   ```powershell
   .\scripts\run_godot_pcvr.ps1 -Editor   # ouvrir dans Godot 4.7.1
   .\scripts\run_godot_pcvr.ps1           # exécuter directement
   ```
5. Raccourcis : **`P`** bascule Réalité Mixte Passthrough / VR opaque · **`R`** recentre la table · **`Espace`** recalcule distance, LoS et Mathhammer.

**Conseils RTX 2070 (8 GiB, `sm_75`) :**
- Garder `MSAA 2×` (`msaa_3d = 2`) et privilégier les textures CC0 compressées `2K` (`VRAM <= 4–5 GiB`).
- Résolution cible confortable Quest 3S : `72–90 Hz`.

## Mode 3 — Application autonome **APK Android OpenXR** (sans PC)
1. Activer le **mode développeur** sur le Quest 3S et vérifier la connexion USB :
   ```powershell
   .\scripts\check_quest3s_adb.ps1
   ```
2. Dans **Godot 4.7.1** :
   - Installer le greffon **`godot_openxr_vendors`** (fork : `xaviercallens/godot_openxr_vendors`) dans `godot_xr/addons/` pour activer les extensions Meta Passthrough, Hand Tracking et Spatial Anchors.
   - Installer les *Export Templates* Godot 4.7.1 et le JDK 17 / Android SDK complet (`C:\Android` dispose déjà de `adb` v37.0.1 et `build-tools/android-14`).
   - Exporter le preset **`Meta Quest 3S (Android OpenXR)`** (`godot_xr/export_presets.cfg`) vers `build/OpenGrimdarkXR-Quest3S.apk`.
3. Installer sur le casque :
   ```powershell
   C:\Android\platform-tools\adb.exe install -r build\OpenGrimdarkXR-Quest3S.apk
   ```
