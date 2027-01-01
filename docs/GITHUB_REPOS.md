# Meilleurs dépôts GitHub open source (Wargame Grimdark / 40K-style)

Liste **vérifiée directement via l'API GitHub** le **1er janvier 2027** (étoiles, licences SPDX et dates du dernier `push`).

---

## 1. Tables 3D & Moteurs de wargame (priorité réutilisation)

| Dépôt | Étoiles | Licence | Dernier push | Intérêt pour le projet |
|---|---:|---|---|---|
| [`drwhut/tabletop-club`](https://github.com/drwhut/tabletop-club) | 1 517 | **MIT** | 2026-12-31 | Référence open source en **Godot** : table 3D physique multiplateforme (Windows/macOS/Linux), import de modèles, multijoueur. |
| [`TesseractCat/bg3d`](https://github.com/TesseractCat/bg3d) | 76 | *NOASSERTION* (vérifier `LICENSE`) | 2025-01-05 | Moteur de jeux de plateau multijoueur en **Three.js + Rust**. |
| [`RobRendell/gTove`](https://github.com/RobRendell/gTove) | 65 | **MIT** | 2026-07-26 | Table virtuelle 3D web légère avec synchronisation par Google Drive. |
| [`skyloutyr/VTT`](https://github.com/skyloutyr/VTT) | 26 | **MIT** | 2026-06-08 | Table virtuelle auto-hébergée 2D/3D. |
| [`DutchMaxwell/Niemandsland`](https://github.com/DutchMaxwell/Niemandsland) | 9 | **MIT** | 2027-01-01 | Table 3D fan-made pour **OnePageRules** (*Grimdark Future*) : solo contre IA, hot-seat et en ligne. |
| [`narfman0/grimtable`](https://github.com/narfman0/grimtable) | 0 | **MIT** | 2026-10-16 | Moteur de règles strict en **Rust + WASM** avec client web. |
| [`HxCSYxC/iron-requiem`](https://github.com/HxCSYxC/iron-requiem) | 0 | **MIT** | 2026-10-26 | Escarmouche *grimdark sci-fi* au tour par tour dans le navigateur, probabilités de dés et IA. |

---

## 2. Outils de listes, schémas de données, API & MCP

| Dépôt | Étoiles | Licence | Dernier push | Intérêt pour le projet |
|---|---:|---|---|---|
| [`rweyrauch/PrettyScribe`](https://github.com/rweyrauch/PrettyScribe) | 63 | **ISC** | 2026-12-10 | Mise en page imprimable des listes BattleScribe / rosters 40K, Kill Team et AoS. |
| [`wn-mitch/40kdc-data`](https://github.com/wn-mitch/40kdc-data) | 51 | *NOASSERTION* (vérifier `LICENSE`) | 2026-12-31 | Schémas de données communautaires pour outillage développeur. |
| [`EshanPrakash/openhammer-api`](https://github.com/EshanPrakash/openhammer-api) | 22 | **MIT** (code) | 2026-11-01 | API FastAPI + serveur **MCP**. *Attention : ne pas redistribuer les données protégées GW sans vérifier leurs droits.* |
| [`fjlaubscher/depot`](https://github.com/fjlaubscher/depot) | 15 | **MIT** | 2026-10-28 | Application compagnon PWA hors ligne (sépare le code des données importées). |
| [`gregario/warhammer-oracle`](https://github.com/gregario/warhammer-oracle) | 15 | **MIT** | 2026-11-12 | Serveur **MCP** pour consultation de règles/stats. |
| [`JamesonRGrieve/wh40k-ttrpg-foundry-vtt`](https://github.com/JamesonRGrieve/wh40k-ttrpg-foundry-vtt) | 10 | **AGPL-3.0** | 2026-12-29 | Système Foundry VTT fan-made pour JDR d100. |

---

## 3. Mathhammer & Simulations de combat

| Dépôt | Étoiles | Licence | Dernier push | Intérêt pour le projet |
|---|---:|---|---|---|
| [`brad-arnett/mathhammer`](https://github.com/brad-arnett/mathhammer) | 6 | **GPL-3.0** | 2018-05-25 | Script Python Monte Carlo simple (attention : GPL-3.0 est copyleft). |
| [`fronzbot/Stathammer`](https://github.com/fronzbot/Stathammer) | 3 | *NONE* | 2012-06-14 | Référence historique (pas de licence explicite : ne pas copier de code). |
| [`cogpunk/mathhammer`](https://github.com/cogpunk/mathhammer) | 1 | **Apache-2.0** | 2023-12-14 | Modélisation Java propre des probabilités de combat (Apache-2.0 compatible MIT). |
| [`lonespear/wh40k-sim`](https://github.com/lonespear/wh40k-sim) | 0 | *NOASSERTION* | 2026-09-22 | Harnais de simulation headless séparant le moteur des données protégées. |

---

## 4. Remarques importantes (DMCA & sécurité)

- **Dépôts retirés / indisponibles (404 vérifiés le 2027-01-01) :** `BSData/wh40k-10e`, `BSData/catalogue-manifest` et `onepagerules/opr-army-forge` ne répondent plus en 200 sur GitHub. Les données officielles GW ne peuvent **pas** être placées sous licence libre.
- **Compilations sans licence libre :** `TTSWarhammer40k/Battleforged-Workshop-Mod-Compilation` (267 ★, licence `NONE`) et `JediKnightChan/EternalCrusadeResurrection` (450 ★, licence `NONE`) **ne sont pas réutilisables** dans un projet open source propre.
- **Alerte sécurité (spam / malwares SEO) :** lors de la recherche GitHub, de nombreux faux dépôts très étoilés (`*-trainer-guide`, `Adeptus-Battle-Forge`, `Adeptus-Army-Forge`, tous sans licence, sans vrai code source) circulent. **Ne jamais les cloner ni exécuter leurs binaires.**
