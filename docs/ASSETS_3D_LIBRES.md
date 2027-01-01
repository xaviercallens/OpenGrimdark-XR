# Assets 3D, textures PBR et HDRI libres de droit (CC0 / CC-BY)

Pour rester **100 % open source et légal**, privilégier exclusivement les licences **CC0 1.0 (domaine public)** ou **CC-BY 4.0 (attribution requise)**, et combiner un style **sci-fi militaire + ruines gothiques** générique plutôt que des copies de figurines Games Workshop.

---

## 1. Modèles 3D de personnages, mechs & décors (CC0 1.0 — Domaine public)

| Source | Licence | Ce qu'on y trouve | Lien |
|---|---|---|---|
| **Quaternius — Modular Sci-Fi MegaKit** | **CC0 1.0** | Couloirs, murs blindés, plateformes, piliers industriels, portes modulaires (format FBX/glTF/OBJ). | [quaternius.com](https://quaternius.com/) |
| **Quaternius — Animated Mech Pack** | **CC0 1.0** | Mechs lourds articulés et animés, parfaits en proxy de marcheurs blindés. | [quaternius.com](https://quaternius.com/) |
| **Quaternius — Ultimate Space Kit / Modular Ruins** | **CC0 1.0** | Vaisseaux, tourelles, conteneurs, ruines modulaires de pierre/béton. | [quaternius.com](https://quaternius.com/) / [itch.io](https://quaternius.itch.io/) |
| **Poly Pizza (filtre CC0)** | **CC0 1.0** | Agrégateur de milliers de modèles low-poly glTF/OBJ avec filtre strict *CC0* (`sci-fi`, `mech`, `ruins`, `tank`). | [poly.pizza](https://poly.pizza/) |
| **Kenney (3D Kits)** | **CC0 1.0** | *Space Kit*, *Castle Kit*, *Dungeon Kit*, *City Kit (Industrial)* : assembler pierre gothique + modules SF. | [kenney.nl/assets](https://kenney.nl/assets?t=3d) |

---

## 2. Modèles 3D communautaires (vérifier la licence fiche par fiche)

| Source | Licences typiques | Notes | Lien |
|---|---|---|---|
| **OpenGameArt (3D)** | CC0, CC-BY 3.0/4.0, GPL | Filtrer par `CC0` ou `CC-BY`. Contient des soldats SF, blindés, tourelles et caisses industrielles. | [opengameart.org](https://opengameart.org/) |
| **Sketchfab (filtre Downloadable + CC0/CC-BY)** | CC0, CC-BY | Idéal pour trouver des cathédrales en ruine, statues, chars SF et décors détaillés (toujours noter l'auteur en cas de CC-BY). | [sketchfab.com](https://sketchfab.com/features/free-3d-models) |

---

## 3. Décors 3D imprimables (STL — normes modulaires ouvertes)

| Écosystème / Plateforme | Licences typiques | Intérêt | Lien |
|---|---|---|---|
| **Printables** (recherche *gothic ruin openlock*) | CC-BY / CC-BY-NC (vérifier) | Ruines gothiques et conteneurs industriels optimisés FDM sans support. | [printables.com](https://www.printables.com/) |
| **Thingiverse** (*Terrain4Print* et collections *OpenForge*) | CC-BY / CC-BY-SA / CC-BY-NC | Murs gothiques en ruine modulaires avec clips d'alignement. | [thingiverse.com](https://www.thingiverse.com/) |
| **OpenForge** (Masterwork Tools) | CC-BY / open-source (bases & clips) | Tuiles modulaires standardisées à bases clipsables ou magnétiques. | [github.com/devonjones/openforge](https://github.com/devonjones/openforge) *(vérifier licence exacte)* |
| **OpenLOCK** (Printable Scenery) | Standard de clips ouvert (licences variables par pack) | Clips d'emboîtement universels pour bâtiments/ruines gothiques. | [printablescenery.com](https://www.printablescenery.com/) |

> **Attention :** beaucoup de STL « Space Marines » ou « 40K » sur Printables / Cults3D / Thingiverse sont sous **CC-BY-NC** (non commercial) ou représentent des sculptures proches de la PI Games Workshop. Ne **pas** les commiter dans un dépôt public MIT.

---

## 4. Textures PBR & HDRI (CC0 1.0 — Rendu photoréaliste grimdark)

| Source | Licence | Usage recommandé | Lien |
|---|---|---|---|
| **Poly Haven** | **CC0 1.0** | **HDRI** (ciels couverts, cathédrales sombres, usines, éclairages de nuit) + textures PBR 4K/8K béton, brique, rouille, acier + modèles scannés. | [polyhaven.com](https://polyhaven.com/) |
| **ambientCG** | **CC0 1.0** | Immense bibliothèque PBR (`Color`, `Normal`, `Roughness`, `AO`, `Displacement`) : pierre gothique, maçonnerie abîmée, métal rouillé, grilles et panneaux SF. | [ambientcg.com](https://ambientcg.com/) |

---

## 5. Recette recommandée pour un rendu « Grimdark Sci-Fi » 100 % libre
1. **Base de table & bâtiments :** *Quaternius Modular Sci-Fi MegaKit* + *Kenney Castle/Dungeon Kit* (CC0).
2. **Ruines & couvertures :** *Quaternius Modular Ruins* / *Poly Pizza* filtré CC0.
3. **Armées / proxies :** *Quaternius Animated Mech Pack* + soldats SF CC0 montés sur des socles cylindriques normalisés (`25 mm`, `32 mm`, `40 mm`, `60 mm`).
4. **Matériaux & ambiance :** HDRI crépusculaire sombre *Poly Haven* + textures PBR acier rouillé / béton / pierre *ambientCG* (CC0).
5. **Traçabilité :** enregistrer chaque asset importé dans `data/catalog_assets.json` (auteur, URL source, licence, SHA-256).
