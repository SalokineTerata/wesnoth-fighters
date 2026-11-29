---
name: dra-org-evolution-protocol
description: >-
  Use when executing the DRA (Continuous Organizational Improvement) workflow: analyzing QCD/QA bottlenecks, staging updates to rules/skills/agents/MCP/hooks in .agents/org_staging/, running offline certification tests, and promoting Studio v[Major].[Minor].[Patch] cold with ZIP rollback snapshots.
---

# Protocole DRA — Amélioration Continue de l'Organisation Agentique

## Règles Cardinales DRA
1. **Séparation stricte** : Jamais d'évolution d'organisation pendant un cycle de production actif ; préparation en Slow-Track dans `.agents/org_staging/`, promotion à froid uniquement entre deux cycles sous gouvernance `studio-dra-architect` (`gemini-4-carbon-high`).
2. **Nomenclature Unique (2 Versions Uniques)** :
   - Nom unique : **`Wesnoth Fighters Studio`**.
   - **Produit** : **`Wesnoth Fighters = v[Époque].[Cycle]`** (stages internes **`Stage #1`, `#2`, ...**, le dernier stage validé donnant naissance à la version).
   - **Studio (Organisation DRA)** : **`Studio = v[Majeur].[Mineur].[Patch]`** (sans préfixe `Org-` à l'affichage).
3. **Évolution pilotée par la preuve** : Chaque changement doit répondre à un constat chiffré de `ops-qcd-finops-auditor`, un Veto QA récurrent, une exigence sécurité ou une veille de `veille-agentic-ai-sota`.
4. **Contraintes Antigravity 2.0 strictes** :
   - Ne JAMAIS écrire l'outil déprécié `view_file` dans `tools:` d'un `agent.md` ; en revanche, déclarer explicitement `read_file` dans `tools:` dès qu'un sous-agent utilise une liste d'outils restreinte et doit lire des fichiers ou inspecter des captures `.png` multimodales (`qa-visual-art-critic`, `qa-animation-gamefeel`).
   - Maintenir chaque fichier Rule (`AGENTS.md`) strictement `< 24 KB`.
   - `plugin.json` ne doit contenir que des champs officiels reconnus.
5. **Certification Offline & Promotion Sécurisée** :
   - Lancer `python -X utf8 studio/scripts/dra_org_manager.py promote --bump <minor|patch> --reason "..."` (sauvegarde ZIP automatique dans `studio/data/org_snapshots/` avant application ; rollback instantané via `dra_org_manager.py rollback <zip>`).
   - Lancer `python -X utf8 studio/tests/verify_studio_v2.py` (`100 % PASS` exigé sur les agents, skills, rules, hooks, MCP, Cockpit `/qa-report`, verrous `studio_paused.lock` et nomenclature unique `Studio = v[Majeur].[Mineur].[Patch]`).
   - Régénérer le snapshot du Cockpit via `python -X utf8 studio/scripts/org_introspector.py` (`cockpit_refresh_snapshot`).
