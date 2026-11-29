---
name: techart-stylized-shaders-vfx
description: >-
  Use when building real-time stylized PBR or Toon shaders, 3-point fighter lighting, ACES tonemapping, Rim lighting, and combat VFX (hit sparks, weapon trails, projectiles) in Godot 4 Forward+.
---

# Tech Art : Shaders PBR Stylisés, Éclairage & VFX de Combat

## LookDev Moderne (Calibre AA/AAA sur RTX 2060)
1. **Éclairage 3-Points des Combattants** :
   - *Key Light* directionnelle chaude/neutre (ombres propres PCF/Soft).
   - *Fill Light* douce complémentaire (jamais de noirs bouchés illisibles).
   - *Rim Light* arrière dédiée pour découper instantanément la silhouette du combattant sur l'arène.
2. **Post-Processing Maîtrisé** :
   - Tonemapping **ACES Filmic** (exposition calibrée `0.95–1.05`).
   - Bloom/Glow **subtil** uniquement sur les sources émissives (magie, étincelles d'impact — jamais de halo plastique sur la peau).
3. **VFX de Combat Lisibles** :
   - Distinction chromatique immédiate : **Hit normal** (or/blanc), **Block/Garde** (bleu/bouclier), **Counter-Hit** (rouge écarlate + flash 2f), **Super** (zoom caméra + fond assombri).
   - Pooling d'objets pour projectiles et particules (0 allocation GC en plein match).
