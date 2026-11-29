---
name: pipeline-3d-environment-props
description: >-
  Use when building 3D Wesnoth fighting stages (Weldyn, Ur-Knal, Aethenwood, Ashen Marsh), weapons, and arena props with real PBR materials (Poly Haven, AmbientCG, CC0), LODs, and fighting-game foreground clarity.
---

# Pipeline Environnements, Arènes & Armes 3D

## Standards de Fabrication d'Arène FGC
1. **Lisibilité du Plan de Combat (Priorité #1)** :
   - Contraste de luminance garanti entre les combattants (premier plan net) et l'arrière-plan (valeurs légèrement désaturées + brume atmosphérique / *depth of field* subtil).
   - Sol plat, repères visuels discrets pour juger les distances (*footsies* / spacing).
2. **Matériaux PBR Réels** :
   - Sourcer des textures PBR CC0 haute résolution sur **Poly Haven** et **AmbientCG** (pierre taillée de Weldyn, basalte et lave d'Ur-Knal, mousse et écorce d'Aethenwood).
3. **Armes & Props** :
   - Modélisation / sourcing haute qualité + UV propres + Baking Normal/AO + point d'ancrage (`BoneAttachment3D`) exact au niveau de la paume.
4. **Performance & Licences** :
   - Budget total par arène : ≤ 120 000 triangles visibles, ≤ 80 draw calls, collisions propres, 100 % licences vérifiées via `asset_register`.
