#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hook PostToolUse (*) — Enregistreur de télémétrie QCD/FinOps 100% déterministe (0 token IA).
Journalise automatiquement chaque exécution d'outil dans studio/data/studio_v2.db -> telemetry_events.
"""

import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"


def main():
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    if DB_PATH.exists():
        try:
            tc = payload.get("toolCall", {}) or {}
            tool_name = str(tc.get("name", "unknown"))
            conv_id = str(payload.get("conversationId", "unknown"))
            model_name = str(payload.get("modelName", "unknown"))
            step_idx = int(payload.get("stepIdx", 0) or 0)
            err = str(payload.get("error", "") or "")
            status = "ERROR" if err else "OK"
            ts = datetime.now(timezone.utc).isoformat()
            args_preview = json.dumps(tc.get("args", {}), ensure_ascii=False)[:400]

            conn = sqlite3.connect(str(DB_PATH), timeout=5.0)
            conn.execute(
                """
                INSERT INTO telemetry_events (
                    timestamp_utc, conversation_id, model_name, step_idx,
                    tool_name, status, error_msg, args_preview
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, conv_id, model_name, step_idx, tool_name, status, err[:400], args_preview),
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

    sys.stdout.write("{}")


if __name__ == "__main__":
    main()
