#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hook SessionStart : Injecte l'état live réel de studio_v2.db au démarrage de session."""

import json
import sqlite3
import sys
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
ORG_JSON = STUDIO_ROOT / "studio" / "data" / "org_version.json"


def main():
    try:
        _ = sys.stdin.read()
    except Exception:
        pass

    org_version = "Org-v2.0.0"
    if ORG_JSON.exists():
        try:
            org_version = json.loads(ORG_JSON.read_text(encoding="utf-8")).get("org_version", org_version)
        except Exception:
            pass

    lines = [
        f"[STUDIO v2.0 LIVE CONTEXT — {org_version}]",
        f"Workspace : {STUDIO_ROOT}",
    ]

    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(str(DB_PATH))
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            state = dict(cur.execute("SELECT key, value FROM studio_state").fetchall())
            open_tasks = cur.execute(
                "SELECT COUNT(*) FROM pag_tasks WHERE status IN ('TODO', 'IN_PROGRESS', 'BLOCKED')"
            ).fetchone()[0]
            adrs = cur.execute("SELECT COUNT(*) FROM adr_decisions WHERE status = 'ACCEPTED'").fetchone()[0]
            vetos = cur.execute("SELECT COUNT(*) FROM qa_reviews WHERE verdict = 'VETO'").fetchone()[0]
            conn.close()
            lines.append(
                f"Version cible : {state.get('active_version', 'v1.1')} | "
                f"Phase : {state.get('active_phase', 'PHASE_0_PREFLIGHT')} | "
                f"Statut : {state.get('studio_status', 'READY')}"
            )
            lines.append(
                f"PAG ouvertes : {open_tasks} | ADR validés : {adrs} | Vetos QA cumulés : {vetos}"
            )
        except Exception as exc:
            lines.append(f"SQLite info indisponible : {exc}")
    else:
        lines.append("Base studio_v2.db non initialisée : exécuter python studio/scripts/init_studio_db.py")

    lines.append(
        "Rappel : Utiliser les outils MCP wesnoth-studio-v2-mcp (pag_list_tasks, adr_list_decisions, qa_submit_review). "
        "Zéro primitive BMesh, 100% Modèles Gemini, Loi du Facteur Limitant QA active."
    )

    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": "\n".join(lines)
                }
            }
        ]
    }
    payload = json.dumps(out, ensure_ascii=True)
    sys.stdout.buffer.write(payload.encode("utf-8"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
