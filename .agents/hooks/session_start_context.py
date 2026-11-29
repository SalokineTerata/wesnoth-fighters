#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Hook SessionStart : Injecte l'état live réel de studio_v2.db et l'alerte pause quota au démarrage de session."""

import json
import os
import re
import sqlite3
import sys
from pathlib import Path

ENV_STUDIO_ROOT = os.environ.get("WESNOTH_STUDIO_ROOT", "").strip()
STUDIO_ROOT = Path(ENV_STUDIO_ROOT) if ENV_STUDIO_ROOT else Path(__file__).resolve().parents[2]
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
ORG_JSON = STUDIO_ROOT / "studio" / "data" / "org_version.json"
PAUSE_LOCK_FILE = STUDIO_ROOT / "studio" / "data" / "studio_paused.lock"


def main():
    try:
        _ = sys.stdin.read()
    except Exception:
        pass

    raw_org_version = "v2.1.2"
    if ORG_JSON.exists():
        try:
            raw_org_version = json.loads(ORG_JSON.read_text(encoding="utf-8")).get("org_version", raw_org_version)
        except Exception:
            pass
    studio_version = re.sub(r"^Org-", "", str(raw_org_version or "v2.1.2"), flags=re.IGNORECASE)

    lines = []
    if PAUSE_LOCK_FILE.exists():
        lock_meta = {}
        try:
            loaded = json.loads(PAUSE_LOCK_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                lock_meta = loaded
        except Exception:
            lock_meta = {}
        lock_reason = lock_meta.get("reason") or "Verrou studio_paused.lock actif (PAUSED_QUOTA_GEMINI)."
        lock_source = lock_meta.get("quota_source") or "unknown"
        lock_resets = lock_meta.get("gemini_resets_utc") or "Inconnu"
        lines.extend([
            "[ALERTE CRITIQUE — PAUSE QUOTA GEMINI ACTIVE]",
            f"Raison : {lock_reason}",
            f"Source quota : {lock_source} | Reset Gemini (UTC) : {lock_resets}",
            "BLOCAGE ACTIF : Aucune mutation (write_file, edit_file, run_command ou outil MCP d'écriture) n'est autorisée tant que `check_quota.bat --once` n'a pas levé le verrou `studio/data/studio_paused.lock`.",
            "---",
        ])

    lines.extend([
        f"[WESNOTH FIGHTERS STUDIO — {studio_version}]",
        f"Workspace : {STUDIO_ROOT}",
    ])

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
            active_ver = state.get("active_version", "v1.1")
            active_phase = state.get("active_phase", "PHASE_0_PREFLIGHT")
            studio_status = state.get("studio_status", "READY")
            lines.append(
                f"Wesnoth Fighters : {active_ver} (Stage / Phase : {active_phase}) | "
                f"Statut : {studio_status}"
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
