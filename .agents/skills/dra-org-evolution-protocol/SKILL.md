---
name: dra-org-evolution-protocol
description: >-
  Use when executing the DRA (Continuous Organizational Improvement) workflow: analyzing QCD/QA bottlenecks, staging updates to rules/skills/agents/MCP/hooks in .agents/org_staging/, running offline certification tests, and promoting Org-vX.Y.Z cold with ZIP rollback snapshots.
---

# Protocole DRA — Amélioration Continue de l'Organisation Agentique

## Règles Cardinales DRA
1. **Séparation stricte** : Jamais d'évolution d'organisation pendant un cycle de production actif ; préparation en Slow-Track dans `.agents/org_staging/`, promotion à froid uniquement entre deux cycles sous gouvernance `studio-dra-architect` (`gemini-4-carbon-high`).
2. **Évolution pilotée par la preuve** : Chaque changement doit répondre à un constat chiffré de `ops-qcd-finops-auditor`, un Veto QA récurrent, une exigence sécurité ou une veille de `veille-agentic-ai-sota`.
3. **Contraintes Antigravity 2.0 strictes** :
   - Ne JAMAIS écrire l'outil déprécié `view_file` dans `tools:` d'un `agent.md` ; en revanche, déclarer explicitement `read_file` dans `tools:` dès qu'un sous-agent utilise une liste d'outils restreinte et doit lire des fichiers ou inspecter des captures `.png` multimodales (`qa-visual-art-critic`, `qa-animation-gamefeel`).
   - Maintenir chaque fichier Rule (`AGENTS.md`) strictement `< 24 KB`.
   - `plugin.json` ne doit contenir que des champs officiels reconnus.
4. **Certification Offline & Promotion Sécurisée** :
   - Lancer `python studio/scripts/dra_org_manager.py promote --bump minor --reason "..."` (sauvegarde ZIP automatique dans `studio/data/org_snapshots/` avant application ; rollback instantané via `dra_org_manager.py rollback <zip>`).
   - Lancer `python studio/tests/verify_studio_v2.py` (`100 % PASS` exigé sur les agents, skills, rules, hooks, MCP, Cockpit `/qa-report` et `Org-vX.Y.Z`).
   - Régénérer le snapshot du Cockpit via `python studio/scripts/org_introspector.py` (`cockpit_refresh_snapshot`).
