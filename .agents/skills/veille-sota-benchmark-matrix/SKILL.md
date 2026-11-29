---
name: veille-sota-benchmark-matrix
description: >-
  Use when evaluating game engines, 3D asset libraries, AI-to-3D generators, rigging/mocap tools, or rendering pipelines from first principles to produce an authoritative Architecture Decision Record (ADR) for Wesnoth Fighters Studio.
---

# Veille SOTA & Matrice d'Arbitrage First-Principles

## Objectif
Fournir des décisions technologiques irréfutables, sourcées par `search_web`, adaptées au matériel réel du studio (**GPU RTX 2060 6 Go VRAM, Windows, CI headless**) et orientées qualité visuelle AAA/AA.

## Procédure Obligatoire
1. **Recherche Factuelle Live (`search_web`)** : Comparer au minimum 3 solutions SOTA actuelles (ex : Moteurs `Godot 4.7+ Forward+` vs `Unreal Engine 5` vs `Unity 6` vs `Bevy` ; Pipeline 3D `Mixamo + Sketchfab/PolyHaven CC0 + Hunyuan3D/TRELLIS + Blender Baking` vs `Sculpt manuel` vs `Procédural`).
2. **Grille de Notation Pondérée (/20)** :
   - Fidélité visuelle & qualité d'animation AAA/AA (**35 %**)
   - Compatibilité RTX 2060 6 Go VRAM & automatisation CLI/headless (**25 %**)
   - Rapidité de production en studio agentique (**15 %**)
   - Licences propres & zéro risque juridique (`MIT`, `CC0`, `Apache-2.0`, `Mixamo ToS`) (**15 %**)
   - Maturité de l'écosystème & pérennité (**10 %**)
3. **Critères d'Élimination Directe** :
   - Tout pipeline reposant sur la modélisation de personnages en primitives BMesh Python est **rejeté d'office**.
   - Tout outil saturant > 5.5 Go VRAM en dev ou bloquant les tests automatisés headless reçoit une pénalité bloquante.
4. **Enregistrement Officiel (ADR)** :
   - Rédiger `docs/adr/ADR-XXX-<slug>.md` (Contexte, Options comparées, Tableau chiffré, Décision, Risques & Plan de migration).
   - Enregistrer dans SQLite via l'outil MCP `adr_register_decision`.
