#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sentinelle Quota 100 % Gemini (check_quota.bat — Cycle 90s — Invariant 8).

Gouvernance stricte :
  - Le studio tourne EXCLUSIVEMENT sur les modèles Gemini prévus par l'Organigramme Agentique
    (7 Pro = gemini-4-neon-xhigh / gemini-4-hydrogen-xhigh ; 19 Flash = gemini-3.8-flash-high / gemini-4-hydrogen-high).
  - Aucune bascule vers Claude, GPT, Argon ou modèle local dégradé.
  - 2 états déterministes uniquement :
      1. ACTIVE_GEMINI_100PCT : Quota Gemini disponible (> 0% ou AI Credits actifs sans erreur 429).
         Le verrou studio/data/studio_paused.lock est absent et le studio exécute normalement.
      2. PAUSED_QUOTA_GEMINI  : Erreur quota/429 détectée (RESOURCE_EXHAUSTED, 429, rate limit) OU
         quota Gemini à 0% (sans AI Credits actifs). Le verrou studio/data/studio_paused.lock est posé
         de manière déterministe et le studio est mis en pause.
  - Reprise automatique : dès que le quota Gemini revient (> 0% ou horodatage quota_resets atteint
    sans nouvelle erreur 429), la sentinelle lève studio_paused.lock, repasse studio_status en
    ACTIVE_GEMINI_100PCT et relance le studio (rafraîchissement Cockpit + journal de reprise).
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

GEMINI_DRA_MODEL = "gemini-4-carbon-high"
GEMINI_PRO_MODEL = "gemini-4-neon-xhigh"
GEMINI_FLASH_MODEL = "gemini-4-hydrogen-high"

GEMINI_MODEL_KEYS = (
    "gemini-4-carbon-high",
    "gemini-4-carbon-medium",
    "gemini-4-neon-xhigh",
    "gemini-4-neon-high",
    "gemini-4-neon-medium",
    "gemini-4-hydrogen-xhigh",
    "gemini-4-hydrogen-high",
    "gemini-4-hydrogen-medium",
    "gemini-3.8-flash-high",
    "gemini-3.8-flash-medium",
)

QUOTA_ERROR_RE = re.compile(
    r"(?:429|RESOURCE_EXHAUSTED|quota\s+exhausted|out\s+of\s+quota|rate\s*limit\s*exceeded|too\s+many\s+requests)",
    re.IGNORECASE,
)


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


def inspect_latest_gemini_quota(now_utc: datetime) -> dict:
    """Lit le dernier dump de quotas Gemini dans les transcripts Antigravity."""
    result = {
        "gemini_quota_pct": 100.0,
        "gemini_resets_utc": None,
        "ai_credits_on": False,
        "restored_by_reset_timer": False,
        "source": "default_gemini_nominal",
    }
    if not BRAIN_ROOT.exists():
        return result

    candidates = []
    for p in BRAIN_ROOT.glob("*/.system_generated/logs/transcript.jsonl"):
        try:
            candidates.append((p.stat().st_mtime, p))
        except OSError:
            continue
    candidates.sort(key=lambda x: x[0], reverse=True)

    # Cherche le dernier objet JSON contenant "quotas":{...} (avec ou sans "quota_note")
    pattern = re.compile(r'\{"models":\[.*?\],"display_names":\{.*?\},"quotas":(\{.*?\})(?:,"quota_note":"([^"]*)")?\}')
    for mtime, tpath in candidates[:4]:
        try:
            size = tpath.stat().st_size
            with open(tpath, "rb") as f:
                if size > 262144:
                    f.seek(size - 262144)
                chunk = f.read().decode("utf-8", errors="ignore")
            matches = list(pattern.finditer(chunk))
            if not matches:
                continue
            last_m = matches[-1]
            raw_quotas = last_m.group(1)
            quota_note = last_m.group(2) or ""
            if '\\"' in raw_quotas:
                raw_quotas = raw_quotas.encode("utf-8").decode("unicode_escape")
            quotas_dict = json.loads(raw_quotas)

            pcts = []
            resets = []
            restored = False
            for k in GEMINI_MODEL_KEYS:
                info = quotas_dict.get(k)
                if not isinstance(info, dict):
                    continue
                pct = parse_pct(info.get("quota_remaining", "0%"))
                reset_str = info.get("quota_resets")
                reset_dt = parse_iso_utc(reset_str)
                if pct <= 0.0 and reset_dt is not None and now_utc >= reset_dt:
                    pct = 100.0
                    restored = True
                pcts.append(pct)
                if reset_str:
                    resets.append(reset_str)

            result["gemini_quota_pct"] = round(max(pcts), 1) if pcts else 0.0
            result["gemini_resets_utc"] = resets[0] if resets else None
            result["ai_credits_on"] = "AI credits are on" in quota_note
            result["restored_by_reset_timer"] = restored
            result["source"] = f"transcript:{tpath.parent.parent.parent.name}"
            return result
        except Exception:
            continue
    return result


def detect_recent_quota_error(now_utc: datetime, reset_utc_str: str = None) -> dict:
    """
    Détecte de manière déterministe une erreur quota/429 récente dans SQLite (telemetry_events).
    Une erreur antérieure à l'horodatage de reset Gemini est considérée expirée/résolue.
    """
    if not DB_PATH.exists():
        return {"detected": False, "error_msg": None, "timestamp_utc": None}

    reset_dt = parse_iso_utc(reset_utc_str)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT timestamp_utc, model_name, tool_name, status, error_msg "
            "FROM telemetry_events WHERE status != 'OK' ORDER BY id DESC LIMIT 15"
        ).fetchall()
    except sqlite3.Error:
        conn.close()
        return {"detected": False, "error_msg": None, "timestamp_utc": None}
    conn.close()

    for r in rows:
        msg = f"{r['status'] or ''} {r['error_msg'] or ''}"
        if QUOTA_ERROR_RE.search(msg):
            ev_dt = parse_iso_utc(r["timestamp_utc"])
            # Si le reset Gemini a eu lieu APRÈS l'erreur, le quota est revenu
            if reset_dt and ev_dt and now_utc >= reset_dt and reset_dt > ev_dt:
                continue
            # Ignorer une vieille erreur de plus de 5 heures
            if ev_dt and (now_utc - ev_dt).total_seconds() > 18000:
                continue
            return {
                "detected": True,
                "error_msg": (r["error_msg"] or r["status"] or "429 RESOURCE_EXHAUSTED")[:240],
                "timestamp_utc": r["timestamp_utc"],
            }
    return {"detected": False, "error_msg": None, "timestamp_utc": None}


def evaluate_gemini_state(now_utc: datetime, forced_error: str = None, forced_quota: float = None) -> dict:
    q = inspect_latest_gemini_quota(now_utc)
    if forced_quota is not None:
        q["gemini_quota_pct"] = float(forced_quota)
        q["ai_credits_on"] = False
        q["source"] = "cli_override"

    err = detect_recent_quota_error(now_utc, q.get("gemini_resets_utc"))
    if forced_error:
        err = {"detected": True, "error_msg": forced_error, "timestamp_utc": now_utc.isoformat()}

    # Règle déterministe 100 % Gemini :
    # - Erreur 429/RESOURCE_EXHAUSTED détectée -> PAUSE
    # - Quota Gemini == 0% ET AI Credits OFF -> PAUSE
    # - Sinon (Quota Gemini > 0% OU AI Credits ON sans erreur 429) -> ACTIF 100 % GEMINI
    if err["detected"]:
        paused = True
        reason = f"Erreur quota Gemini détectée ({err['error_msg']}) -> Mise en pause déterministe du studio."
    elif q["gemini_quota_pct"] <= 0.0 and not q["ai_credits_on"]:
        paused = True
        reset_info = f" (reset prévu {q['gemini_resets_utc']})" if q.get("gemini_resets_utc") else ""
        reason = f"Quota Gemini à 0% (AI Credits inactifs){reset_info} -> Mise en pause déterministe du studio."
    else:
        paused = False
        if q["gemini_quota_pct"] > 0.0:
            reason = f"Quota Gemini disponible ({q['gemini_quota_pct']:.0f}%) -> Studio actif 100 % Gemini."
        else:
            reason = "AI Credits actifs sans erreur 429 -> Studio actif 100 % Gemini."

    return {
        "paused": paused,
        "status": "PAUSED_QUOTA_GEMINI" if paused else "ACTIVE_GEMINI_100PCT",
        "reason": reason,
        "gemini_quota_pct": q["gemini_quota_pct"],
        "gemini_resets_utc": q["gemini_resets_utc"],
        "ai_credits_on": q["ai_credits_on"],
        "restored_by_reset_timer": q["restored_by_reset_timer"],
        "quota_error": err,
        "quota_source": q["source"],
        "pro_model": GEMINI_PRO_MODEL,
        "flash_model": GEMINI_FLASH_MODEL,
    }


def apply_deterministic_state(decision: dict) -> dict:
    now_iso = datetime.now(timezone.utc).isoformat()
    was_paused = PAUSE_LOCK_FILE.exists()
    if not was_paused and SENTINEL_FILE.exists():
        try:
            old = json.loads(SENTINEL_FILE.read_text(encoding="utf-8"))
            was_paused = old.get("status") == "PAUSED_QUOTA_GEMINI"
        except Exception:
            pass

    if decision["paused"]:
        transition = "STUDIO_PAUSED" if not was_paused else "STILL_PAUSED"
        PAUSE_LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        PAUSE_LOCK_FILE.write_text(
            json.dumps(
                {
                    "paused_at_utc": now_iso,
                    "status": "PAUSED_QUOTA_GEMINI",
                    "reason": decision["reason"],
                    "gemini_resets_utc": decision["gemini_resets_utc"],
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    else:
        transition = "STUDIO_RESUMED" if was_paused else "ACTIVE_OK"
        if PAUSE_LOCK_FILE.exists():
            try:
                PAUSE_LOCK_FILE.unlink()
            except OSError:
                pass

    payload = {
        "checked_at_utc": now_iso,
        "check_interval_seconds": 90,
        "policy": "100% Gemini Exclusif (Invariant 8 — Pause/Reprise Déterministe)",
        "transition": transition,
        "pause_lock_active": decision["paused"],
        **decision,
    }

    SENTINEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    SENTINEL_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if DB_PATH.exists():
        conn = sqlite3.connect(str(DB_PATH))
        cur_status_row = conn.execute("SELECT value FROM studio_state WHERE key='studio_status'").fetchone()
        cur_status = cur_status_row[0] if cur_status_row else "ACTIVE_GEMINI_100PCT"

        kv_updates = {
            "model_policy": "100% Modèles Gemini 4 Exclusif (1 Carbon • 7 Neon • 20 Hydrogen — Invariant 8)",
            "active_dra_model": GEMINI_DRA_MODEL,
            "active_pro_model": GEMINI_PRO_MODEL,
            "active_flash_model": GEMINI_FLASH_MODEL,
            "quota_status": decision["status"],
            "quota_gemini_pct": str(decision["gemini_quota_pct"]),
            "quota_ai_credits_on": "true" if decision["ai_credits_on"] else "false",
            "quota_resets_utc": str(decision["gemini_resets_utc"] or ""),
            "quota_last_check_utc": now_iso,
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

    # Rafraîchir immédiatement le snapshot Cockpit Live (port 8090)
    try:
        sys.path.insert(0, str(STUDIO_ROOT / "studio" / "scripts"))
        import org_introspector
        org_introspector.build_snapshot(write_file=True)
    except Exception:
        pass

    log_line = (
        f"[{now_iso}] [{transition}] {decision['status']} | "
        f"Gemini={decision['gemini_quota_pct']:.0f}% (AI_Credits={'ON' if decision['ai_credits_on'] else 'OFF'}) | "
        f"Lock={'PAUSED' if decision['paused'] else 'OPEN'} | {decision['reason']}"
    )
    try:
        with open(QUOTA_LOG_FILE, "a", encoding="utf-8") as lf:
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
            print(
                f"[{res['checked_at_utc']}] [{res['transition']}] {res['status']} | "
                f"Gemini={res['gemini_quota_pct']:.0f}% (AI_Credits={'ON' if res['ai_credits_on'] else 'OFF'}) | "
                f"Pro={res['pro_model']} / Flash={res['flash_model']}"
            )


if __name__ == "__main__":
    main()
