#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tests unitaires & d'intégration isolés pour studio/scripts/quota_sentinel.py (PAG-FIX-PAUSE-SENTINELLE-V12).
Exécuté intégralement dans tempfile.TemporaryDirectory() sans jamais toucher au vrai studio_v2.db
ni poser studio/data/studio_paused.lock en production. Aucun chemin personnel ni secret exposé.
"""

import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDIO_ROOT / "studio" / "scripts"))

import quota_sentinel as qs


def _init_temp_db(db_path: Path, initial_status: str = "ACTIVE_GEMINI_100PCT") -> None:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE studio_state (key TEXT PRIMARY KEY, value TEXT, updated_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE telemetry_events ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, agent_name TEXT, "
        "model_name TEXT, step_idx INTEGER, tool_name TEXT, args_preview TEXT, "
        "status TEXT, error_msg TEXT, timestamp_utc TEXT)"
    )
    now_iso = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO studio_state (key, value, updated_at) VALUES (?, ?, ?)",
        ("studio_status", initial_status, now_iso),
    )
    conn.commit()
    conn.close()


def _read_db_state(db_path: Path) -> dict:
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute("SELECT key, value FROM studio_state").fetchall()
    conn.close()
    return {k: v for k, v in rows}


def _write_transcript(brain_root: Path, conv_id: str, entries: list[dict]) -> Path:
    tpath = brain_root / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    tpath.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(e, ensure_ascii=False) for e in entries]
    tpath.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tpath


class TestQuotaSentinel(unittest.TestCase):
    def test_truncated_and_escaped_quotas_dump_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            db_path = root / "studio_v2.db"
            lock_path = root / "studio_paused.lock"
            _init_temp_db(db_path)

            now_utc = datetime(2026, 11, 29, 10, 0, 0, tzinfo=timezone.utc)
            dump_ts = (now_utc - timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
            reset_ts = (now_utc + timedelta(hours=4)).isoformat().replace("+00:00", "Z")

            # Format réel avec <truncated 497 bytes> en plein milieu de display_names/quotas
            truncated_dump = (
                'Created At: 2026-11-29T10:50:00+01:00\nCompleted At: 2026-11-29T10:50:02+01:00\n'
                '{"models":["gemini-4-carbon-high","gemini-4-neon-xhigh","gemini-4-hydrogen-high"],'
                '"display_names":{"gemini-4-carbon-high":"Gemini 4 Carbon\n'
                '<truncated 497 bytes>\n'
                'de-sonnet-5-5-low":{"quota_remaining":"49%","quota_resets":"' + reset_ts + '"},'
                '"gemini-4-carbon-high":{"quota_remaining":"82%","quota_resets":"' + reset_ts + '"},'
                '"gemini-4-hydrogen-high":{"quota_remaining":"71%","quota_resets":"' + reset_ts + '"},'
                '"gemini-4-neon-xhigh":{"quota_remaining":"75%","quota_resets":"' + reset_ts + '"}}}'
            )
            # Second dump avec guillemets échappés et troncature à l'intérieur même de quotas
            escaped_dump = (
                'Payload={"raw": "{\\"quotas\\":{\\"gemini-4-carbon-high\\":{\\"quota_remaining\\":\\"71%\\",'
                '\\"quota_resets\\":\\"' + reset_ts + '\\"},\n<truncated 180 bytes>\n'
                '\\"gemini-4-hydrogen-high\\":{\\"quota_remaining\\":\\"64%\\",\\"quota_resets\\":\\"'
                + reset_ts + '\\"}},\\"quota_note\\":\\"\\"}"}'
            )

            _write_transcript(
                brain,
                "conv-truncated-01",
                [
                    {"step_index": 1, "type": "GENERIC", "created_at": dump_ts, "content": truncated_dump},
                ],
            )
            dec1 = qs.evaluate_gemini_state(
                now_utc, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            self.assertFalse(dec1["paused"])
            self.assertEqual(dec1["status"], "ACTIVE_GEMINI_100PCT")
            self.assertEqual(dec1["gemini_quota_pct"], 71.0)
            self.assertEqual(dec1["quota_source"], "jsonl_quotas_dump")
            self.assertEqual(dec1["gemini_resets_utc"], reset_ts)

            _write_transcript(
                brain,
                "conv-escaped-02",
                [
                    {
                        "step_index": 2,
                        "type": "GENERIC",
                        "created_at": (now_utc - timedelta(minutes=2)).isoformat().replace("+00:00", "Z"),
                        "content": escaped_dump,
                    },
                ],
            )
            dec2 = qs.evaluate_gemini_state(
                now_utc, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            self.assertEqual(dec2["gemini_quota_pct"], 64.0)
            self.assertEqual(dec2["quota_source"], "jsonl_quotas_dump")

    def test_full_cycle_active_to_paused_429_to_resumed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            db_path = root / "studio_v2.db"
            sentinel_file = root / "quota_sentinel.json"
            lock_path = root / "studio_paused.lock"
            log_file = root / "quota_daemon.log"
            _init_temp_db(db_path, initial_status="ORG_V2_1_1_PROMOTED_CERTIFIED")

            t0 = datetime(2026, 11, 28, 17, 30, 0, tzinfo=timezone.utc)
            reset_ts = "2026-11-28T21:22:57Z"

            # Phase 1 : ACTIVE (quota disponible via alerte [quota] 9% remaining)
            _write_transcript(
                brain,
                "conv-active-1",
                [
                    {
                        "step_index": 1,
                        "type": "SYSTEM_MESSAGE",
                        "created_at": (t0 - timedelta(minutes=2)).isoformat().replace("+00:00", "Z"),
                        "content": (
                            "<SYSTEM_MESSAGE>\n"
                            f"[quota] model gemini-4-hydrogen-high is low on quota (9% remaining, resets at {reset_ts}) "
                            '— check swarm{action:"models"}.\n</SYSTEM_MESSAGE>'
                        ),
                    }
                ],
            )
            dec_active = qs.evaluate_gemini_state(
                t0, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            res_active = qs.apply_deterministic_state(
                dec_active,
                now_utc=t0,
                db_path=db_path,
                sentinel_file=sentinel_file,
                pause_lock_file=lock_path,
                quota_log_file=log_file,
                refresh_cockpit=False,
            )
            self.assertEqual(res_active["status"], "ACTIVE_GEMINI_100PCT")
            self.assertEqual(res_active["transition"], "ACTIVE_OK")
            self.assertEqual(res_active["gemini_quota_pct"], 9.0)
            self.assertEqual(res_active["quota_source"], "jsonl_quota_alert")
            self.assertFalse(lock_path.exists())

            # Phase 2 : Reproduction incident réel 28/11 (ERROR_MESSAGE 429 RESOURCE_EXHAUSTED + [quota] 0%)
            t1 = datetime(2026, 11, 28, 18, 10, 0, tzinfo=timezone.utc)
            _write_transcript(
                brain,
                "conv-incident-429",
                [
                    {
                        "step_index": 1049,
                        "source": "SYSTEM",
                        "type": "ERROR_MESSAGE",
                        "status": "DONE",
                        "error": (
                            "API error (attempt 1): transport error (ResourceExhausted, HTTP 429): "
                            "You have exhausted your capacity on this model. Your quota will reset after 0s.: "
                            "RESOURCE_EXHAUSTED (code 429): You have exhausted your capacity on this model."
                        ),
                        "created_at": "2026-11-28T18:07:28Z",
                    },
                    {
                        "step_index": 1071,
                        "source": "SYSTEM",
                        "type": "SYSTEM_MESSAGE",
                        "status": "DONE",
                        "created_at": "2026-11-28T18:08:20Z",
                        "content": (
                            "<SYSTEM_MESSAGE>\n"
                            f"[quota] model gemini-4-hydrogen-high is low on quota (0% remaining, resets at {reset_ts}).\n"
                            "</SYSTEM_MESSAGE>"
                        ),
                    },
                ],
            )
            dec_paused = qs.evaluate_gemini_state(
                t1, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            res_paused = qs.apply_deterministic_state(
                dec_paused,
                now_utc=t1,
                db_path=db_path,
                sentinel_file=sentinel_file,
                pause_lock_file=lock_path,
                quota_log_file=log_file,
                refresh_cockpit=False,
            )
            self.assertTrue(res_paused["paused"])
            self.assertEqual(res_paused["status"], "PAUSED_QUOTA_GEMINI")
            self.assertEqual(res_paused["transition"], "STUDIO_PAUSED")
            self.assertEqual(res_paused["quota_source"], "jsonl_429")
            self.assertTrue(lock_path.exists())
            lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
            self.assertEqual(lock_data["status"], "PAUSED_QUOTA_GEMINI")
            self.assertEqual(lock_data["gemini_resets_utc"], reset_ts)

            db_paused = _read_db_state(db_path)
            self.assertEqual(db_paused["studio_status"], "PAUSED_QUOTA_GEMINI")
            self.assertEqual(db_paused["studio_status_before_pause"], "ORG_V2_1_1_PROMOTED_CERTIFIED")
            self.assertEqual(db_paused["quota_status"], "PAUSED_QUOTA_GEMINI")
            self.assertEqual(db_paused["quota_source"], "jsonl_429")

            # Phase 3 : Reprise autonome dès télémétrie fraîche > 0% postérieure à l'erreur 429
            t2 = datetime(2026, 11, 28, 21, 25, 0, tzinfo=timezone.utc)
            _write_transcript(
                brain,
                "conv-resumed-3",
                [
                    {
                        "step_index": 1,
                        "type": "GENERIC",
                        "created_at": "2026-11-28T21:24:00Z",
                        "content": (
                            '{"models":["gemini-4-carbon-high","gemini-4-neon-xhigh","gemini-4-hydrogen-high"],'
                            '"quotas":{"gemini-4-carbon-high":{"quota_remaining":"100%","quota_resets":"2026-11-29T02:24:00Z"},'
                            '"gemini-4-neon-xhigh":{"quota_remaining":"100%","quota_resets":"2026-11-29T02:24:00Z"},'
                            '"gemini-4-hydrogen-high":{"quota_remaining":"100%","quota_resets":"2026-11-29T02:24:00Z"}}}'
                        ),
                    }
                ],
            )
            dec_resumed = qs.evaluate_gemini_state(
                t2, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            res_resumed = qs.apply_deterministic_state(
                dec_resumed,
                now_utc=t2,
                db_path=db_path,
                sentinel_file=sentinel_file,
                pause_lock_file=lock_path,
                quota_log_file=log_file,
                refresh_cockpit=False,
            )
            self.assertFalse(res_resumed["paused"])
            self.assertEqual(res_resumed["status"], "ACTIVE_GEMINI_100PCT")
            self.assertEqual(res_resumed["transition"], "STUDIO_RESUMED")
            self.assertEqual(res_resumed["gemini_quota_pct"], 100.0)
            self.assertEqual(res_resumed["quota_source"], "jsonl_quotas_dump")
            self.assertFalse(lock_path.exists())

            db_resumed = _read_db_state(db_path)
            self.assertEqual(db_resumed["studio_status"], "ORG_V2_1_1_PROMOTED_CERTIFIED")
            self.assertEqual(db_resumed["quota_status"], "ACTIVE_GEMINI_100PCT")

    def test_no_recent_telemetry_returns_unknown_not_fake_100(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            brain.mkdir(parents=True, exist_ok=True)
            db_path = root / "studio_v2.db"
            sentinel_file = root / "quota_sentinel.json"
            lock_path = root / "studio_paused.lock"
            log_file = root / "quota_daemon.log"
            _init_temp_db(db_path, initial_status="ACTIVE_GEMINI_100PCT")

            now_utc = datetime(2026, 11, 29, 10, 0, 0, tzinfo=timezone.utc)
            # Transcript trop ancien (> 12h) sans télémétrie récente
            _write_transcript(
                brain,
                "conv-old",
                [
                    {
                        "step_index": 1,
                        "type": "GENERIC",
                        "created_at": "2026-11-28T10:00:00Z",
                        "content": '{"quotas":{"gemini-4-carbon-high":{"quota_remaining":"100%","quota_resets":"2026-11-28T15:00:00Z"}}}',
                    }
                ],
            )
            dec = qs.evaluate_gemini_state(
                now_utc, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            res = qs.apply_deterministic_state(
                dec,
                now_utc=now_utc,
                db_path=db_path,
                sentinel_file=sentinel_file,
                pause_lock_file=lock_path,
                quota_log_file=log_file,
                refresh_cockpit=False,
            )
            self.assertFalse(res["paused"])
            self.assertEqual(res["status"], "UNKNOWN_NO_TELEMETRY")
            self.assertIsNone(res["gemini_quota_pct"])
            self.assertEqual(res["quota_source"], "no_recent_telemetry")
            self.assertFalse(lock_path.exists())

            db_state = _read_db_state(db_path)
            self.assertEqual(db_state["quota_status"], "UNKNOWN_NO_TELEMETRY")
            self.assertEqual(db_state["quota_gemini_pct"], "UNKNOWN")
            self.assertEqual(db_state["quota_source"], "no_recent_telemetry")
            self.assertEqual(db_state["studio_status"], "ACTIVE_GEMINI_100PCT")

    def test_inter_agent_message_mentioning_429_does_not_false_pause(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            db_path = root / "studio_v2.db"
            lock_path = root / "studio_paused.lock"
            _init_temp_db(db_path)

            now_utc = datetime(2026, 11, 29, 10, 0, 0, tzinfo=timezone.utc)
            _write_transcript(
                brain,
                "conv-prompt-mention",
                [
                    {
                        "step_index": 1,
                        "type": "SYSTEM_MESSAGE",
                        "created_at": (now_utc - timedelta(minutes=1)).isoformat().replace("+00:00", "Z"),
                        "content": (
                            "<SYSTEM_MESSAGE>\n"
                            "[Message] timestamp=2026-11-29T09:59:00Z sender=coord priority=HIGH "
                            "content=Corriger la détection HTTP 429 RESOURCE_EXHAUSTED dans le script.\n"
                            "</SYSTEM_MESSAGE>"
                        ),
                    }
                ],
            )
            dec = qs.evaluate_gemini_state(
                now_utc, brain_root=brain, db_path=db_path, pause_lock_file=lock_path
            )
            self.assertFalse(dec["paused"])
            self.assertEqual(dec["status"], "UNKNOWN_NO_TELEMETRY")
            self.assertIsNone(dec["gemini_quota_pct"])

    def test_auto_resume_when_reset_timer_expires_after_429(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brain = root / "brain"
            db_path = root / "studio_v2.db"
            sentinel_file = root / "quota_sentinel.json"
            lock_path = root / "studio_paused.lock"
            log_file = root / "quota_daemon.log"
            _init_temp_db(db_path, initial_status="ACTIVE_GEMINI_100PCT")

            reset_ts = "2026-11-28T21:22:57Z"
            _write_transcript(
                brain,
                "conv-reset-timer",
                [
                    {
                        "step_index": 1,
                        "type": "ERROR_MESSAGE",
                        "created_at": "2026-11-28T18:07:28Z",
                        "error": "RESOURCE_EXHAUSTED (code 429): quota exhausted",
                    },
                    {
                        "step_index": 2,
                        "type": "SYSTEM_MESSAGE",
                        "created_at": "2026-11-28T18:08:20Z",
                        "content": f"<SYSTEM_MESSAGE>\n[quota] model gemini-4-hydrogen-high is low on quota (0% remaining, resets at {reset_ts}).\n</SYSTEM_MESSAGE>",
                    },
                ],
            )
            t_paused = datetime(2026, 11, 28, 18, 10, 0, tzinfo=timezone.utc)
            res_p = qs.apply_deterministic_state(
                qs.evaluate_gemini_state(t_paused, brain_root=brain, db_path=db_path, pause_lock_file=lock_path),
                now_utc=t_paused, db_path=db_path, sentinel_file=sentinel_file,
                pause_lock_file=lock_path, quota_log_file=log_file, refresh_cockpit=False,
            )
            self.assertTrue(res_p["paused"])
            self.assertTrue(lock_path.exists())

            t_after_reset = datetime(2026, 11, 28, 21, 25, 0, tzinfo=timezone.utc)
            res_r = qs.apply_deterministic_state(
                qs.evaluate_gemini_state(t_after_reset, brain_root=brain, db_path=db_path, pause_lock_file=lock_path),
                now_utc=t_after_reset, db_path=db_path, sentinel_file=sentinel_file,
                pause_lock_file=lock_path, quota_log_file=log_file, refresh_cockpit=False,
            )
            self.assertFalse(res_r["paused"])
            self.assertEqual(res_r["status"], "ACTIVE_GEMINI_100PCT")
            self.assertEqual(res_r["transition"], "STUDIO_RESUMED")
            self.assertFalse(lock_path.exists())


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestQuotaSentinel)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
