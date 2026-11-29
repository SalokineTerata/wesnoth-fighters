#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sentinelle Quota 100 % Gemini (check_quota.bat — Cycle 30s — Invariant 8).

Gouvernance stricte :
  - Le studio tourne EXCLUSIVEMENT sur les modèles Gemini 4 prévus par l'Organigramme Agentique
    (1 Carbon DRA : gemini-4-carbon-high • 7 Neon Pro : gemini-4-neon-xhigh • 20 Hydrogen : gemini-4-hydrogen-high).
  - Aucune bascule vers Claude, GPT, Argon ou modèle local dégradé.
  - 3 états déterministes :
      1. ACTIVE_GEMINI_100PCT : Télémétrie fraîche confirmant quota Gemini > 0 % (ou AI Credits actifs)
         sans erreur 429 plus récente. Verrou studio/data/studio_paused.lock absent.
      2. PAUSED_QUOTA_GEMINI  : Erreur 429 / RESOURCE_EXHAUSTED / quota exhausted détectée (JSONL ou SQLite)
         OU quota Gemini <= 0 % (AI Credits OFF) sans reset postérieur. Pose déterministe de
         studio/data/studio_paused.lock avec métadonnées horodatées + mise à jour SQLite.
      3. UNKNOWN_NO_TELEMETRY : Aucune télémétrie quota fraîche dans les ~15 transcripts récents.
         Exposition honnête de "UNKNOWN" (source="no_recent_telemetry") sans faux 100 % ni fausse pause.
  - Reprise automatique : dès qu'une télémétrie fraîche postérieure montre un quota > 0 % (ou que
    l'horodatage quota_resets postérieur à l'erreur est atteint sans nouvelle erreur 429), la sentinelle
    supprime studio_paused.lock et restaure studio_status.
"""

import argparse
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
SENTINEL_FILE = STUDIO_ROOT / "studio" / "data" / "quota_sentinel.json"
PAUSE_LOCK_FILE = STUDIO_ROOT / "studio" / "data" / "studio_paused.lock"
QUOTA_LOG_FILE = STUDIO_ROOT / "studio" / "data" / "quota_daemon.log"
BRAIN_ROOT = Path.home() / ".gemini" / "antigravity" / "brain"

CHECK_INTERVAL_SECONDS = 30
MAX_TRANSCRIPTS_SCAN = 15
TRANSCRIPT_TAIL_BYTES = 524288
TELEMETRY_FRESHNESS_SECONDS = 6 * 3600
ERROR_FRESHNESS_SECONDS = 5 * 3600

GEMINI_DRA_MODEL = "gemini-4-carbon-high"
GEMINI_PRO_MODEL = "gemini-4-neon-xhigh"
GEMINI_FLASH_MODEL = "gemini-4-hydrogen-high"

ACTIVE_STUDIO_MODELS = (
    "gemini-4-carbon-high",
    "gemini-4-neon-xhigh",
    "gemini-4-neon-high",
    "gemini-4-neon-medium",
    "gemini-4-hydrogen-xhigh",
    "gemini-4-hydrogen-high",
    "gemini-4-hydrogen-medium",
)

GEMINI_MODEL_KEYS = (
    "gemini-4-carbon-high",
    "gemini-4-carbon-medium",
    "gemini-4-carbon-low",
    "gemini-4-neon-xhigh",
    "gemini-4-neon-high",
    "gemini-4-neon-medium",
    "gemini-4-neon-low",
    "gemini-4-hydrogen-xhigh",
    "gemini-4-hydrogen-high",
    "gemini-4-hydrogen-medium",
    "gemini-4-hydrogen-low",
    "gemini-3.8-flash-high",
    "gemini-3.8-flash-medium",
    "gemini-3.8-flash-low",
    "gemini-4-argon-high",
    "gemini-4-argon-medium",
    "gemini-4-argon-low",
)

QUOTA_ERROR_RE = re.compile(
    r"(?:HTTP\s*429|\bcode\s*429\b|RESOURCE_EXHAUSTED|quota\s+exhausted|exhausted\s+your\s+capacity|"
    r"out\s+of\s+quota|rate\s*limit\s*exceeded|too\s+many\s+requests)",
    re.IGNORECASE,
)

QUOTA_ALERT_RE = re.compile(
    r"\[quota\]\s+model\s+([A-Za-z0-9._-]+)\s+.*?(\d+(?:\.\d+)?)\s*%\s+remaining"
    r"(?:,\s*resets\s+at\s+([0-9T:\-\.Z+]+))?",
    re.IGNORECASE,
)

MODEL_QUOTA_ENTRY_RE = re.compile(
    r'"(gemini-[a-z0-9._-]+)"\s*:\s*\{\s*"quota_remaining"\s*:\s*"(\d+(?:\.\d+)?)\s*%"'
    r'(?:\s*,\s*"quota_resets"\s*:\s*"([^"]*)")?\s*\}',
    re.IGNORECASE,
)

QUOTA_NOTE_RE = re.compile(r'"quota_note"\s*:\s*"([^"]*)"')


def parse_pct(val) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val or "0").strip().replace("%", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_iso_utc(ts_str: str):
    if not ts_str:
        return None
    try:
        s = str(ts_str).strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _is_inter_agent_message(content: str) -> bool:
    """Ignore les messages inter-agents [Message] timestamp=... pour éviter les faux positifs."""
    return "[Message] timestamp=" in content


def _is_code_or_test_dump(content: str) -> bool:
    """Ignore les lectures de code/tests et sorties run_command pour ne pas confondre des fixtures avec de la télémétrie réelle."""
    if content.startswith("Created At:") and "\nShowing lines " in content[:400]:
        return True
    if "Command exited with code " in content[:500] or "\nCommand output:\n" in content[:500]:
        return True
    if "def test_" in content or "QUOTA_ERROR_RE" in content:
        return True
    return False


def _read_tail_lines(tpath: Path, max_bytes: int = TRANSCRIPT_TAIL_BYTES) -> list[str]:
    size = tpath.stat().st_size
    with open(tpath, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
            chunk = f.read().decode("utf-8", errors="ignore")
            lines = chunk.splitlines()
            return lines[1:] if len(lines) > 1 else lines
        chunk = f.read().decode("utf-8", errors="ignore")
        return chunk.splitlines()


def _extract_quotas_from_content(content: str, now_utc: datetime, entry_dt: datetime) -> dict | None:
    """
    Extrait les quotas Gemini par modèle depuis un dump `quotas` même avec guillemets échappés,
    accolades imbriquées ou troncature `<truncated ... bytes>` au milieu du JSON.
    """
    if _is_code_or_test_dump(content):
        return None
    if '"quotas"' not in content and '\\"quotas\\"' not in content and '"quota_remaining"' not in content and '\\"quota_remaining\\"' not in content:
        return None

    clean_txt = content.replace('\\"', '"') if '\\"' in content else content
    matches = list(MODEL_QUOTA_ENTRY_RE.finditer(clean_txt))
    if not matches:
        return None

    parsed_models = {}
    for m in matches:
        model_name = m.group(1).lower()
        pct = float(m.group(2))
        reset_str = m.group(3) or None
        reset_dt = parse_iso_utc(reset_str)
        restored = False
        if pct <= 0.0 and reset_dt is not None and now_utc >= reset_dt and reset_dt > entry_dt:
            pct = 100.0
            restored = True
        parsed_models[model_name] = {
            "pct": pct,
            "reset_str": reset_str,
            "reset_dt": reset_dt,
            "restored": restored,
        }

    active_entries = [parsed_models[k] for k in ACTIVE_STUDIO_MODELS if k in parsed_models]
    selected = active_entries if active_entries else [
        parsed_models[k] for k in GEMINI_MODEL_KEYS if k in parsed_models
    ]
    if not selected:
        selected = list(parsed_models.values())

    pct_val = round(min(x["pct"] for x in selected), 1)
    resets = [x["reset_str"] for x in selected if x["reset_str"]]
    restored_any = any(x["restored"] for x in selected)
    note_m = QUOTA_NOTE_RE.search(clean_txt)
    ai_credits_on = bool(note_m and "AI credits are on" in note_m.group(1))

    return {
        "pct": pct_val,
        "reset_str": resets[0] if resets else None,
        "ai_credits_on": ai_credits_on,
        "restored_by_reset_timer": restored_any,
        "models_matched": len(selected),
    }


def scan_transcripts_telemetry(
    now_utc: datetime,
    brain_root: Path | None = None,
    max_files: int = MAX_TRANSCRIPTS_SCAN,
) -> dict:
    """
    Scanne les ~15 transcripts JSONL les plus récents pour détecter :
      - les erreurs réelles 429 / RESOURCE_EXHAUSTED / quota exhausted (ERROR_MESSAGE / SYSTEM_MESSAGE)
      - les alertes [quota] model ... (X% remaining, resets at ...)
      - les dumps quotas (même échappés, imbriqués ou tronqués par <truncated ... bytes>).
    """
    root = brain_root if brain_root is not None else BRAIN_ROOT
    empty = {
        "latest_quota": None,
        "latest_error": None,
        "scanned_files": 0,
    }
    if not root.exists():
        return empty

    candidates = []
    for p in root.glob("*/.system_generated/logs/transcript.jsonl"):
        try:
            candidates.append((p.stat().st_mtime, p))
        except OSError:
            continue
    candidates.sort(key=lambda x: x[0], reverse=True)

    quota_snapshots = []
    error_events = []
    scanned = 0

    for mtime, tpath in candidates[:max_files]:
        scanned += 1
        conv_id = tpath.parent.parent.parent.name
        fallback_dt = datetime.fromtimestamp(mtime, tz=timezone.utc)
        try:
            lines = _read_tail_lines(tpath)
        except OSError:
            continue

        for raw_line in lines:
            line = raw_line.strip()
            if not line or not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue

            entry_type = str(obj.get("type") or "")
            created_str = obj.get("created_at")
            entry_dt = parse_iso_utc(created_str) or fallback_dt
            ts_iso = entry_dt.isoformat()
            content = str(obj.get("content") or "")
            err_field = str(obj.get("error") or "")

            # 1. Erreurs réelles 429 / RESOURCE_EXHAUSTED / quota exhausted
            if entry_type == "ERROR_MESSAGE":
                combined_err = f"{err_field} {content}".strip()
                if combined_err and QUOTA_ERROR_RE.search(combined_err):
                    error_events.append({
                        "detected": True,
                        "dt": entry_dt,
                        "timestamp_utc": ts_iso,
                        "error_msg": combined_err[:240],
                        "source": "jsonl_429",
                        "transcript_id": conv_id,
                    })
                continue

            if entry_type == "SYSTEM_MESSAGE":
                if _is_inter_agent_message(content):
                    continue
                if QUOTA_ERROR_RE.search(content):
                    error_events.append({
                        "detected": True,
                        "dt": entry_dt,
                        "timestamp_utc": ts_iso,
                        "error_msg": content.replace("\n", " ")[:240],
                        "source": "jsonl_429",
                        "transcript_id": conv_id,
                    })
                m_alert = QUOTA_ALERT_RE.search(content)
                if m_alert:
                    model_name = m_alert.group(1).lower()
                    if model_name.startswith("gemini-"):
                        pct = float(m_alert.group(2))
                        reset_str = m_alert.group(3)
                        reset_dt = parse_iso_utc(reset_str)
                        restored = False
                        if pct <= 0.0 and reset_dt is not None and now_utc >= reset_dt and reset_dt > entry_dt:
                            pct = 100.0
                            restored = True
                        quota_snapshots.append({
                            "dt": entry_dt,
                            "timestamp_utc": ts_iso,
                            "pct": round(pct, 1),
                            "reset_str": reset_str,
                            "reset_dt": reset_dt,
                            "ai_credits_on": False,
                            "restored_by_reset_timer": restored,
                            "source": "jsonl_quota_alert",
                            "transcript_id": conv_id,
                            "model": model_name,
                        })
                continue

            # 2. Dumps JSON "quotas" dans GENERIC (même tronqués ou échappés)
            q_extracted = _extract_quotas_from_content(content, now_utc, entry_dt)
            if q_extracted is not None:
                reset_dt = parse_iso_utc(q_extracted["reset_str"])
                quota_snapshots.append({
                    "dt": entry_dt,
                    "timestamp_utc": ts_iso,
                    "pct": q_extracted["pct"],
                    "reset_str": q_extracted["reset_str"],
                    "reset_dt": reset_dt,
                    "ai_credits_on": q_extracted["ai_credits_on"],
                    "restored_by_reset_timer": q_extracted["restored_by_reset_timer"],
                    "source": "jsonl_quotas_dump",
                    "transcript_id": conv_id,
                })

    fresh_quotas = []
    for q in quota_snapshots:
        age_sec = (now_utc - q["dt"]).total_seconds()
        reset_dt = q.get("reset_dt")
        if age_sec <= TELEMETRY_FRESHNESS_SECONDS or (reset_dt is not None and reset_dt > now_utc):
            fresh_quotas.append(q)

    fresh_errors = [
        e for e in error_events
        if (now_utc - e["dt"]).total_seconds() <= ERROR_FRESHNESS_SECONDS
    ]

    latest_quota = max(fresh_quotas, key=lambda x: x["dt"]) if fresh_quotas else None
    latest_error = max(fresh_errors, key=lambda x: x["dt"]) if fresh_errors else None
    return {
        "latest_quota": latest_quota,
        "latest_error": latest_error,
        "scanned_files": scanned,
    }


def detect_recent_sqlite_quota_error(now_utc: datetime, db_path: Path | None = None) -> dict | None:
    """Détecte une erreur quota/429 récente dans SQLite (telemetry_events)."""
    target_db = db_path if db_path is not None else DB_PATH
    if not target_db.exists():
        return None

    conn = sqlite3.connect(str(target_db))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT timestamp_utc, model_name, tool_name, status, error_msg "
            "FROM telemetry_events WHERE status != 'OK' ORDER BY id DESC LIMIT 15"
        ).fetchall()
    except sqlite3.Error:
        conn.close()
        return None
    conn.close()

    for r in rows:
        msg = f"{r['status'] or ''} {r['error_msg'] or ''}".strip()
        if QUOTA_ERROR_RE.search(msg):
            ev_dt = parse_iso_utc(r["timestamp_utc"])
            if ev_dt is None:
                continue
            if (now_utc - ev_dt).total_seconds() > ERROR_FRESHNESS_SECONDS:
                continue
            return {
                "detected": True,
                "dt": ev_dt,
                "error_msg": (r["error_msg"] or r["status"] or "429 RESOURCE_EXHAUSTED")[:240],
                "timestamp_utc": r["timestamp_utc"],
                "source": "sqlite_429",
            }
    return None


def _read_existing_lock(pause_lock_file: Path) -> dict | None:
    if not pause_lock_file.exists():
        return None
    try:
        return json.loads(pause_lock_file.read_text(encoding="utf-8"))
    except Exception:
        return None


def evaluate_gemini_state(
    now_utc: datetime,
    forced_error: str = None,
    forced_quota: float = None,
    *,
    brain_root: Path | None = None,
    db_path: Path | None = None,
    pause_lock_file: Path | None = None,
) -> dict:
    """
    Évalue de manière déterministe l'état quota Gemini sans jamais inventer un faux 100 %.
    """
    lock_path = pause_lock_file if pause_lock_file is not None else PAUSE_LOCK_FILE
    scan = scan_transcripts_telemetry(now_utc, brain_root=brain_root)
    latest_q = scan["latest_quota"]

    if forced_quota is not None:
        latest_q = {
            "dt": now_utc,
            "timestamp_utc": now_utc.isoformat(),
            "pct": float(forced_quota),
            "reset_str": None,
            "reset_dt": None,
            "ai_credits_on": False,
            "restored_by_reset_timer": False,
            "source": "cli_override",
        }

    # Fusionner erreurs JSONL et erreurs SQLite, en gardant la plus récente
    err_candidates = []
    if scan["latest_error"]:
        err_candidates.append(scan["latest_error"])
    sql_err = detect_recent_sqlite_quota_error(now_utc, db_path=db_path)
    if sql_err:
        err_candidates.append(sql_err)
    latest_err = max(err_candidates, key=lambda x: x["dt"]) if err_candidates else None

    if forced_error:
        latest_err = {
            "detected": True,
            "dt": now_utc,
            "error_msg": forced_error,
            "timestamp_utc": now_utc.isoformat(),
            "source": "cli_override",
        }

    # Déterminer le reset timer connu (depuis télémétrie ou lock existant)
    known_reset_str = latest_q.get("reset_str") if latest_q else None
    if not known_reset_str:
        lock_meta = _read_existing_lock(lock_path)
        if lock_meta and lock_meta.get("gemini_resets_utc"):
            known_reset_str = lock_meta.get("gemini_resets_utc")
    known_reset_dt = parse_iso_utc(known_reset_str)

    # Vérifier si une erreur 429 antérieure a été résolue par :
    # (1) une télémétrie fraîche postérieure avec quota > 0 % (ou AI Credits ON)
    # (2) un reset timer postérieur à l'erreur déjà dépassé
    active_err = None
    if latest_err:
        err_dt = latest_err["dt"]
        superseded_by_fresh_quota = (
            latest_q is not None
            and latest_q["dt"] > err_dt
            and (latest_q["pct"] > 0.0 or latest_q["ai_credits_on"])
        )
        expired_by_reset = (
            known_reset_dt is not None
            and now_utc >= known_reset_dt
            and known_reset_dt > err_dt
        )
        if not superseded_by_fresh_quota and not expired_by_reset:
            active_err = latest_err

    if active_err is not None:
        paused = True
        status = "PAUSED_QUOTA_GEMINI"
        pct_out = 0.0 if latest_q is None else latest_q["pct"]
        source_out = active_err["source"]
        telemetry_at_utc = active_err["timestamp_utc"]
        ai_credits_on = bool(latest_q and latest_q["ai_credits_on"])
        restored = False
        err_info = {
            "detected": True,
            "error_msg": active_err["error_msg"],
            "timestamp_utc": active_err["timestamp_utc"],
        }
        reason = f"Erreur quota Gemini détectée ({active_err['source']}: {active_err['error_msg']}) -> Mise en pause déterministe du studio."
    elif latest_q is None:
        paused = False
        status = "UNKNOWN_NO_TELEMETRY"
        pct_out = None
        source_out = "no_recent_telemetry"
        telemetry_at_utc = None
        ai_credits_on = False
        restored = False
        err_info = {"detected": False, "error_msg": None, "timestamp_utc": None}
        reason = (
            f"Aucune télémétrie quota récente dans les {scan['scanned_files']} transcript(s) JSONL "
            f"-> Quota UNKNOWN (pas de fausse pause ni de faux 100 %)."
        )
    elif latest_q["pct"] <= 0.0 and not latest_q["ai_credits_on"]:
        paused = True
        status = "PAUSED_QUOTA_GEMINI"
        pct_out = latest_q["pct"]
        source_out = latest_q["source"]
        telemetry_at_utc = latest_q["timestamp_utc"]
        ai_credits_on = False
        restored = False
        err_info = {"detected": False, "error_msg": None, "timestamp_utc": None}
        reset_info = f" (reset prévu {known_reset_str})" if known_reset_str else ""
        reason = f"Quota Gemini à 0% ({source_out}, AI Credits inactifs){reset_info} -> Mise en pause déterministe du studio."
    else:
        paused = False
        status = "ACTIVE_GEMINI_100PCT"
        pct_out = latest_q["pct"]
        source_out = latest_q["source"]
        telemetry_at_utc = latest_q["timestamp_utc"]
        ai_credits_on = latest_q["ai_credits_on"]
        restored = latest_q["restored_by_reset_timer"]
        err_info = {"detected": False, "error_msg": None, "timestamp_utc": None}
        if pct_out > 0.0:
            reason = f"Quota Gemini disponible ({pct_out:.0f}%, source={source_out}) -> Studio actif 100 % Gemini."
        else:
            reason = f"AI Credits actifs sans erreur 429 (source={source_out}) -> Studio actif 100 % Gemini."

    return {
        "paused": paused,
        "status": status,
        "reason": reason,
        "gemini_quota_pct": pct_out,
        "gemini_resets_utc": known_reset_str,
        "ai_credits_on": ai_credits_on,
        "restored_by_reset_timer": restored,
        "quota_error": err_info,
        "quota_source": source_out,
        "telemetry_at_utc": telemetry_at_utc,
        "scanned_transcripts": scan["scanned_files"],
        "dra_model": GEMINI_DRA_MODEL,
        "pro_model": GEMINI_PRO_MODEL,
        "flash_model": GEMINI_FLASH_MODEL,
    }


def apply_deterministic_state(
    decision: dict,
    *,
    now_utc: datetime | None = None,
    db_path: Path | None = None,
    sentinel_file: Path | None = None,
    pause_lock_file: Path | None = None,
    quota_log_file: Path | None = None,
    refresh_cockpit: bool = True,
) -> dict:
    now_dt = now_utc or datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()

    target_db = db_path if db_path is not None else DB_PATH
    target_sentinel = sentinel_file if sentinel_file is not None else SENTINEL_FILE
    target_lock = pause_lock_file if pause_lock_file is not None else PAUSE_LOCK_FILE
    target_log = quota_log_file if quota_log_file is not None else QUOTA_LOG_FILE

    was_paused = target_lock.exists()
    if not was_paused and target_sentinel.exists():
        try:
            old = json.loads(target_sentinel.read_text(encoding="utf-8"))
            was_paused = old.get("status") == "PAUSED_QUOTA_GEMINI"
        except Exception:
            pass

    if decision["paused"]:
        transition = "STUDIO_PAUSED" if not was_paused else "STILL_PAUSED"
        target_lock.parent.mkdir(parents=True, exist_ok=True)
        target_lock.write_text(
            json.dumps(
                {
                    "paused_at_utc": now_iso,
                    "status": "PAUSED_QUOTA_GEMINI",
                    "reason": decision["reason"],
                    "quota_source": decision["quota_source"],
                    "gemini_quota_pct": decision["gemini_quota_pct"],
                    "gemini_resets_utc": decision["gemini_resets_utc"],
                    "telemetry_at_utc": decision.get("telemetry_at_utc"),
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    else:
        if was_paused:
            transition = "STUDIO_RESUMED"
        elif decision["status"] == "UNKNOWN_NO_TELEMETRY":
            transition = "UNKNOWN_OK"
        else:
            transition = "ACTIVE_OK"
        if target_lock.exists():
            try:
                target_lock.unlink()
            except OSError:
                pass

    payload = {
        "checked_at_utc": now_iso,
        "check_interval_seconds": CHECK_INTERVAL_SECONDS,
        "policy": "100% Gemini Exclusif (Invariant 8 — Pause/Reprise Déterministe)",
        "transition": transition,
        "pause_lock_active": decision["paused"],
        **decision,
    }

    target_sentinel.parent.mkdir(parents=True, exist_ok=True)
    target_sentinel.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    pct_str = "UNKNOWN" if decision["gemini_quota_pct"] is None else str(decision["gemini_quota_pct"])

    if target_db.exists():
        conn = sqlite3.connect(str(target_db))
        cur_status_row = conn.execute("SELECT value FROM studio_state WHERE key='studio_status'").fetchone()
        cur_status = cur_status_row[0] if cur_status_row else "ACTIVE_GEMINI_100PCT"

        kv_updates = {
            "model_policy": "100% Modèles Gemini 4 Exclusif (1 Carbon • 7 Neon • 20 Hydrogen — Invariant 8)",
            "active_dra_model": GEMINI_DRA_MODEL,
            "active_pro_model": GEMINI_PRO_MODEL,
            "active_flash_model": GEMINI_FLASH_MODEL,
            "quota_status": decision["status"],
            "quota_gemini_pct": pct_str,
            "quota_source": decision["quota_source"],
            "quota_ai_credits_on": "true" if decision["ai_credits_on"] else "false",
            "quota_resets_utc": str(decision["gemini_resets_utc"] or ""),
            "quota_telemetry_at_utc": str(decision.get("telemetry_at_utc") or ""),
            "quota_last_check_utc": now_iso,
            "quota_check_interval_sec": str(CHECK_INTERVAL_SECONDS),
            "quota_transition": transition,
            "quota_reason": decision["reason"],
        }

        if decision["paused"]:
            if not cur_status.startswith("PAUSED") and not cur_status.startswith("SLEEPING"):
                kv_updates["studio_status_before_pause"] = cur_status
            kv_updates["studio_status"] = "PAUSED_QUOTA_GEMINI"
        elif cur_status.startswith("PAUSED") or cur_status.startswith("SLEEPING"):
            prev_row = conn.execute("SELECT value FROM studio_state WHERE key='studio_status_before_pause'").fetchone()
            kv_updates["studio_status"] = prev_row[0] if prev_row else "ACTIVE_GEMINI_100PCT"

        for k, v in kv_updates.items():
            conn.execute(
                "INSERT INTO studio_state (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
                (k, str(v), now_iso),
            )
        conn.commit()
        conn.close()

    if refresh_cockpit:
        try:
            sys.path.insert(0, str(STUDIO_ROOT / "studio" / "scripts"))
            import org_introspector
            org_introspector.build_snapshot(write_file=True)
        except Exception:
            pass

    pct_log = f"{decision['gemini_quota_pct']:.0f}%" if decision["gemini_quota_pct"] is not None else "UNKNOWN"
    log_line = (
        f"[{now_iso}] [{transition}] {decision['status']} | "
        f"Gemini={pct_log} (src={decision['quota_source']}, AI_Credits={'ON' if decision['ai_credits_on'] else 'OFF'}) | "
        f"Lock={'PAUSED' if decision['paused'] else 'OPEN'} | {decision['reason']}"
    )
    try:
        target_log.parent.mkdir(parents=True, exist_ok=True)
        with open(target_log, "a", encoding="utf-8") as lf:
            lf.write(log_line + "\n")
    except OSError:
        pass

    return payload


def run_simulation():
    now_utc = datetime.now(timezone.utc)
    print("=" * 86)
    print("SIMULATION CERTIFIEE — check_quota.bat (100% GEMINI EXCLUSIF : PAUSE / REPRISE)")
    print("=" * 86)
    tests = [
        ("Etape 1 : Quota Gemini nominal (71%)", None, 71.0, False, "ACTIVE_GEMINI_100PCT"),
        ("Etape 2 : Erreur 429 / quota expire (0%)", "HTTP 429 RESOURCE_EXHAUSTED", 0.0, True, "PAUSED_QUOTA_GEMINI"),
        ("Etape 3 : Quota Gemini restaure (100%) -> reprise automatique", None, 100.0, False, "ACTIVE_GEMINI_100PCT"),
    ]
    ok_all = True
    for label, err, pct, exp_paused, exp_status in tests:
        dec = evaluate_gemini_state(now_utc, forced_error=err, forced_quota=pct)
        ok = (dec["paused"] == exp_paused and dec["status"] == exp_status)
        ok_all = ok_all and ok
        print(f"[{'PASS' if ok else 'FAIL'}] {label}")
        print(f"       Statut : {dec['status']} | PauseLock={dec['paused']} | {dec['reason']}")
    if not ok_all:
        sys.exit(1)
    print("[OK] 3/3 scenarios 100% Gemini (Actif -> Pause 429 -> Reprise Auto) certifies.")


def main():
    parser = argparse.ArgumentParser(description="Sentinelle Quota 100% Gemini (check_quota.bat)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_check = sub.add_parser("check", help="Verifie le quota Gemini et applique Pause/Reprise")
    p_check.add_argument("--json", action="store_true")
    sub.add_parser("status", help="Affiche l'etat courant de la sentinelle")
    p_pause = sub.add_parser("pause", help="Met le studio en pause deterministe (erreur quota)")
    p_pause.add_argument("--reason", default="QUOTA_429_RESOURCE_EXHAUSTED")
    sub.add_parser("resume", help="Relance le studio en mode 100% Gemini")
    sub.add_parser("simulate", help="Teste le cycle Actif -> Pause -> Reprise")

    args = parser.parse_args()
    now_utc = datetime.now(timezone.utc)

    if args.cmd == "simulate":
        run_simulation()
        return

    if args.cmd == "status":
        if SENTINEL_FILE.exists():
            print(SENTINEL_FILE.read_text(encoding="utf-8"))
        else:
            dec = evaluate_gemini_state(now_utc)
            print(json.dumps(apply_deterministic_state(dec), indent=2, ensure_ascii=False))
        return

    if args.cmd == "pause":
        dec = evaluate_gemini_state(now_utc, forced_error=args.reason, forced_quota=0.0)
        res = apply_deterministic_state(dec)
        print(f"[CHECK_QUOTA] [{res['transition']}] Studio mis en PAUSE : {res['reason']}")
        return

    if args.cmd == "resume":
        dec = evaluate_gemini_state(now_utc, forced_error=None, forced_quota=100.0)
        res = apply_deterministic_state(dec)
        print(f"[CHECK_QUOTA] [{res['transition']}] Studio RELANCE (100% Gemini) : {res['reason']}")
        return

    if args.cmd == "check":
        dec = evaluate_gemini_state(now_utc)
        res = apply_deterministic_state(dec)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            pct_disp = f"{res['gemini_quota_pct']:.0f}%" if res["gemini_quota_pct"] is not None else "UNKNOWN"
            print(
                f"[{res['checked_at_utc']}] [{res['transition']}] {res['status']} | "
                f"Gemini={pct_disp} (src={res['quota_source']}, AI_Credits={'ON' if res['ai_credits_on'] else 'OFF'}) | "
                f"Pro={res['pro_model']} / Flash={res['flash_model']}"
            )


if __name__ == "__main__":
    main()
