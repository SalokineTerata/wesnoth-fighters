---
name: veille-agentic-ai-patterns
description: >-
  Use when researching 2026 multi-agent engineering best practices (Antigravity 2.0 Rules/Skills/Hooks/MCP, Context Engineering, Eval-Driven Agents, anti-complacency LLM judges) to feed DRA organizational improvements.
---

# État de l'Art Ingénierie IA Agentique (2026)

## Principes Architecturaux de Référence
1. **Deterministic Guardrails > Prompt Wishes** : Tout invariant critique (anti-primitives 3D, anti-fuite secrets, anti-dilution QA, Blender headless) DOIT être verrouillé par un **Hook `PreToolUse`** ou un **verrou serveur MCP**, jamais uniquement dans un prompt.
2. **Progressive Disclosure & Context Hygiene** :
   - `AGENTS.md` racine < 12 KB (limite Antigravity : 24 KB).
   - Rules hiérarchiques locales (`game/AGENTS.md`, `assets_pipeline/AGENTS.md`, `studio/qa/AGENTS.md`).
   - Procédures métier déportées dans `.agents/skills/*/SKILL.md` (chargées uniquement quand pertinentes).
   - Requêtes structurées SQLite/MCP (`pag_list_tasks`) au lieu de lire des Markdown géants.
3. **Worker Context Isolation** : Chaque sous-agent reçoit une mission concise, des IDs SQLite/fichiers exacts et retourne un résumé structuré.
4. **Adversarial & Multimodal Evals** : Les agents QA visuels inspectent de vraies images `.png` et sont jugés sur le Facteur Limitant (`min(axes)`), calculé côté serveur MCP.
5. **Eval-Driven Org Upgrades (DRA)** : Toute modification de l'organisation dans `.agents/org_staging/` passe obligatoirement `python studio/tests/verify_studio_v2.py` avant promotion à froid.
