#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Initialisation idempotente de la base SQLite Source de Vérité (studio_v2.db) et de org_version.json."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = STUDIO_ROOT / "studio" / "data"
DB_PATH = DATA_DIR / "studio_v2.db"
ORG_JSON = DATA_DIR / "org_version.json"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS studio_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pag_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    pole TEXT NOT NULL,
    owner_agent TEXT NOT NULL,
    target_version TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'HIGH',
    status TEXT NOT NULL DEFAULT 'TODO',
    origin TEXT NOT NULL DEFAULT 'PDG',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS adr_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    author_agent TEXT NOT NULL,
    decision_summary TEXT NOT NULL,
    chosen_stack TEXT NOT NULL,
    alternatives_json TEXT NOT NULL DEFAULT '[]',
    score_matrix_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'PROPOSED',
    doc_path TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assets_registry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    pipeline_stage TEXT NOT NULL DEFAULT 'CONCEPT',
    file_path TEXT NOT NULL,
    source_url TEXT NOT NULL DEFAULT '',
    license TEXT NOT NULL DEFAULT 'UNVERIFIED',
    polycount INTEGER NOT NULL DEFAULT 0,
    texture_res TEXT NOT NULL DEFAULT '',
    rig_profile TEXT NOT NULL DEFAULT '',
    owner_agent TEXT NOT NULL,
    forensic_passed INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'WIP',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS qa_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL,
    build_stage INTEGER NOT NULL DEFAULT 1,
    domain TEXT NOT NULL,
    reviewer_agent TEXT NOT NULL,
    criteria_json TEXT NOT NULL,
    limiting_criterion TEXT NOT NULL,
    limiting_score REAL NOT NULL,
    threshold_required REAL NOT NULL,
    verdict TEXT NOT NULL,
    evidence_paths_json TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL,
    veille_ticket_ref TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS qcd_audits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL,
    quality_score REAL NOT NULL,
    tech_gate_passed INTEGER NOT NULL,
    veto_count INTEGER NOT NULL DEFAULT 0,
    total_tool_calls INTEGER NOT NULL DEFAULT 0,
    pro_calls INTEGER NOT NULL DEFAULT 0,
    flash_calls INTEGER NOT NULL DEFAULT 0,
    wall_clock_seconds REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL,
    recommendations TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dra_evolutions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    author_agent TEXT NOT NULL,
    target_area TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PROPOSED',
    org_version_applied TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS telemetry_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp_utc TEXT NOT NULL,
    conversation_id TEXT NOT NULL,
    model_name TEXT NOT NULL,
    step_idx INTEGER NOT NULL DEFAULT 0,
    tool_name TEXT NOT NULL,
    status TEXT NOT NULL,
    error_msg TEXT NOT NULL DEFAULT '',
    args_preview TEXT NOT NULL DEFAULT ''
);
"""


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(DB_PATH))
    conn.executescript(SCHEMA_SQL)

    default_state = {
        "studio_name": "Wesnoth Fighters Studio",
        "org_version": "Org-v2.0.0",
        "active_version": "v1.1",
        "active_epoch": "1",
        "active_cycle": "1",
        "active_phase": "PHASE_0_PREFLIGHT",
        "studio_status": "INITIALIZED_READY",
        "quality_threshold_v1_1": "12.0",
        "model_policy": "100% Google Gemini (Pro/Neon souverain + Flash spécialistes)",
        "github_repo": "https://github.com/SalokineTerata/wesnoth-fighters",
        "github_branch": "main",
        "legacy_branches": "legacy/studio-v1-archive, legacy/rust-poc-2d",
    }
    for k, v in default_state.items():
        conn.execute(
            "INSERT OR IGNORE INTO studio_state (key, value, updated_at) VALUES (?, ?, ?)",
            (k, v, now),
        )

    seed_tasks = [
        (
            "PAG-V11-INFRA-01",
            "Audit Pré-Vol Infrastructure, GPU RTX 2060 & Runtimes",
            "Qualifier Godot, Blender headless (-b), Python 3.12+, FFmpeg, Git et la santé GPU RTX 2060 6 Go avant démarrage du Cycle v1.1.",
            "Pôle 4 — Transverse",
            "ops-infra-provisioning",
            "v1.1",
            "CRITICAL",
            "TODO",
            "Architecture Studio",
        ),
        (
            "PAG-V11-SECOPS-01",
            "Certification SecOps Initiale & Resynchronisation GitHub main",
            "Vérifier 0 fuite de secret/PAT, valider .gitignore, puis autoriser ops-devops-git-release à synchroniser Wesnoth Fighters Studio sur la branche main de wesnoth-fighters.",
            "Pôle 4 — Transverse",
            "ops-secops-compliance",
            "v1.1",
            "CRITICAL",
            "TODO",
            "Directive PDG",
        ),
        (
            "PAG-V11-VEILLE-ENGINE-ADR",
            "ADR-001 — Arbitrage Souverain Moteur de Jeu & Direction Visuelle LookDev",
            "Évaluer par matrice First-Principles (search_web obligatoire) Godot 4.7+ Forward+ vs Unreal Engine 5 vs Unity 6 vs Bevy et PBR Stylisé Fantasy (Granblue/SF6) vs Cel-Shading pur sous contrainte RTX 2060 6 Go VRAM et CI headless. Enregistrer l'ADR-001 via MCP.",
            "Pôle 1 — Veille & Autorité",
            "veille-game-engines-tech",
            "v1.1",
            "CRITICAL",
            "TODO",
            "Directive PDG",
        ),
        (
            "PAG-V11-VEILLE-3D-ADR",
            "ADR-002 — Arbitrage Souverain Pipeline 3D Personnages, Bibliothèques & Mocap (Mixamo / Hunyuan3D / TRELLIS)",
            "Benchmarker les sources d'assets haute fidélité (Mixamo, Sketchfab CC0, Poly Haven, Fab, Quaternius), les générateurs IA-to-3D (Hunyuan3D, TRELLIS), l'auto-rigging (Mixamo, UniRig) et le baking High->Low sous Blender headless. Enregistrer l'ADR-002 via MCP.",
            "Pôle 1 — Veille & Autorité",
            "veille-3d-assets-animation",
            "v1.1",
            "CRITICAL",
            "TODO",
            "Directive PDG",
        ),
        (
            "PAG-V11-VEILLE-AGENTIC-ADR",
            "ADR-003 — Benchmark IA Agentique 2026 & Feuille de Route DRA",
            "Auditer notre socle Rules/Skills/Hooks/MCP face aux standards 2026 (Eval-Driven Agents, Context Engineering, LLM-as-a-Judge multimodal) et émettre les 3 premières propositions d'amélioration DRA.",
            "Pôle 1 — Veille & Autorité",
            "veille-agentic-ai-sota",
            "v1.1",
            "HIGH",
            "TODO",
            "Directive PDG",
        ),
        (
            "PAG-V11-LORE-CONCEPT-01",
            "Bible Lore Wesnoth & Concept Arts 2D T-Pose des 2 Premiers Combattants",
            "Produire les fiches canoniques (Épéiste Loyaliste de Weldyn vs Guerrier Orque du Nord) et leurs Concept Arts 2D haute définition en A-Pose/T-Pose prêts pour le pipeline 3D Pro.",
            "Pôle 2 — Production",
            "dev-art-director-concept",
            "v1.1",
            "HIGH",
            "TODO",
            "Roadmap v1.1",
        ),
        (
            "PAG-V11-VERTICAL-SLICE-3D",
            "Vertical Slice 3D jouable (2 Combattants Riggués Mixamo + Arène Weldyn + Combat 60 Hz + Audio + HUD)",
            "Assembler le premier Vertical Slice v1.1 avec vrais personnages 3D haute qualité, animations Mocap retargetées, éclairage 3-points, gameplay 6 boutons 60 Hz, SFX/Musique et HUD Wesnoth, soumis à la Red Team QA Adversariale.",
            "Pôle 2 — Production",
            "dev-build-integrator",
            "v1.1",
            "HIGH",
            "TODO",
            "Roadmap v1.1",
        ),
    ]
    for ref, title, desc, pole, owner, ver, prio, status, origin in seed_tasks:
        conn.execute(
            """
            INSERT OR IGNORE INTO pag_tasks (
                ref, title, description, pole, owner_agent, target_version,
                priority, status, origin, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (ref, title, desc, pole, owner, ver, prio, status, origin, now, now),
        )

    conn.commit()
    conn.close()

    if not ORG_JSON.exists():
        org_meta = {
            "org_version": "Org-v2.0.0",
            "created_at": now,
            "updated_at": now,
            "poles_count": 6,
            "agents_count": 26,
            "skills_count": 14,
            "hooks_count": 4,
            "mcp_tools_count": 16,
            "history": [
                {
                    "version": "Org-v2.0.0",
                    "timestamp": now,
                    "reason": "Refonte complète Wesnoth Fighters Studio : 6 Pôles, 26 Agents spécialisés, séparation Delivery vs DRA, Pôle Veille Autorité Mondiale, Red Team QA Adversariale, MCO dégroupé (Infra/SecOps/DevOps/BI), Hooks déterministes & Cockpit Visuel Live.",
                }
            ],
        }
        ORG_JSON.write_text(json.dumps(org_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[OK] Base SQLite initialisée : {DB_PATH}")
    print(f"[OK] État organisationnel : {ORG_JSON}")


if __name__ == "__main__":
    init_db()
