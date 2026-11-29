# ADR-003 — Benchmark IA Agentique SOTA 2026, Audit Forensique `Org-v2.0.0` & Feuille de Route DRA (`Org-v2.1.0`)

- **Référence** : `ADR-003` (Ticket PAG : `PAG-V11-VEILLE-AGENTIC-ADR`)
- **Statut** : `ACCEPTED` (Feuille de route DRA Slow-Track pour promotion à froid post-`v1.1`)
- **Catégorie** : `Agentic Architecture, Governance, Evals & FinOps`
- **Auteur** : `veille-agentic-ai-sota` (Pôle 1 — Veille & Autorité Technologique Mondiale)
- **Date** : 2026-11-22
- **Version Organisation Auditée** : `Org-v2.0.0` $\rightarrow$ Cible `Org-v2.1.0`

---

## 1. Contexte & Posture d'Audit (Zéro Complaisance)

L'architecture `Org-v2.0.0` de *Wesnoth Fighters Studio* a posé des fondations solides par rapport à la v1 (6 pôles, 26 agents spécialisés, séparation Delivery vs DRA, verrous serveur MCP sur `qa_submit_review`, hooks déterministes et SQLite `studio_v2.db`). Toutefois, conformément au principe de rejet absolu du biais de complaisance, une organisation agentique non auditée face à l'état de l'art 2026 dérive vers des angles morts silencieux.

Cet ADR présente :
1. Une synthèse des standards d'ingénierie multi-agents 2025–2026 (`search_web` sourcé).
2. Un **audit forensique sans concession** du socle réel `Org-v2.0.0` (`.agents/`, `studio/mcp/`, `studio/scripts/`, `studio/tests/`, `studio_v2.db`).
3. Une **matrice décisionnelle chiffrée** arbitrant l'évolution vers `Org-v2.1.0`.
4. **3 propositions d'évolution DRA ciblées** (`DRA-V210-01` à `DRA-V210-03`) enregistrées en base SQLite.

---

## 2. Synthèse SOTA Ingénierie Multi-Agents (2025–2026)

| Pilier SOTA 2026 | Références & Pratiques Industrielles Vérifiées | Enseignement Direct pour le Studio |
| :--- | :--- | :--- |
| **1. Deterministic Guardrails (`PreToolUse`/`PostToolUse` & Fail-Closed)** | L'industrie (Claude Code, Cursor, runtimes MCP sécurisés) établit que les règles en Markdown/prompts sont **probabilistes** et cèdent sous la pression de boucles complexes ou d'injections indirectes. Les hooks OS exécutés hors fenêtre de contexte doivent être **fail-closed** (bloquer en cas d'erreur/timeout), canoniser les chemins et prévenir les contournements par sous-agents ou commandes shell. | Toute séparation des pouvoirs (Invariant 2) et interdiction technique (Invariant 4) non encodée dans un hook déterministe fail-closed reste poreuse. |
| **2. Context Engineering & Progressive Disclosure** | Les travaux d'Anthropic (*Effective Context Engineering*, *Building Effective Agents*) montrent la dégradation attentionnelle (*Context Rot*) lorsque les prompts initiaux ou définitions d'outils saturent le contexte. Recommandations : prompts système minimalistes, chargement progressif (`SKILL.md`), chargement différé des schémas d'outils, persistance sur disque/DB, et vigilance sur la fragmentation aux frontières de handoff multi-agents. | Conserver les `AGENTS.md` légers (`< 12 KB`), mais normaliser des contrats de handoff inter-agents ultra-compacts (ID SQLite + artefact + critère binaire) pour éviter la perte de contexte sur 26 agents. |
| **3. Eval-Driven Development (EDD) & Trajectory Eval** | Convergence Anthropic / OpenAI (Promptfoo) / Google ADK / OTel + OpenInference : le test entrée-sortie ne suffit plus face à la décroissance composée ($p^k$). On évalue la **trajectoire complète** (séquence d'outils, boucles stériles, respect des invariants) sur un jeu **Golden Adversarial (~100 scénarios ou suite ciblée CI)** avant et après chaque évolution. | `verify_studio_v2.py` vérifie le câblage statique, mais ne dispose d'aucune évaluation de trajectoire ni de cas Golden Adversarial QA/SecOps. |
| **4. Multimodal LLM-as-a-Judge Anti-Complaisance** | La littérature 2025–2026 identifie 4 biais majeurs des juges VLM : *Perceptual Judgment Bias* (suivre le texte du producteur plutôt que l'image), *Self-Bias*, *Position Bias* et *Verbosity Bias*. Mitigations SOTA : **Pairwise A/B Blind** avec **Position Swapping** $(A,B) \leftrightarrow (B,A)$, **CoT perceptuel factuel avant verdict**, panel hétérogène/séparation stricte producteur-juge. | La notation absolue sur 20 sans image de référence côte-à-côte ni CoT perceptuel préalable expose `qa-visual-art-critic` et `qa-animation-gamefeel` au biais perceptuel. |
| **5. Spec MCP 2025/2026 & FinOps Tiered Routing** | La spec MCP intègre `annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`), `outputSchema` (`structuredContent`) et `elicitation`. Côté FinOps, les routeurs modernes distinguent 3 paliers (**Frontier/Pro** pour architecture/QA critique, **Mid**, **Flash/Budget** pour exécution rapide) et mesurent le **cost-per-completed-task** via des conventions de télémétrie unifiées (OTel GenAI). | Sans classification exacte des identifiants modèles réels en base et sans attribution par cycle/pôle, le pilotage FinOps est aveugle. |

---

## 3. Audit Forensique Factuel de `Org-v2.0.0` (Preuves Observées)

### 3.1 Acquis Solides Validés sur Disque
- **Hygiène Contexte & Rules** : `AGENTS.md` (6 137 octets, 25,6 % du plafond 24 000 octets), `assets_pipeline/AGENTS.md` (1 048 o), `game/AGENTS.md` (970 o), `studio/qa/AGENTS.md` (782 o) — total cumulé = **8 937 octets** (`< 12 KB`), 14 `SKILL.md` modulaires (977 à 2 527 o).
- **Moindre Privilège & Anti-Conflit** : 26 agents audités via `org_introspector.py` (`7` en modèle `pro`, `19` en modèle `flash`), **0** usage interdit de `read_file`/`view_file` dans `tools:`, `studio-ops-coordinator` physiquement privé de `write_file`/`edit_file`.
- **Certification Statique & Infra** : `python -X utf8 studio/tests/verify_studio_v2.py` passe à **100 % PASS** (agents, skills, rules, 4 hooks, 16 outils MCP, Cockpit HTTP `200 OK`, DRA status `Org-v2.0.0`).
- **Verrous Serveur QA** : `qa_submit_review` applique `min(criteria)` côté serveur, isole la QA technique (`20/20` binaire) dans `qa_get_build_verdict`, et crée automatiquement un ticket `PAG-VETO-*` vers `veille-3d-assets-animation` sur VETO visuel/animation.

### 3.2 Failles Critiques & Écarts SOTA Détectés (`Org-v2.0.0`)

1. **[CRITIQUE — BUG FINOPS] Cécité Totale de `qcd_get_cycle_metrics` sur les Modèles Antigravity Réels**
   - **Preuve SQLite (`studio/data/studio_v2.db`, table `telemetry_events`)** : les identifiants `model_name` réellement émis par Antigravity sont `gemini-4-hydrogen-tiered-xhigh` (50 appels), `gemini-4-hydrogen-tiered-high` (61 appels) et `gemini-4-argon-medium` (32 appels).
   - **Preuve Code (`studio/mcp/wesnoth_v2_mcp_server.py`)** : `qcd_get_cycle_metrics` compte les appels Frontier via `LOWER(model_name) LIKE '%pro%' OR LOWER(model_name) LIKE '%neon%'`.
   - **Constat Live** : `qcd_get_cycle_metrics(version="v1.1")` retourne **`pro_or_neon_calls: 0`** et **`flash_or_other_calls: 136`** ! **100 % des appels Frontier/Hydrogen (111/143 événements) sont comptabilisés en Flash**, falsifiant la métrique FinOps. De plus, `telemetry_post_tool.py` n'enregistre ni `active_version`, ni `active_phase`, ni `agent_name`, et `qcd_get_cycle_metrics` ne filtre pas par cycle.

2. **[CRITIQUE — SÉPARATION DES POUVOIRS & HOOKS] Hooks `PreToolUse` Fail-Open, Absence de Scope Protection & Contournements Possibles**
   - **Preuve Code (`.agents/hooks/guard_code_and_art_integrity.py`)** :
     - Échec **fail-open** (`except Exception: allow()`).
     - **Zéro contrôle de périmètre (Scope Protection)** alors que `studio-dra-architect/agent.md` revendique `hooks: PreToolUse (anti-secrets, scope protection)` et que l'Invariant 2 interdit à la QA ou au DRA de modifier `game/`, et au Production de modifier `.agents/` ou `studio/mcp/`.
     - Le blocage anti-primitives BMesh ne scanne que `/assets_pipeline/` et `/game/` pour `.py` et ignore `bpy.ops.mesh.primitive_plane_add`, `primitive_torus_add`, `primitive_monkey_add`, `bmesh.ops.create_grid`.
   - **Preuve Code (`.agents/hooks/guard_command_safety.py`)** : Ne bloque pas `blender -b --python-expr "..."` embarquant des primitives BMesh ni la réécriture de fichiers protégés via redirection shell.
   - **Preuve Code (`studio/scripts/dra_org_manager.py`)** : `promote()` copie uniquement `agents/`, `skills/`, `hooks/`, `plugins/` et `hooks.json`. Il **omet `AGENTS.md` (Rules), `studio/mcp/` et `studio/tests/`**, n'exécute pas `verify_studio_v2.py` comme gate bloquante pré-promotion et ne met pas à jour les compteurs de `org_version.json`.

3. **[HAUTE PRIORITÉ — QA MULTIMODALE] Absence de Pairwise A/B Blind, d'Intégrité Image Serveur et Sous-Dotation Modèle**
   - **Preuve Code (`studio/mcp/wesnoth_v2_mcp_server.py`)** : `qa_submit_review` valide uniquement qu'un fichier image existe et dépasse `1024` octets. Comme démontré dans `verify_studio_v2.py` (`b"\x89PNG..." + b"\x00"*2048`), une image noire, vide ou de résolution minuscule passe la barrière serveur. Aucune vérification de résolution minimale (`>= 1280×720`) ni de variance/entropie pixel (OpenCV/PIL déjà présents en Python 3.12).
   - **Preuve Agent (`.agents/agents/qa-visual-art-critic/agent.md`, `.agents/agents/qa-animation-gamefeel/agent.md`)** :
     - Notation absolue sur 20 exposée au *Perceptual Judgment Bias* et *Position Bias*, sans protocole **Pairwise A/B Blind + Position Swapping** contre des captures étalons FGC AAA (`FGC_AAA_BENCHMARK_V1_1.md`) ni CoT perceptuel imposé avant le score.
     - `qa-animation-gamefeel` est en `recommended_model: flash` malgré son rôle d'inspection multimodale critique des déformations de rig/animation.
     - `qa-visual-art-critic/agent.md` contient une référence obsolète `(via read_file)` dans sa `description` alors que `read_file` est banni des `tools:` d'agents.

4. **[MOYENNE PRIORITÉ — EDD & SPEC MCP 2026] Absence de Trajectory/Golden Evals & de `outputSchema`/`annotations` MCP**
   - **Preuve Code (`studio/tests/verify_studio_v2.py`)** : Tests structurels et RPC unitaires uniquement — aucune suite **Golden Adversarial** validant qu'un build défectueux provoque réellement un `VETO`, ni d'audit des trajectoires d'outils.
   - **Preuve Code (`studio/mcp/wesnoth_v2_mcp_server.py`)** : `TOOLS_SPEC` n'expose ni `annotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`), ni `outputSchema` JSON conforme à la spec MCP 2025/2026.

---

## 4. Matrice Décisionnelle Pondérée (Arbitrage `Org-v2.1.0`)

Critères pondérés sur 10 : **Sécurité & Invariants (30 %)**, **Fiabilité QA Anti-Complaisance (25 %)**, **Exactitude FinOps & Observabilité (20 %)**, **Hygiène Contexte & Coût Token (15 %)**, **Maintenabilité DRA Slow-Track (10 %)**.

| Option Stratégique | Sécurité & Invariants (30 %) | QA Anti-Complaisance (25 %) | FinOps & Observabilité (20 %) | Contexte & Coût Token (15 %) | Maintenabilité DRA (10 %) | **Score Pondéré (/10)** | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Option A — Statu Quo `Org-v2.0.0`** (Prompts + tests statiques actuels) | 5,5 | 6,0 | 2,0 | 7,5 | 5,0 | **5,18 / 10** | **Rejeté** (Cécité FinOps 100 %, Hooks fail-open sans scope) |
| **Option B — Fusion vers 8 Agents Généralistes** (Réduction drastique des rôles) | 6,0 | 4,5 | 6,5 | 8,5 | 6,0 | **6,10 / 10** | **Rejeté** (Perte séparation Prod/QA/Veille, dilution d'expertise 3D/FGC) |
| **Option C — Hybride SOTA `Org-v2.1.0`** (26 rôles conservés + Hooks Fail-Closed + FinOps OTel + QA Pairwise Blind + EDD) | **9,5** | **9,5** | **9,5** | **8,5** | **9,0** | **9,28 / 10** | **RETENU (Souverain)** |

### Justification de l'Arbitrage (Option C)
Contrairement aux pipelines conversationnels génériques où Anthropic recommande de rester à 1–3 agents, un studio de jeu vidéo 3D (Concept 2D, Rigging Mixamo, Shaders Godot, Combat 60 Hz, Audio, Red Team QA) exige une séparation stricte Producteur / Critique / Gouvernance pour éviter les conflits d'intérêts et l'auto-validation. **L'Option C** conserve la puissance du découpage en 6 Pôles tout en colmatant ses 4 failles structurelles par du déterminisme pur (Hooks + MCP + EDD).

---

## 5. Feuille de Route DRA (`Org-v2.1.0` — Slow-Track Hors Cycle `v1.1`)

Conformément à l'**Invariant 11** et à la règle de non-interruption (**Invariant 12**), aucune modification de `.agents/` n'est appliquée pendant le cycle actif `v1.1`. Les 3 propositions suivantes sont enregistrées via `dra_propose_evolution` pour préparation dans `.agents/org_staging/` et promotion à froid avant `v1.2` :

1. **`DRA-V210-01` — Correction FinOps Télémétrie (`hydrogen`/`argon`), Enrichissement SQLite & Passage `qa-animation-gamefeel` en `pro`**
   - *Cible* : `studio/mcp/wesnoth_v2_mcp_server.py`, `.agents/hooks/telemetry_post_tool.py`, `studio/scripts/init_studio_db.py`, `.agents/agents/qa-animation-gamefeel/agent.md`.
   - *Mesure de succès* : `qcd_get_cycle_metrics` distingue exactement Frontier (`hydrogen|pro|neon|ultra`) vs Flash (`argon|flash`), isole par `active_version`, calcule le taux d'erreurs et `cost-per-task`, et certifie 100 % des agents QA visuels/animation en `pro`.

2. **`DRA-V210-02` — Durcissement Déterministe Fail-Closed, Scope Protection (Invariant 2) & Complétude `dra_org_manager.py`**
   - *Cible* : `.agents/hooks/guard_code_and_art_integrity.py`, `.agents/hooks/guard_command_safety.py`, `studio/scripts/dra_org_manager.py`.
   - *Mesure de succès* : Fail-closed sur hooks critiques ; blocage élargi des primitives (`primitive_plane_add`, `primitive_torus_add`, `create_grid`, `--python-expr`) ; matrice de scope vérifiée en tests unitaires ; `dra_org_manager.py promote` gère `AGENTS.md`/`studio/mcp/`/`studio/tests/`, exige `verify_studio_v2.py` `PASS` avant promotion et met à jour `org_version.json`.

3. **`DRA-V210-03` — QA Multimodale Pairwise A/B Blind, Intégrité Image Serveur, Spec MCP 2026 & EDD Golden Adversarial**
   - *Cible* : `studio/mcp/wesnoth_v2_mcp_server.py`, `.agents/skills/qa-adversarial-visual-audit/SKILL.md`, `.agents/agents/qa-visual-art-critic/agent.md`, `studio/tests/verify_studio_v2.py` (+ `studio/tests/eval_studio_agents.py`).
   - *Mesure de succès* : `qa_submit_review` rejette toute image `< 1280×720` ou uniforme/noire via PIL/OpenCV ; `TOOLS_SPEC` déclare `annotations` et `outputSchema` MCP ; protocole Pairwise A/B Blind + Position Swapping + CoT perceptuel intégré à la QA ; retrait de `(via read_file)` dans `qa-visual-art-critic` ; suite EDD Golden Adversarial exécutable en CI locale.
