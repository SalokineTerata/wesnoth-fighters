---
name: audio-sfx-music-pipeline
description: >-
  Use when sourcing CC0/libre SFX and fantasy battle music, normalizing audio levels with FFmpeg, configuring audio buses, and integrating combat sound feedback without clipping.
---

# Pipeline Audio, SFX & Musique FGC

## Exigences Sonores
1. **Architecture de Bus Audio** : `Master` (limiteur `-1 dBTP`) $\leftarrow$ `Music` (`-8 dB`), `SFX` (`-2 dB`), `Voice` (`-1 dB`), `UI` (`-4 dB`).
2. **Palette SFX Minimale Obligatoire** :
   - Whiff (léger/lourd), Hit Impact (léger/moyen/lourd/counter), Guard Block (acier/magie), Throw & Tech Break, Footsteps, Special Cast, Super Activation, K.O. Impact, Announcer, Navigation UI.
3. **Anti-Répétition** : Variation de pitch (`0.95–1.05`) et banque de 2–3 variantes par coup léger.
4. **Normalisation & Licences** : Normalisation loudness via `ffmpeg`, format `.ogg` (musiques) et `.wav`/`.ogg` (SFX courts), licence vérifiée et inscrite dans `asset_register`.
