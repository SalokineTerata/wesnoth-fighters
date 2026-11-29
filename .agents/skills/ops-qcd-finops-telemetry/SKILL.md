---
name: ops-qcd-finops-telemetry
description: >-
  Use when auditing real Quality, Cost (Gemini tokens/tool calls by pole and model), and Delivery (Wall-Clock timing) from SQLite hook telemetry to generate objective QCD reports and DRA recommendations.
---

# Audit Forensique QCD & FinOps (Télémétrie SQLite Hooks)

## Procédure 0-Complaisance
1. Interroge `qcd_get_cycle_metrics` et `qa_get_build_verdict` (données capturées automatiquement par le Hook `PostToolUse` `telemetry_post_tool.py`, 0 auto-déclaration) en respectant la séparation des 2 versions uniques : **Produit** (`Wesnoth Fighters = v[Époque].[Cycle]` et ses `Stage #1, #2, ...`) vs **Studio** (`Studio = v[Majeur].[Mineur].[Patch]`).
2. Calcule et vérifie :
   - **Qualité** : Score exact du Facteur Limitant QA par `Stage #N` et final (sans aucune dilution par le 20/20 technique) + nombre de Vetos/Rebouclages.
   - **Coût (FinOps)** : Volume d'appels et tokens Gemini 4 par palier (`carbon`, `pro` / Neon, `flash` / Hydrogen) et par Pôle, détection des boucles stériles ou outils en erreur répétée.
   - **Délai (Wall-Clock)** : Temps net par phase (`PHASE_0` $\rightarrow$ `PHASE_6` et `DRA_1` $\rightarrow$ `DRA_4`).
3. Consigne l'audit officiel via `qcd_record_audit` et émets des propositions concrètes d'optimisation d'organisation vers `studio-dra-architect` via `dra_propose_evolution`.
