# Forks GitHub & plan de réutilisation (100 % MIT)

Cinq dépôts open source **sous licence MIT** ont été **forkés** sous `xaviercallens/*` pour alimenter `OpenGrimdark-XR` (clonables à la demande dans `third_party/` via `.\scripts\setup_forks.ps1`).

| Fork | Dépôt d'origine | Étoiles | Licence | Rôle dans `OpenGrimdark-XR` |
|---|---|---:|---|---|
| [`xaviercallens/tabletop-club`](https://github.com/xaviercallens/tabletop-club) | `drwhut/tabletop-club` | 1 517 | **MIT** | Référence architecture **Godot** : physique de dés/figurines, import de modèles, réseau multijoueur. |
| [`xaviercallens/godot-xr-tools`](https://github.com/xaviercallens/godot-xr-tools) | `GodotVR/godot-xr-tools` | 763 | **MIT** | Briques VR/AR Godot : préhension de figurines (*pickup*), pointeur laser, locomotion, UI 3D. |
| [`xaviercallens/godot_openxr_vendors`](https://github.com/xaviercallens/godot_openxr_vendors) | `GodotVR/godot_openxr_vendors` | 207 | **MIT** | Greffon OpenXR officiel pour **Meta Quest 3 / 3S** : Passthrough, Hand Tracking, ancres spatiales. |
| [`xaviercallens/Niemandsland`](https://github.com/xaviercallens/Niemandsland) | `DutchMaxwell/Niemandsland` | 9 | **MIT** | Table 3D fan-made compatible systèmes agnostiques (*OnePageRules*), solo IA / hot-seat / en ligne. |
| [`xaviercallens/MR-Godot-Template`](https://github.com/xaviercallens/MR-Godot-Template) | `afjk/MR-Godot-Template` | 1 | **MIT** | Gabarit **Réalité Mixte Godot 4** pour Quest 3 : bascule alpha-blend, squelette mains, panneaux `SubViewport`. |

## Pourquoi ces choix ?
- **Zéro risque de licence :** tous sont sous **MIT**, compatibles avec un projet public MIT.
- **Écosystème unifié Godot 4 :** correspond exactement à **`Godot v4.7.1-stable`** déjà installé sur cette machine (`XAVGAMSRV` + RTX 2070).
- **Sécurité :** aucun dépôt suspect (`*-trainer-guide`, compilations sans licence ou dépôts sous DMCA) n'a été forké.
