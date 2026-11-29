---
name: pipeline-3d-character-sota
description: >-
  Use when sourcing, generating, cleaning, retopologizing, UV-unwrapping, baking, and surfacing 3D playable fighters in Wesnoth Fighters. Enforces professional 'Mon Tonneau' + Mixamo + Hunyuan3D/TRELLIS workflow and bans procedural BMesh primitives.
---

# Pipeline Character Art 3D Pro (Zéro Primitive — Standard AAA/AA)

## Règle Absolue
**INTERDICTION TOTALE** de créer un personnage par primitives scriptées (`create_cube`, `create_uvsphere`, `create_cone`). Bloqué mécaniquement par Hook `PreToolUse`.

## Les 7 Étapes Industrielles (Inspirées du workflow « Mon Tonneau » + SOTA 2026)
1. **Concept Art & Proportions (`dev-art-director-concept`)** :
   - Image 2D haute définition en **T-Pose / A-Pose** symétrique, vue entière tête-aux-pieds, fond neutre, éclairage plat.
2. **Acquisition du Maillage Haute Fidélité (2 Voies Autorisées)** :
   - **Voie A — Sourcing & Kitbashing Pro** : Modèles humanoïdes de qualité pro (Mixamo Characters, Sketchfab CC0/CC-BY, Quaternius, OpenGameArt) adaptés et habillés aux couleurs de Wesnoth.
   - **Voie B — IA Image-to-3D SOTA** : Génération depuis le Concept Art via **Hunyuan3D-2/3** ou **Microsoft TRELLIS** (export `.glb` haute densité dans `assets_pipeline/sculpted_highpoly/`).
3. **Validation Blockout & Échelle** :
   - Hauteur canonique : **1.80 m** (humain/elfe), **1.45 m** (nain), **2.05 m** (orque). Pieds posés exactement à `Y = 0.0`, origine entre les pieds, regard vers `+Z` (ou `-Z` selon convention moteur).
4. **Retopologie Low-Poly Propre (Blender `-b`)** :
   - Budget : **15 000 à 35 000 triangles** par combattant (edge loops propres autour des épaules, coudes, genoux, taille pour déformation sans pincement).
5. **Dépliage UV & Texel Density** :
   - Zéro chevauchement d'UV involontaire, coutures cachées (intérieur bras/jambes/dos), marge (*padding*) ≥ 4 px à 2048×2048.
6. **Baking High $\rightarrow$ Low** :
   - Projection **Normal Map**, **Ambient Occlusion**, **Curvature/Cavity** pour capturer le relief de l'armure, des muscles et des plis sans exploser le polycount.
7. **Surfacing PBR Stylisé & Export `.glb`** :
   - Cartes `Albedo`, `Normal`, `Roughness`, `Metallic`, `AO` (2048×2048) avec patine narrative (métal brossé, cuir usé, blason de faction Wesnoth).
   - Export final dans `assets_pipeline/game_ready_glb/<fighter_id>.glb`, contrôle via `asset_audit_forensic` et enregistrement via `asset_register`.
