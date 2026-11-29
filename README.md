# ⚔️ Wesnoth Fighters = v1.1 (Époque 1 • Stage #4) — Wesnoth Fighters Studio (Studio = v2.1.2)

> **Jeu de combat 3D 1v1 moderne (Godot 4 Forward+, simulation déterministe à 60 Hz) dans l'univers de *The Battle for Wesnoth***, conçu et homologué par une usine logicielle multi-agents spécialisée (**6 Pôles • 28 Agents • 15 Skills • 16 Outils MCP • 4 Hooks Déterministes**).

---

## 🏆 Statut Release `v1.1` — Vertical Slice 3D Homologuée

- **Verdict Studio & QA Red Team (Build Stage #4)** : **HOMOLOGUÉE — `12.0 / 20`** *(Loi du Facteur Limitant `min(axes)`)*
- **Couverture QA** : **`5 / 5` domaines QA PASS**
  - **Technique & Perf (`qa-tech-perf-engine`)** : **`20.0 / 20` PASS** (`52/52` tests combat 60 Hz + `30/30` tests d'intégration Vertical Slice, `0.42 ms/frame`, 0 primitive BMesh, 0 erreur console)
  - **Visuel & DA (`qa-visual-art-critic`)** : **`12.0 / 20` PASS**
  - **Animation & Game Feel (`qa-animation-gamefeel`)** : **`12.5 / 20` PASS**
  - **Audio & UX (`qa-audio-ux`)** : **`12.5 / 20` PASS**
  - **Gameplay FGC (`qa-gameplay-fgc`)** : **`14.0 / 20` PASS**

---

## 🥊 Roster & Arène `v1.1`

- **Sir Konradin d'Elensefar** (*Épéiste de Weldyn*) — Combattant équilibré à l'épée royale, armure d'acier argenté et tabard Bleu/Or au blason du Sceptre de Feu.
- **Grashnak Brise-Crâne** (*Guerrier Orque du Nord*) — Cogneur lourd à couperet asymétrique entaillé, manteau de fourrure de loup des neiges et peintures de guerre.
- **Arène — Cour Royale de Weldyn (`stage_weldyn_courtyard`)** : Cour crépusculaire de forteresse avec dallage calcaire, herse de citadelle, braseros à flammes organiques et 4 bannières royales de Weldyn.

---

## 🎮 Contrôles — 100 % Manette Xbox First & Clavier P1/P2

**Wesnoth Fighters** est pensé nativement **Manette Xbox First**, tout en proposant un **Mode Démo (IA vs IA)** automatique au lancement (*Attract Mode*) et un **mapping Clavier P1/P2 entièrement configurable** depuis le menu Contrôles (`user://user_controls.json`).

| Action Combat / Menu | Bouton Manette Xbox | Rôle |
| :--- | :---: | :--- |
| **Déplacements / Saut / Garde** | **D-Pad / Stick Gauche** | Avancer, reculer (garde haute), s'accroupir (garde basse), sauter |
| **Coup Rapide (Light)** | **`X`** (Bleu) | Attaque rapide / jab |
| **Coup Médian (Medium)** | **`Y`** (Jaune) | Attaque intermédiaire / poke |
| **Coup Lourd (Heavy)** | **`B`** (Rouge) | Attaque puissante à fort impact |
| **Coup Spécial (Special)** | **`A`** (Vert) | Coup spécial / motion input (`236` / `623` / `214`) |
| **Choppe / Déchoppe (Throw)** | **`LB`** | Projection rapprochée & tech de choppe |
| **Macro Dash / Garde** | **`RB`** | Dash rapide / raccourci garde |
| **Provocation (Taunt)** | **`LT`** | Provocation en combat |
| **Super Art** | **`RT`** | Technique ultime (jauge max) |
| **Pause / Menu** | **`Menu (Start)`** | Pause du match & accès menu |
| **Reset Training** | **`View (Select)`** | Réinitialisation instantanée en mode Entraînement |

---

## 📸 Captures In-Game `v1.1` (Preuves QA Stage #4 — 1920×1080 Vulkan)

### Impact, Hit Spark & Drain HUD Esport
![Wesnoth Fighters v1.1 — Impact, Hit Spark & Drain HUD](studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png)

### Garde Active & Block Spark (`#5BA4FF`)
![Wesnoth Fighters v1.1 — Garde Active & Block Spark](studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png)

### Séquence Déterministe `Startup → Active → Recovery`
![Wesnoth Fighters v1.1 — Séquence Startup Active Recovery](studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png)

---

## 🚀 Démarrage Rapide

1. **Jouer à Wesnoth Fighters `v1.1`** (Godot Engine 4.7.2, 1920×1080) : double-cliquez sur [`JOUER_WESNOTH_FIGHTERS.bat`](JOUER_WESNOTH_FIGHTERS.bat).
2. **Visualiser le Cockpit Exécutif & l'Organigramme Interactif** : double-cliquez sur [`LANCER_COCKPIT.bat`](LANCER_COCKPIT.bat) $\rightarrow$ `http://127.0.0.1:8090/`.
3. **Certifier l'intégrité du Studio (Agents, Skills, Hooks, MCP, Cockpit, DRA)** : double-cliquez sur [`VERIFIER_STUDIO.bat`](VERIFIER_STUDIO.bat).
4. **Surveiller le Quota 100 % Gemini (`check_quota.bat`)** : lancez [`check_quota.bat`](check_quota.bat) pour la sentinelle continue ou `check_quota.bat --once` pour un contrôle ponctuel.

> **Note Pipeline 3D** : Les fichiers intermédiaires lourds (`assets_pipeline/sculpted_highpoly/`, `assets_pipeline/rigged_characters/`, `assets_pipeline/game_ready_glb/`, `*.blend`) sont exclus du dépôt Git et entièrement reproductibles à partir des scripts Python dans [`assets_pipeline/scripts/`](assets_pipeline/scripts/).

---

## 🏛️ Architecture de Wesnoth Fighters Studio (`Studio = v2.1.2`)

- **Règle de versionnage canonique (2 versions uniquement)** :
  - **Version Produit** : **`Wesnoth Fighters = v[Époque].[Cycle]`** *(ex. `v1.1` = Époque 1, validée après `Stage #1` → `Stage #4`)*
  - **Version Studio (Organisation DRA)** : **`Studio = v[Majeur].[Mineur].[Patch]`** *(actuellement `Studio = v2.1.2`)*

| Pôle | Rôle & Responsabilité | Agents |
| :--- | :--- | :---: |
| **Pôle 0A — Delivery** | Coordination Opérationnelle du cycle de build (0 code direct, 0 mutation org) | 1 |
| **Pôle 0B — DRA** | Amélioration Continue de l'Organisation (`.agents/org_staging/`, snapshots ZIP, 0 code jeu) | 1 |
| **Pôle 1 — Veille SOTA** | Autorité mondiale : Moteurs, 3D/Mixamo/IA-3D, IA Agentique 2026, Étalons FGC AAA | 4 |
| **Pôle 2 — Production** | Spécialistes : Lore, Concept/DA, Character 3D, Env/Props, Rig/Anim, Gameplay, Shaders/VFX, Audio, UI/HUD, Build | 10 |
| **Pôle 3 — QA Red Team** | Assurance Qualité Adversariale (Visuel AAA, Animation, Gameplay FGC, Tech 20/20 binaire, Audio/UX) — **Zéro Complaisance** | 5 |
| **Pôle 4 — Transverse** | QCD/FinOps (Hooks SQLite), Infra (PDG Gate), SecOps, Cybersécurité Pré-Public, DevOps GitHub (`main`), Vitrine Web, Cockpit BI Live | 7 |

---

## 🌿 Branche GitHub (`https://github.com/SalokineTerata/wesnoth-fighters`)

- **`main`** : **Wesnoth Fighters = `v1.1` (Époque 1 • Stage #4)** & **Wesnoth Fighters Studio (`Studio = v2.1.2`)** — branche principale unique et active.

---

## 📜 Licence, Crédits & Sécurité

- **Licence** : [`GPL-2.0-or-later`](LICENSE) *(identique à The Battle for Wesnoth)*.
- **Crédits & Attributions** : Voir [`CREDITS.md`](CREDITS.md) *(The Battle for Wesnoth, MakeHuman `hm08` CC0, KayKit Adventures Weapons CC0, Poly Haven CC0, AmbientCG CC0, Godot Engine MIT, Blender GPL)*.
- **Sécurité & Divulgation coordonnée** : Voir [`SECURITY.md`](SECURITY.md) — signalement exclusif via GitHub *Private Vulnerability Reporting*.
