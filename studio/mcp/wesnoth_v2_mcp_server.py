#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Serveur MCP officiel — Wesnoth Fighters Studio (Stdio JSON-RPC 2.0, 0 dépendance externe).
Expose 16 outils déterministes avec verrous anti-complaisance côté serveur :
- Loi du Facteur Limitant calculée en dur côté serveur dans qa_submit_review.
- Preuve visuelle (.png réel existant sur disque) obligatoire pour les reviews artistiques/animation.
- Auto-création d'un ticket de coresponsabilité Pôle Veille sur tout VETO artistique/animation.
- Audit forensique AST/GLB anti-primitives dans asset_audit_forensic.
- Garde déterministe studio_paused.lock (Invariant 8) bloquant toute mutation si PAUSED_QUOTA_GEMINI.
"""

import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

_CODE_ROOT = Path(__file__).resolve().parents[2]
_ENV_ROOT = os.environ.get("WESNOTH_STUDIO_ROOT", "").strip()
STUDIO_ROOT = Path(_ENV_ROOT) if _ENV_ROOT else _CODE_ROOT
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
SCRIPTS_DIR = _CODE_ROOT / "studio" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

MUTATION_TOOLS = {
    "studio_set_phase",
    "pag_add_task",
    "pag_update_task",
    "adr_register_decision",
    "asset_register",
    "asset_audit_forensic",
    "qa_submit_review",
    "qcd_record_audit",
    "dra_propose_evolution",
}


def _resolve_studio_root() -> Path:
    env_root = os.environ.get("WESNOTH_STUDIO_ROOT", "").strip()
    return Path(env_root) if env_root else STUDIO_ROOT


def _check_pause_lock(tool_name: str):
    if tool_name not in MUTATION_TOOLS:
        return None
    lock_file = _resolve_studio_root() / "studio" / "data" / "studio_paused.lock"
    if not lock_file.exists():
        return None
    meta = {}
    try:
        loaded = json.loads(lock_file.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            meta = loaded
    except Exception:
        meta = {}
    return {
        "ok": False,
        "error": "STUDIO_PAUSED_QUOTA_GEMINI",
        "tool": tool_name,
        "reason": meta.get("reason") or "Studio en pause déterministe (studio_paused.lock actif).",
        "gemini_resets_utc": meta.get("gemini_resets_utc"),
        "quota_source": meta.get("quota_source"),
    }


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def get_conn():
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


TOOLS_SPEC = [
    {
        "name": "studio_get_state",
        "description": "Retourne l'état courant complet du studio (version, phase, org_version, compteurs PAG/ADR/QA/Assets).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "studio_set_phase",
        "description": "Met à jour la phase active, la version cible ou le statut opérationnel dans studio_v2.db.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "active_phase": {"type": "string"},
                "active_version": {"type": "string"},
                "studio_status": {"type": "string"},
            },
        },
    },
    {
        "name": "pag_list_tasks",
        "description": "Liste les tâches du Plan d'Action Global (PAG) avec filtres optionnels (status, target_version, owner_agent, pole).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "target_version": {"type": "string"},
                "owner_agent": {"type": "string"},
                "pole": {"type": "string"},
            },
        },
    },
    {
        "name": "pag_add_task",
        "description": "Crée une nouvelle tâche structurée dans le PAG SQLite.",
        "inputSchema": {
            "type": "object",
            "required": ["ref", "title", "description", "pole", "owner_agent", "target_version"],
            "properties": {
                "ref": {"type": "string"},
                "title": {"type": "string"},
                "description": {"type": "string"},
                "pole": {"type": "string"},
                "owner_agent": {"type": "string"},
                "target_version": {"type": "string"},
                "priority": {"type": "string"},
                "origin": {"type": "string"},
            },
        },
    },
    {
        "name": "pag_update_task",
        "description": "Met à jour le statut (TODO, IN_PROGRESS, BLOCKED, DONE) ou la description d'une tâche PAG par sa ref.",
        "inputSchema": {
            "type": "object",
            "required": ["ref", "status"],
            "properties": {
                "ref": {"type": "string"},
                "status": {"type": "string"},
                "description": {"type": "string"},
            },
        },
    },
    {
        "name": "adr_register_decision",
        "description": "Enregistre un Architecture Decision Record (ADR) officiel du Pôle Veille avec matrice chiffrée des alternatives.",
        "inputSchema": {
            "type": "object",
            "required": ["ref", "title", "category", "author_agent", "decision_summary", "chosen_stack"],
            "properties": {
                "ref": {"type": "string"},
                "title": {"type": "string"},
                "category": {"type": "string"},
                "author_agent": {"type": "string"},
                "decision_summary": {"type": "string"},
                "chosen_stack": {"type": "string"},
                "alternatives": {"type": "array", "items": {"type": "string"}},
                "score_matrix": {"type": "object"},
                "status": {"type": "string"},
                "doc_path": {"type": "string"},
            },
        },
    },
    {
        "name": "adr_list_decisions",
        "description": "Liste tous les ADR technologiques enregistrés par le Pôle Veille.",
        "inputSchema": {
            "type": "object",
            "properties": {"category": {"type": "string"}, "status": {"type": "string"}},
        },
    },
    {
        "name": "asset_register",
        "description": "Enregistre ou met à jour un asset (3D, Concept, Animation, Audio, Shader) dans le registre traçable avec source et licence SecOps.",
        "inputSchema": {
            "type": "object",
            "required": ["asset_code", "name", "category", "file_path", "license", "owner_agent"],
            "properties": {
                "asset_code": {"type": "string"},
                "name": {"type": "string"},
                "category": {"type": "string"},
                "pipeline_stage": {"type": "string"},
                "file_path": {"type": "string"},
                "source_url": {"type": "string"},
                "license": {"type": "string"},
                "polycount": {"type": "integer"},
                "texture_res": {"type": "string"},
                "rig_profile": {"type": "string"},
                "owner_agent": {"type": "string"},
                "status": {"type": "string"},
            },
        },
    },
    {
        "name": "asset_list",
        "description": "Liste les assets enregistrés avec filtrage optionnel par category ou status.",
        "inputSchema": {
            "type": "object",
            "properties": {"category": {"type": "string"}, "status": {"type": "string"}},
        },
    },
    {
        "name": "asset_audit_forensic",
        "description": "Audite de manière déterministe un fichier asset (.glb/.png/.ogg) et les scripts de assets_pipeline/ (présence, taille, en-tête glTF, 0 primitive BMesh).",
        "inputSchema": {
            "type": "object",
            "required": ["asset_code"],
            "properties": {"asset_code": {"type": "string"}},
        },
    },
    {
        "name": "qa_submit_review",
        "description": "Soumet une recette QA Adversariale. VERROUS SERVEUR : calcule en dur min(criteria) (Loi du Facteur Limitant), exige un fichier image réel pour visual/animation, et crée automatiquement un ticket de coresponsabilité Veille en cas de VETO.",
        "inputSchema": {
            "type": "object",
            "required": ["version", "domain", "reviewer_agent", "criteria", "summary"],
            "properties": {
                "version": {"type": "string"},
                "build_stage": {"type": "integer"},
                "domain": {"type": "string", "description": "visual | animation | gameplay | technical | audio_ux"},
                "reviewer_agent": {"type": "string"},
                "criteria": {"type": "object", "description": "Dictionnaire {critere: note_sur_20}"},
                "threshold_required": {"type": "number"},
                "evidence_paths": {"type": "array", "items": {"type": "string"}},
                "summary": {"type": "string"},
            },
        },
    },
    {
        "name": "qa_get_build_verdict",
        "description": "Calcule le verdict consolidé sans dilution d'une version : filtre binaire Tech 20/20 + Note Qualité = min strict des domaines non-techniques.",
        "inputSchema": {
            "type": "object",
            "required": ["version"],
            "properties": {"version": {"type": "string"}},
        },
    },
    {
        "name": "qcd_get_cycle_metrics",
        "description": "Extrait les métriques forensiques Qualité / Coût (appels par modèle/outil depuis Hooks PostToolUse) / Délai pour une version.",
        "inputSchema": {
            "type": "object",
            "properties": {"version": {"type": "string"}},
        },
    },
    {
        "name": "qcd_record_audit",
        "description": "Enregistre un audit QCD officiel de clôture de cycle dans studio_v2.db.",
        "inputSchema": {
            "type": "object",
            "required": ["version", "recommendations"],
            "properties": {
                "version": {"type": "string"},
                "wall_clock_seconds": {"type": "number"},
                "recommendations": {"type": "string"},
            },
        },
    },
    {
        "name": "dra_propose_evolution",
        "description": "Enregistre une proposition d'amélioration continue organisationnelle DRA (rules, skills, agents, MCP, hooks).",
        "inputSchema": {
            "type": "object",
            "required": ["ref", "title", "author_agent", "target_area", "hypothesis"],
            "properties": {
                "ref": {"type": "string"},
                "title": {"type": "string"},
                "author_agent": {"type": "string"},
                "target_area": {"type": "string"},
                "hypothesis": {"type": "string"},
            },
        },
    },
    {
        "name": "cockpit_refresh_snapshot",
        "description": "Régénère immédiatement cockpit/data/studio_snapshot.json à partir de SQLite et de l'introspection live de .agents/.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def call_tool(name: str, args: dict):
    conn = get_conn()
    cur = conn.cursor()
    now = utcnow()
    try:
        if name == "studio_get_state":
            st = {r["key"]: r["value"] for r in cur.execute("SELECT key, value FROM studio_state").fetchall()}
            counts = {
                "pag_open": cur.execute("SELECT COUNT(*) FROM pag_tasks WHERE status != 'DONE'").fetchone()[0],
                "pag_done": cur.execute("SELECT COUNT(*) FROM pag_tasks WHERE status = 'DONE'").fetchone()[0],
                "adrs": cur.execute("SELECT COUNT(*) FROM adr_decisions").fetchone()[0],
                "assets": cur.execute("SELECT COUNT(*) FROM assets_registry").fetchone()[0],
                "qa_reviews": cur.execute("SELECT COUNT(*) FROM qa_reviews").fetchone()[0],
                "qa_vetos": cur.execute("SELECT COUNT(*) FROM qa_reviews WHERE verdict = 'VETO'").fetchone()[0],
                "telemetry_events": cur.execute("SELECT COUNT(*) FROM telemetry_events").fetchone()[0],
            }
            return {"state": st, "counts": counts}

        if name == "studio_set_phase":
            for k in ("active_phase", "active_version", "studio_status"):
                if k in args and args[k]:
                    cur.execute(
                        "INSERT INTO studio_state (key, value, updated_at) VALUES (?, ?, ?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                        (k, str(args[k]), now),
                    )
            ver_row = cur.execute("SELECT value FROM studio_state WHERE key='active_version'").fetchone()
            cur_ver = str(args.get("active_version") or (ver_row[0] if ver_row else "v1.1"))
            start_key = f"cycle_start_utc_{cur_ver}"
            if not cur.execute("SELECT 1 FROM studio_state WHERE key = ?", (start_key,)).fetchone():
                # Si la version a déjà des tâches/événements, prendre le premier horodatage connu, sinon now
                min_ts_row = cur.execute(
                    "SELECT MIN(ts) FROM ("
                    "  SELECT MIN(created_at) AS ts FROM pag_tasks WHERE target_version = ? "
                    "  UNION ALL SELECT MIN(created_at) AS ts FROM qa_reviews WHERE version = ?"
                    ") WHERE ts IS NOT NULL",
                    (cur_ver, cur_ver),
                ).fetchone()
                start_ts = (min_ts_row[0] if (min_ts_row and min_ts_row[0]) else now)
                cur.execute(
                    "INSERT INTO studio_state (key, value, updated_at) VALUES (?, ?, ?)",
                    (start_key, start_ts, now),
                )
            cur.execute(
                "INSERT INTO studio_state (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (f"cycle_last_phase_utc_{cur_ver}", now, now),
            )
            conn.commit()
            try:
                import importlib
                import org_introspector
                importlib.reload(org_introspector)
                org_introspector.build_snapshot(write_file=True)
            except Exception:
                pass
            return {"ok": True, "updated": {k: args[k] for k in ("active_phase", "active_version", "studio_status") if k in args}}

        if name == "pag_list_tasks":
            sql = "SELECT * FROM pag_tasks WHERE 1=1"
            params = []
            for field in ("status", "target_version", "owner_agent", "pole"):
                if args.get(field):
                    sql += f" AND {field} = ?"
                    params.append(args[field])
            sql += " ORDER BY id ASC"
            return {"tasks": [dict(r) for r in cur.execute(sql, params).fetchall()]}

        if name == "pag_add_task":
            cur.execute(
                """
                INSERT INTO pag_tasks (ref, title, description, pole, owner_agent, target_version, priority, status, origin, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'TODO', ?, ?, ?)
                """,
                (
                    args["ref"], args["title"], args["description"], args["pole"],
                    args["owner_agent"], args["target_version"],
                    args.get("priority", "HIGH"), args.get("origin", "Studio Agent"), now, now,
                ),
            )
            conn.commit()
            return {"ok": True, "id": cur.lastrowid, "ref": args["ref"]}

        if name == "pag_update_task":
            if args.get("description"):
                cur.execute(
                    "UPDATE pag_tasks SET status = ?, description = ?, updated_at = ? WHERE ref = ?",
                    (args["status"], args["description"], now, args["ref"]),
                )
            else:
                cur.execute(
                    "UPDATE pag_tasks SET status = ?, updated_at = ? WHERE ref = ?",
                    (args["status"], now, args["ref"]),
                )
            conn.commit()
            return {"ok": cur.rowcount > 0, "ref": args["ref"], "status": args["status"]}

        if name == "adr_register_decision":
            cur.execute(
                """
                INSERT INTO adr_decisions (
                    ref, title, category, author_agent, decision_summary, chosen_stack,
                    alternatives_json, score_matrix_json, status, doc_path, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(ref) DO UPDATE SET
                    title=excluded.title, decision_summary=excluded.decision_summary,
                    chosen_stack=excluded.chosen_stack, alternatives_json=excluded.alternatives_json,
                    score_matrix_json=excluded.score_matrix_json, status=excluded.status, doc_path=excluded.doc_path
                """,
                (
                    args["ref"], args["title"], args["category"], args["author_agent"],
                    args["decision_summary"], args["chosen_stack"],
                    json.dumps(args.get("alternatives", []), ensure_ascii=False),
                    json.dumps(args.get("score_matrix", {}), ensure_ascii=False),
                    args.get("status", "ACCEPTED"), args.get("doc_path", ""), now,
                ),
            )
            conn.commit()
            return {"ok": True, "ref": args["ref"], "status": args.get("status", "ACCEPTED")}

        if name == "adr_list_decisions":
            sql = "SELECT * FROM adr_decisions WHERE 1=1"
            params = []
            for f in ("category", "status"):
                if args.get(f):
                    sql += f" AND {f} = ?"
                    params.append(args[f])
            sql += " ORDER BY id DESC"
            return {"adrs": [dict(r) for r in cur.execute(sql, params).fetchall()]}

        if name == "asset_register":
            cur.execute(
                """
                INSERT INTO assets_registry (
                    asset_code, name, category, pipeline_stage, file_path, source_url,
                    license, polycount, texture_res, rig_profile, owner_agent, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(asset_code) DO UPDATE SET
                    name=excluded.name, pipeline_stage=excluded.pipeline_stage, file_path=excluded.file_path,
                    source_url=excluded.source_url, license=excluded.license, polycount=excluded.polycount,
                    texture_res=excluded.texture_res, rig_profile=excluded.rig_profile,
                    status=excluded.status, updated_at=excluded.updated_at
                """,
                (
                    args["asset_code"], args["name"], args["category"],
                    args.get("pipeline_stage", "GAME_READY"), args["file_path"],
                    args.get("source_url", ""), args["license"], int(args.get("polycount", 0)),
                    args.get("texture_res", ""), args.get("rig_profile", ""),
                    args["owner_agent"], args.get("status", "READY_FOR_QA"), now, now,
                ),
            )
            conn.commit()
            return {"ok": True, "asset_code": args["asset_code"]}

        if name == "asset_list":
            sql = "SELECT * FROM assets_registry WHERE 1=1"
            params = []
            for f in ("category", "status"):
                if args.get(f):
                    sql += f" AND {f} = ?"
                    params.append(args[f])
            sql += " ORDER BY id DESC"
            return {"assets": [dict(r) for r in cur.execute(sql, params).fetchall()]}

        if name == "asset_audit_forensic":
            row = cur.execute("SELECT * FROM assets_registry WHERE asset_code = ?", (args["asset_code"],)).fetchone()
            if not row:
                return {"passed": False, "errors": [f"Asset introuvable dans le registre : {args['asset_code']}"]}
            errors = []
            fpath = Path(row["file_path"])
            if not fpath.is_absolute():
                fpath = STUDIO_ROOT / fpath
            if not fpath.exists():
                errors.append(f"Fichier absent sur disque : {fpath}")
            else:
                size = fpath.stat().st_size
                if size < 1024:
                    errors.append(f"Fichier suspicieusement vide ({size} octets)")
                if fpath.suffix.lower() == ".glb":
                    magic = fpath.read_bytes()[:4]
                    if magic != b"glTF":
                        errors.append("En-tête binaire GLB invalide (attendu b'glTF')")
            if row["license"] in ("", "UNVERIFIED", "UNKNOWN"):
                errors.append("Licence non vérifiée : validation SecOps obligatoire")
            # Vérification AST anti-primitives sur assets_pipeline/
            prim_rx = re.compile(r"\b(bmesh\.ops\.create_(?:cube|uvsphere|icosphere|cone)|bpy\.ops\.mesh\.primitive_(?:cube|uv_sphere|cone|cylinder)_add)\b")
            for pyf in (STUDIO_ROOT / "assets_pipeline").rglob("*.py"):
                if prim_rx.search(pyf.read_text(encoding="utf-8", errors="ignore")):
                    errors.append(f"Primitives BMesh interdites détectées dans {pyf.relative_to(STUDIO_ROOT)}")
            passed = len(errors) == 0
            cur.execute(
                "UPDATE assets_registry SET forensic_passed = ?, updated_at = ? WHERE asset_code = ?",
                (1 if passed else 0, now, args["asset_code"]),
            )
            conn.commit()
            return {"asset_code": args["asset_code"], "passed": passed, "errors": errors}

        if name == "qa_submit_review":
            domain = str(args["domain"]).lower().strip()
            criteria = args.get("criteria") or {}
            if not isinstance(criteria, dict) or not criteria:
                return {"ok": False, "error": "criteria doit être un dictionnaire non vide {critere: note_sur_20}."}

            evidence = args.get("evidence_paths") or []
            # VERROU ANTI-COMPLAISANCE #1 : Preuve image réelle obligatoire pour visual / animation
            if domain in ("visual", "animation"):
                valid_imgs = []
                for ep in evidence:
                    p = Path(ep) if Path(ep).is_absolute() else (STUDIO_ROOT / ep)
                    if p.exists() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and p.stat().st_size > 1024:
                        valid_imgs.append(str(ep))
                if not valid_imgs:
                    return {
                        "ok": False,
                        "error": (
                            "VERROU MCP ANTI-COMPLAISANCE (INVARIANT 6) : Impossible de soumettre une review "
                            f"'{domain}' sans au moins une capture image réelle (>1 Ko) existante sur disque dans evidence_paths."
                        ),
                    }

            # VERROU ANTI-COMPLAISANCE #2 : Loi du Facteur Limitant calculée en dur côté serveur !
            numeric_criteria = {k: max(0.0, min(20.0, float(v))) for k, v in criteria.items()}
            limiting_criterion = min(numeric_criteria, key=lambda k: numeric_criteria[k])
            limiting_score = round(numeric_criteria[limiting_criterion], 2)

            if domain == "technical":
                threshold = 20.0
                verdict = "PASS" if limiting_score >= 20.0 else "VETO"
            else:
                threshold = float(args.get("threshold_required", 12.0))
                verdict = "PASS" if limiting_score >= threshold else "VETO"

            # VERROU ANTI-COMPLAISANCE #3 : Coresponsabilité automatique Pôle Veille sur VETO visuel/anim
            veille_ticket_ref = ""
            if verdict == "VETO" and domain in ("visual", "animation"):
                stage_n = int(args.get("build_stage", 1))
                veille_ticket_ref = f"PAG-VETO-{args['version'].upper().replace('.', '')}-S{stage_n}-{domain.upper()}"
                cur.execute(
                    """
                    INSERT OR IGNORE INTO pag_tasks (
                        ref, title, description, pole, owner_agent, target_version,
                        priority, status, origin, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'CRITICAL', 'TODO', ?, ?, ?)
                    """,
                    (
                        veille_ticket_ref,
                        f"[CORESPONSABILITÉ VEILLE] Veto QA {domain} ({limiting_score}/20 sur {limiting_criterion})",
                        f"Rebouclage obligatoire Pôle Veille (Invariant 5) suite au Veto de {args['reviewer_agent']} : {args['summary']}",
                        "Pôle 1 — Veille & Autorité",
                        "veille-3d-assets-animation",
                        args["version"],
                        f"Auto-Veto MCP ({args['reviewer_agent']})",
                        now,
                        now,
                    ),
                )

            cur.execute(
                """
                INSERT INTO qa_reviews (
                    version, build_stage, domain, reviewer_agent, criteria_json,
                    limiting_criterion, limiting_score, threshold_required, verdict,
                    evidence_paths_json, summary, veille_ticket_ref, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    args["version"], int(args.get("build_stage", 1)), domain, args["reviewer_agent"],
                    json.dumps(numeric_criteria, ensure_ascii=False),
                    limiting_criterion, limiting_score, threshold, verdict,
                    json.dumps(evidence, ensure_ascii=False), args["summary"], veille_ticket_ref, now,
                ),
            )
            conn.commit()
            return {
                "ok": True,
                "review_id": cur.lastrowid,
                "domain": domain,
                "limiting_criterion": limiting_criterion,
                "limiting_score": limiting_score,
                "threshold_required": threshold,
                "verdict": verdict,
                "veille_ticket_ref": veille_ticket_ref,
            }

        if name == "qa_get_build_verdict":
            ver = args["version"]
            rows = [dict(r) for r in cur.execute(
                "SELECT * FROM qa_reviews WHERE version = ? ORDER BY id DESC", (ver,)
            ).fetchall()]
            latest_by_domain = {}
            for r in rows:
                if r["domain"] not in latest_by_domain:
                    latest_by_domain[r["domain"]] = r
            tech = latest_by_domain.get("technical")
            tech_passed = bool(tech and tech["verdict"] == "PASS" and tech["limiting_score"] >= 20.0)
            non_tech = [r for d, r in latest_by_domain.items() if d != "technical"]
            if non_tech:
                worst = min(non_tech, key=lambda x: x["limiting_score"])
                global_quality_score = worst["limiting_score"]
                limiting_domain = worst["domain"]
                limiting_criterion = worst["limiting_criterion"]
                any_veto = any(r["verdict"] == "VETO" for r in non_tech)
            else:
                global_quality_score = 0.0
                limiting_domain = "none"
                limiting_criterion = "none"
                any_veto = True
            overall = "HOMOLOGUE" if (tech_passed and not any_veto and len(non_tech) > 0) else "REJET_VETO"
            return {
                "version": ver,
                "overall_verdict": overall,
                "tech_gate_passed": tech_passed,
                "global_quality_score_no_dilution": global_quality_score,
                "limiting_domain": limiting_domain,
                "limiting_criterion": limiting_criterion,
                "latest_by_domain": latest_by_domain,
            }

        if name == "qcd_get_cycle_metrics":
            ver = args.get("version") or (cur.execute("SELECT value FROM studio_state WHERE key='active_version'").fetchone() or ["v1.1"])[0]
            qa_verdict = call_tool("qa_get_build_verdict", {"version": ver})
            tot_calls = cur.execute("SELECT COUNT(*) FROM telemetry_events").fetchone()[0]
            err_calls = cur.execute("SELECT COUNT(*) FROM telemetry_events WHERE status != 'OK'").fetchone()[0]
            carbon_calls = cur.execute("SELECT COUNT(*) FROM telemetry_events WHERE LOWER(model_name) LIKE '%carbon%'").fetchone()[0]
            pro_calls = cur.execute("SELECT COUNT(*) FROM telemetry_events WHERE LOWER(model_name) NOT LIKE '%carbon%' AND (LOWER(model_name) LIKE '%pro%' OR LOWER(model_name) LIKE '%neon%' OR LOWER(model_name) LIKE '%xhigh%')").fetchone()[0]
            flash_calls = max(0, tot_calls - carbon_calls - pro_calls)
            vetos = cur.execute("SELECT COUNT(*) FROM qa_reviews WHERE version = ? AND verdict = 'VETO'", (ver,)).fetchone()[0]
            return {
                "version": ver,
                "quality_score": qa_verdict["global_quality_score_no_dilution"],
                "tech_gate_passed": qa_verdict["tech_gate_passed"],
                "overall_verdict": qa_verdict["overall_verdict"],
                "veto_count": vetos,
                "telemetry": {
                    "total_tool_calls": tot_calls,
                    "error_calls": err_calls,
                    "carbon_dra_calls": carbon_calls,
                    "pro_or_neon_calls": pro_calls,
                    "flash_or_other_calls": flash_calls,
                },
            }

        if name == "qcd_record_audit":
            m = call_tool("qcd_get_cycle_metrics", {"version": args["version"]})
            ver = args["version"]
            cur.execute(
                "INSERT INTO studio_state (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (f"cycle_end_utc_{ver}", now, now),
            )
            cur.execute(
                """
                INSERT INTO qcd_audits (
                    version, quality_score, tech_gate_passed, veto_count,
                    total_tool_calls, pro_calls, flash_calls, wall_clock_seconds,
                    status, recommendations, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    args["version"], m["quality_score"], 1 if m["tech_gate_passed"] else 0,
                    m["veto_count"], m["telemetry"]["total_tool_calls"],
                    m["telemetry"]["pro_or_neon_calls"], m["telemetry"]["flash_or_other_calls"],
                    float(args.get("wall_clock_seconds", 0.0)), m["overall_verdict"],
                    args["recommendations"], now,
                ),
            )
            conn.commit()
            try:
                import importlib
                import org_introspector
                importlib.reload(org_introspector)
                org_introspector.build_snapshot(write_file=True)
            except Exception:
                pass
            return {"ok": True, "audit_id": cur.lastrowid, "metrics": m}

        if name == "dra_propose_evolution":
            cur.execute(
                """
                INSERT INTO dra_evolutions (ref, title, author_agent, target_area, hypothesis, status, created_at)
                VALUES (?, ?, ?, ?, ?, 'PROPOSED', ?)
                ON CONFLICT(ref) DO UPDATE SET title=excluded.title, hypothesis=excluded.hypothesis
                """,
                (args["ref"], args["title"], args["author_agent"], args["target_area"], args["hypothesis"], now),
            )
            conn.commit()
            return {"ok": True, "ref": args["ref"]}

        if name == "cockpit_refresh_snapshot":
            import org_introspector
            snap = org_introspector.build_snapshot(write_file=True)
            return {"ok": True, "generated_at_utc": snap["generated_at_utc"], "kpis": snap["summary_kpis"]}

        return {"ok": False, "error": f"Outil MCP inconnu : {name}"}
    finally:
        conn.close()


def handle_tools_call(tname: str, targs: dict):
    pause_err = _check_pause_lock(tname)
    if pause_err is not None:
        return pause_err
    return call_tool(tname, targs)


def handle_rpc(req: dict):
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params", {}) or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "wesnoth-studio-v2-mcp", "version": "2.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SPEC}}
    if method == "tools/call":
        tname = params.get("name", "")
        targs = params.get("arguments", {}) or {}
        res = handle_tools_call(tname, targs)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}]},
        }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main():
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_rpc(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=True) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": str(exc)}}
            sys.stdout.write(json.dumps(err, ensure_ascii=True) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
