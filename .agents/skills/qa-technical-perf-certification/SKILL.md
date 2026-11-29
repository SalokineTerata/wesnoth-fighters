---
name: qa-technical-perf-certification
description: >-
  Use when running automated headless engine tests, Godot .godot/imported/ cache freshness checks, 60 FPS / VRAM / RAM endurance profiling, forensic GLB asset verification, and launcher/build smoke tests.
---

# Certification QA Technique, Performance & Intégrité Build

## Prérequis Binaire (20/20 ou KO Direct)
1. **Fraîcheur Obligatoire du Cache d'Import Godot (`.godot/imported/`)** :
   - Après toute régénération ou copie d'un fichier `.glb` / `.png` dans `game/assets/`, `godot_console.exe --headless --path game --import` DOIT avoir été exécuté **avant** les captures QA et les tests.
   - Vérifier systématiquement sur disque que `mtime(game/.godot/imported/<asset>*.scn) >= mtime(game/assets/**/<asset>.glb)` (idem pour `.ctex`). Tout cache `.scn` plus ancien que son `.glb` source entraîne un **VETO TECHNIQUE immédiat (`0/20`)** car les captures afficheraient un ancien modèle périmé.
2. **Tests Automatisés Headless** : 100 % des suites unitaires et d'intégration passées (`test_combat_60hz.gd`, `test_vertical_slice_integration.gd` — code retour `0`, zéro erreur/exception console).
3. **Budget Temps Réel 60 Hz (RTX 2060)** :
   - Temps moyen par tick simulation < `8 ms`, budget total frame < `16.66 ms` (60 FPS constants).
   - Endurance 300–600+ frames sans fuite RAM ni pic GC.
4. **Intégrité Forensique Assets** : Exécuter `asset_audit_forensic` sur chaque `.glb` livré (0 primitive BMesh dans les scripts, polycount dans budget, UVs présentes).
5. **Lanceurs & Versionnage** : Vérifier que `JOUER_WESNOTH_FIGHTERS.bat` démarre proprement et que la version produit **`Wesnoth Fighters = v[Époque].[Cycle]`** (ainsi que son **`Stage #1, #2, ...`** évalué) est cohérente partout.
6. **Soumission MCP** : Enregistrer via `qa_submit_review` (`domain="technical"`, `version="v[Époque].[Cycle]"`, `build_stage=<N>`). La note technique est un filtre d'admission binaire qui **ne se moyenne jamais** avec la QA Artistique.
