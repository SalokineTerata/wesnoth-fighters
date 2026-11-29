# 🏛️ Architecture Complète — Wesnoth Fighters Studio (`Studio = v[Majeur].[Mineur].[Patch]`)

## 1. Ruptures Fondamentales par Rapport à la v1
1. **Éradication définitive du bricolage 3D procédural** : Hook `PreToolUse` bloquant mécaniquement `bmesh.ops.create_cube/sphere/cone` et `primitive_*_add`. Pipeline industriel imposé : Concept 2D T-Pose $\rightarrow$ Sourcing Pro (Mixamo / Sketchfab CC0 / Poly Haven / Quaternius) ou Image-to-3D SOTA (Hunyuan3D / TRELLIS) $\rightarrow$ Retopologie + UV + Baking High$\rightarrow$Low Blender headless $\rightarrow$ Rigging & Mocap Mixamo $\rightarrow$ Retargeting `SkeletonProfileHumanoid`.
2. **Pôle Veille érigé en Autorité Technologique Mondiale** : 4 spécialistes SOTA (`veille-3d-assets-animation`, `veille-game-engines-tech`, `veille-agentic-ai-sota`, `veille-fgc-market-benchmark`) arbitrant par **ADR chiffrés** et coresponsables en cas de Veto QA.
3. **Pôle Production démultiplié en 10 Métiers** : Fini les 2 généralistes surchargés — chaque discipline (Lore, Concept/DA, Character Art, Env/Props, Rig/Anim, Gameplay 60 Hz, Shaders/VFX, Audio, UI/HUD, Build) dispose de son spécialiste et de ses Skills.
4. **Pôle QA Adversariale (5 Red Team) + Verrous Serveur Anti-Complaisance** :
   - Preuve visuelle `.png` existante obligatoire dans `qa_submit_review`.
   - **Loi du Facteur Limitant** (`min(axes)`) calculée en dur côté serveur MCP.
   - Filtre binaire Technique (`20/20` ou KO) totalement découplé de la note artistique.
   - Création automatique d'un ticket de coresponsabilité Pôle Veille sur tout Veto artistique ou animation.
5. **MCO Dégroupé en 4 Rôles Propres** : Infra Provisioning (`PDG_APPROVAL_REQUIRED`), SecOps & Licences (CVE + Anti-Secrets), DevOps GitHub (`main`), Cockpit BI & Quota Sentinel.
6. **Séparation Nette Delivery (`studio-ops-coordinator`) vs DRA (`studio-dra-architect`)** : La fabrication des builds (**`Wesnoth Fighters = v[Époque].[Cycle]`**, découpée en stages `Stage #1`, `#2`, …) ne se mélange jamais avec l'évolution de l'organisation (**`Studio = v[Majeur].[Mineur].[Patch]`**, staging, tests offline, snapshot ZIP, promotion à froid).
7. **Cockpit Visuel Live (`http://127.0.0.1:8090/`)** : Introspection directe de `.agents/` + SQLite `studio_v2.db` (organigramme interactif, inspecteur d'agent, flux Dual-Track, QA, ADR, Assets, télémétrie Hooks).
