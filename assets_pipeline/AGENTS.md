# 🎨 RULES LOCALES — PIPELINE ASSETS 3D & AUDIO (`assets_pipeline/`)

1. **Zéro Primitive Procédurale** : Tout script Python créant un personnage via `bmesh.ops.create_cube`, `create_uvsphere`, `create_cone` ou `primitive_*_add` est **interdit** et bloqué par Hook `PreToolUse`.
2. **Chaîne Obligatoire « Mon Tonneau » + SOTA 2026** :
   - `concepts/` : Concept Art 2D T-Pose/A-Pose validé par `dev-art-director-concept`.
   - `raw_sources/` : Sources CC0 / Mixamo / Poly Haven / Hunyuan3D / TRELLIS traçables.
   - `sculpted_highpoly/` : High-Poly détaillé.
   - `game_ready_glb/` : Low-Poly optimisé (15k–35k tris/combattant) + UV sans étirement + Normal/AO/Curvature bakés + textures PBR 2048×2048 + rig humanoïde standardisé.
3. **Traçabilité Licence** : Tout asset importé ou généré DOIT être enregistré via `asset_register` avec sa source et sa licence vérifiée par `ops-secops-compliance`.
4. **Blender Exclusivement Headless** : Toujours exécuter Blender avec `-b` / `--background` (verrouillé par Hook).
