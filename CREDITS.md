# Crédits & Attributions (`CREDITS.md`)

**Wesnoth Fighters** est un projet libre dérivé de l'univers de *The Battle for Wesnoth*, distribué sous licence **`GPL-2.0-or-later`** (voir [`LICENSE`](LICENSE)).  
Conformément aux exigences de traçabilité du studio (`asset_list` / SecOps), chaque source externe et outil utilisé est crédité ci-dessous avec sa licence exacte.

---

## 1. Univers & Propriété Intellectuelle de Référence

- ***The Battle for Wesnoth*** — Univers, lore, factions (Loyalistes de Weldyn, Orques du Nord / Northerners) et filiation libre sous licence **`GPL-2.0-or-later`** ([wesnoth.org](https://www.wesnoth.org/)).  
  *Wesnoth Fighters est un jeu de combat indépendant s'inscrivant dans la lignée libre de The Battle for Wesnoth.*

---

## 2. Assets 3D, Textures PBR & Matériaux (`CC0`)

| Ressource / Fournisseur | Usage dans `Wesnoth Fighters` (`v1.1`) | Licence |
| :--- | :--- | :---: |
| **MakeHuman (`hm08`)** | Base anatomique humanoïde des combattants `CHAR-3D-SWORDSMAN-WELDYN` (*Sir Konradin d'Elensefar*) et `CHAR-3D-GRUNT-NORTHERNER` (*Grashnak Brise-Crâne*) | **`CC0`** |
| **KayKit Adventures Weapons** | Armes et accessoires 3D utilisés comme base d'équipement des combattants | **`CC0`** |
| **Poly Haven** (`stone_tiles_02`, `castle_brick_01`, `metal_plate`, `rough_linen`) | Textures PBR 2K des combattants et de l'arène `STAGE-3D-WELDYN-COURTYARD` (*Cour d'Honneur de la Citadelle de Weldyn*) | **`CC0`** |
| **AmbientCG** | Matériaux et textures PBR complémentaires | **`CC0`** |

---

## 3. Assets 2D, Animations & Audio Internes du Studio

- **Concepts 2D (`CONCEPT-2D-SWORDSMAN-WELDYN`, `CONCEPT-2D-GRUNT-NORTHERNER`, `CONCEPT-2D-STAGE-WELDYN`)** : créés en interne par le studio (`CC0-Studio-Internal` / `GPL-2.0-or-later`).
- **Bibliothèque d'animations 60 Hz (`ANIM-LIB-V11-HUMANOID`)** : `game/assets/characters/humanoid_bonemap.tres` et `FighterAnimator3D.gd`, générés via rig analytique 2-Bone IK et `SkeletonProfileHumanoid` (`CC0-Studio-Internal` / `GPL-2.0-or-later`).
- **Pack Audio FGC (`AUDIO-PACK-V11-FGC`)** : `game/assets/audio/audio_pack_manifest.json` (11 SFX Combat/UI + thème musical *Weldyn Courtyard*), générés en interne par synthèse DSP Python + normalisation FFmpeg (`CC0-Studio-DSP` / `GPL-2.0-or-later`).
- **Arène 3D (`STAGE-3D-WELDYN-COURTYARD`)** : `game/assets/stages/stage_weldyn_courtyard.glb` (`CC0-Studio-PBR` / `GPL-2.0-or-later`).

---

## 4. Moteur, Outils de Production & Pipeline

- **Godot Engine `4.7.2`** — Moteur de jeu temps réel Forward+ (`MIT`)
- **Blender `5.2.2 LTS`** — Modélisation, surfacing PBR, rigging & animation headless (`GPL`)
- **FFmpeg `8.1.1`** — Normalisation et encodage audio (`LGPL` / `GPL`)
- **Python `3.12.10`** — Scripts de pipeline, serveur MCP, télémétrie et cockpit local (`PSF`)
