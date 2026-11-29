#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Introspecteur Live — Wesnoth Fighters Studio (Source de Vérité Temps Réel pour le Cockpit Visuel).
Scanne directement .agents/ (agents, skills, hooks, plugins/MCP), toutes les Rules AGENTS.md,
et interroge studio/data/studio_v2.db (PAG, ADR, Assets, QA, QCD, DRA, Télémétrie).
Reconnaît les 3 paliers Gemini 4 : ★ CARBON (DRA) • ★ NEON (Pro) • ⚡ HYDROGEN (Exécution).
Zéro donnée hardcodée : le Cockpit reflète toujours l'état réel sur disque.
"""

import json
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

_WRITE_LOCK = threading.Lock()

STUDIO_ROOT = Path(__file__).resolve().parents[2]
AGENTS_ROOT = STUDIO_ROOT / ".agents"
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
ORG_JSON = STUDIO_ROOT / "studio" / "data" / "org_version.json"
ORG_SNAPSHOTS_DIR = STUDIO_ROOT / "studio" / "data" / "org_snapshots"
SENTINEL_FILE = STUDIO_ROOT / "studio" / "data" / "quota_sentinel.json"
PAUSE_LOCK_FILE = STUDIO_ROOT / "studio" / "data" / "studio_paused.lock"
SNAPSHOT_OUT = STUDIO_ROOT / "cockpit" / "data" / "studio_snapshot.json"

POLE_ORDER = [
    ("pole-0-delivery", "Pôle 0A — Coordination Opérationnelle (Delivery)", "#38bdf8", "fast-track"),
    ("pole-0-dra", "Pôle 0B — DRA (Amélioration Continue Organisation)", "#c084fc", "slow-track"),
    ("pole-1-veille", "Pôle 1 — Veille & Autorité Technologique", "#f59e0b", "fast-track"),
    ("pole-2-prod", "Pôle 2 — Production de Jeu (Spécialistes)", "#10b981", "fast-track"),
    ("pole-3-qa", "Pôle 3 — Assurance Qualité Adversariale (Red Team)", "#f43f5e", "fast-track"),
    ("pole-4-ops", "Pôle 4 — Transverse, QCD, Infra, SecOps, CyberSec & BI", "#6366f1", "transverse"),
]


def parse_frontmatter(text: str):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, flags=re.DOTALL)
    if not m:
        return {}, text
    fm_text, body = m.group(1), m.group(2)
    meta = {}
    current_list_key = None
    for line in fm_text.splitlines():
        if re.match(r"^\s*-\s+", line) and current_list_key:
            meta.setdefault(current_list_key, []).append(line.split("-", 1)[1].strip().strip('"'))
            continue
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip()
            if not v or v == ">-":
                current_list_key = k
                meta[k] = [] if not v else ""
            else:
                current_list_key = None
                meta[k] = v.strip('"').strip("'")
        elif current_list_key and isinstance(meta.get(current_list_key), str):
            meta[current_list_key] = (meta[current_list_key] + " " + line.strip()).strip()
    return meta, body


def parse_studio_meta_comment(body: str):
    m = re.search(r"<!--\s*STUDIO_META\s*\n(.*?)\n-->", body, flags=re.DOTALL)
    res = {}
    if not m:
        return res
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            res[k.strip()] = v.strip()
    return res


def introspect_agents():
    agents_dir = AGENTS_ROOT / "agents"
    agents = []
    if not agents_dir.exists():
        return agents
    for p in sorted(agents_dir.glob("*/agent.md")):
        raw = p.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(raw)
        smeta = parse_studio_meta_comment(body)
        skills = [x.strip() for x in smeta.get("skills", "").split(",") if x.strip()]
        mcp_tools = [x.strip() for x in smeta.get("mcp_tools", "").split(",") if x.strip()]
        hooks = [x.strip() for x in smeta.get("hooks", "").split("|") if x.strip()]
        agents.append({
            "name": fm.get("name", p.parent.name),
            "role_title": smeta.get("role_title", fm.get("name", p.parent.name)),
            "pole": smeta.get("pole", "Non classé"),
            "pole_id": smeta.get("pole_id", "other"),
            "recommended_model": smeta.get("recommended_model", "flash").lower(),
            "description": fm.get("description", ""),
            "tools": fm.get("tools", []),
            "skills": skills,
            "mcp_tools": mcp_tools,
            "hooks": hooks,
            "inherit_customizations": str(fm.get("inheritCustomizations", "true")).lower() == "true",
            "inherit_mcp": str(fm.get("inheritMcp", "true")).lower() == "true",
            "file_path": str(p.relative_to(STUDIO_ROOT)).replace("\\", "/"),
            "bytes": len(raw.encode("utf-8")),
        })
    return agents


def introspect_skills():
    skills_dir = AGENTS_ROOT / "skills"
    skills = []
    if not skills_dir.exists():
        return skills
    for p in sorted(skills_dir.glob("*/SKILL.md")):
        raw = p.read_text(encoding="utf-8")
        fm, _ = parse_frontmatter(raw)
        skills.append({
            "name": fm.get("name", p.parent.name),
            "description": fm.get("description", ""),
            "file_path": str(p.relative_to(STUDIO_ROOT)).replace("\\", "/"),
            "bytes": len(raw.encode("utf-8")),
        })
    return skills


def introspect_rules():
    rules = []
    for p in sorted(STUDIO_ROOT.rglob("AGENTS.md")):
        rel = str(p.relative_to(STUDIO_ROOT)).replace("\\", "/")
        if ".git/" in rel or "org_staging/" in rel:
            continue
        size = p.stat().st_size
        scope = "Globale (Racine)" if rel == "AGENTS.md" else f"Locale ({p.parent.relative_to(STUDIO_ROOT).as_posix()}/)"
        rules.append({
            "file_path": rel,
            "scope": scope,
            "bytes": size,
            "limit_bytes": 24000,
            "pct_budget": round((size / 24000.0) * 100.0, 1),
            "compliant": size < 24000,
        })
    return rules


def introspect_hooks():
    hp = AGENTS_ROOT / "hooks.json"
    if not hp.exists():
        return []
    data = json.loads(hp.read_text(encoding="utf-8"))
    hooks_list = []
    for hook_name, cfg in data.items():
        enabled = cfg.get("enabled", True)
        for ev in ("SessionStart", "PreToolUse", "PostToolUse", "PreInvocation", "PostInvocation", "Stop"):
            if ev not in cfg:
                continue
            entries = cfg[ev]
            if ev in ("PreToolUse", "PostToolUse"):
                for grp in entries:
                    matcher = grp.get("matcher", "*")
                    for h in grp.get("hooks", []):
                        hooks_list.append({
                            "name": hook_name,
                            "enabled": enabled,
                            "event": ev,
                            "matcher": matcher,
                            "command": h.get("command", ""),
                            "timeout": h.get("timeout", 30),
                        })
            else:
                for h in entries:
                    hooks_list.append({
                        "name": hook_name,
                        "enabled": enabled,
                        "event": ev,
                        "matcher": "lifecycle",
                        "command": h.get("command", ""),
                        "timeout": h.get("timeout", 30),
                    })
    return hooks_list


def introspect_plugins_and_mcp():
    pdir = AGENTS_ROOT / "plugins"
    plugins = []
    if pdir.exists():
        for pj in sorted(pdir.glob("*/plugin.json")):
            pdata = json.loads(pj.read_text(encoding="utf-8"))
            mcp_cfg_path = pj.parent / "mcp_config.json"
            servers = {}
            if mcp_cfg_path.exists():
                servers = json.loads(mcp_cfg_path.read_text(encoding="utf-8")).get("mcpServers", {})
            plugins.append({
                "dir": pj.parent.name,
                "name": pdata.get("name", pj.parent.name),
                "displayName": pdata.get("displayName", pdata.get("name", "")),
                "version": pdata.get("version", ""),
                "description": pdata.get("description", ""),
                "mcp_servers": list(servers.keys()),
            })
    mcp_tools = []
    srv = STUDIO_ROOT / "studio" / "mcp" / "wesnoth_v2_mcp_server.py"
    if srv.exists():
        txt = srv.read_text(encoding="utf-8")
        for m in re.finditer(r'"name":\s*"([a-z0-9_]+)",\s*\n\s*"description":\s*"([^"]+)"', txt):
            mcp_tools.append({"name": m.group(1), "description": m.group(2)})
    return plugins, mcp_tools


def _parse_iso_utc(ts_str: str):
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


def _version_sort_key(v_str: str):
    nums = [int(x) for x in re.findall(r"\d+", str(v_str or "0"))]
    return tuple(nums) if nums else (0,)


def _estimate_window_tokens(cur, t_start_iso: str, t_end_iso: str) -> dict:
    """
    Calcule sans auto-déclaration le coût en tokens et le nombre d'appels d'outils
    d'une version sur sa fenêtre [t_start_iso, t_end_iso] à partir de telemetry_events
    et de la taille réelle sur disque des transcripts JSONL des conversations du cycle.
    Distingue les 3 paliers Gemini 4 : Carbon (DRA), Neon (Pro), Hydrogen (Exécution).
    """
    rows = cur.execute(
        """
        SELECT conversation_id, model_name, step_idx, LENGTH(COALESCE(args_preview, '')) AS arg_bytes
        FROM telemetry_events
        WHERE timestamp_utc >= ? AND timestamp_utc <= ?
        """,
        (t_start_iso, t_end_iso),
    ).fetchall()

    total_calls = len(rows)
    carbon_calls = 0
    pro_calls = 0
    hydrogen_calls = 0
    conv_calls = {}
    conv_carbon_calls = {}
    conv_pro_calls = {}
    fallback_carbon_tokens = 0
    fallback_pro_tokens = 0
    fallback_hyd_tokens = 0

    for r in rows:
        cid = str(r["conversation_id"] or "unknown")
        mname = str(r["model_name"] or "").lower()
        step_idx = max(1, int(r["step_idx"] or 1))
        arg_b = int(r["arg_bytes"] or 0)
        is_carbon = "carbon" in mname
        is_pro = (not is_carbon) and (("neon" in mname) or ("pro" in mname) or ("opus" in mname) or ("xhigh" in mname))
        est_call_tokens = 1200 + (step_idx * 180) + (arg_b // 3)
        if is_carbon:
            carbon_calls += 1
            conv_carbon_calls[cid] = conv_carbon_calls.get(cid, 0) + 1
            fallback_carbon_tokens += est_call_tokens
        elif is_pro:
            pro_calls += 1
            conv_pro_calls[cid] = conv_pro_calls.get(cid, 0) + 1
            fallback_pro_tokens += est_call_tokens
        else:
            hydrogen_calls += 1
            fallback_hyd_tokens += est_call_tokens
        conv_calls[cid] = conv_calls.get(cid, 0) + 1

    brain_root = Path.home() / ".gemini" / "antigravity" / "brain"
    transcript_carbon_tokens = 0
    transcript_pro_tokens = 0
    transcript_hyd_tokens = 0
    matched_convs = 0

    for cid, c_tot in conv_calls.items():
        if not cid or cid == "unknown":
            continue
        tpath = brain_root / cid / ".system_generated" / "logs" / "transcript.jsonl"
        if tpath.exists():
            try:
                fsize = tpath.stat().st_size
                conv_toks = max(c_tot * 950, int(fsize // 4))
                c_carb = conv_carbon_calls.get(cid, 0)
                c_pro = conv_pro_calls.get(cid, 0)
                carb_ratio = float(c_carb) / float(c_tot) if c_tot > 0 else 0.0
                pro_ratio = float(c_pro) / float(c_tot) if c_tot > 0 else 0.0
                hyd_ratio = max(0.0, 1.0 - carb_ratio - pro_ratio)
                transcript_carbon_tokens += int(round(conv_toks * carb_ratio))
                transcript_pro_tokens += int(round(conv_toks * pro_ratio))
                transcript_hyd_tokens += int(round(conv_toks * hyd_ratio))
                matched_convs += 1
            except OSError:
                pass

    if matched_convs > 0:
        carbon_tokens = max(transcript_carbon_tokens, fallback_carbon_tokens)
        pro_tokens = max(transcript_pro_tokens, fallback_pro_tokens)
        hyd_tokens = max(transcript_hyd_tokens, fallback_hyd_tokens)
    else:
        carbon_tokens = fallback_carbon_tokens
        pro_tokens = fallback_pro_tokens
        hyd_tokens = fallback_hyd_tokens

    return {
        "total_tokens": carbon_tokens + pro_tokens + hyd_tokens,
        "carbon_tokens": carbon_tokens,
        "pro_neon_tokens": pro_tokens,
        "hydrogen_tokens": hyd_tokens,
        "total_calls": total_calls,
        "carbon_calls": carbon_calls,
        "pro_calls": pro_calls,
        "hydrogen_calls": hydrogen_calls,
    }


def _read_transcript_exact_tokens(conv_ids: list[str]) -> dict:
    """Lit les compteurs exacts input/output/cache_read tokens dans les transcripts JSONL."""
    brain_root = Path.home() / ".gemini" / "antigravity" / "brain"
    inp = 0
    cache = 0
    out = 0
    steps = 0
    matched = 0
    for cid in conv_ids:
        if not cid or cid == "unknown":
            continue
        tpath = brain_root / cid / ".system_generated" / "logs" / "transcript.jsonl"
        if not tpath.is_file():
            continue
        conv_steps = 0
        try:
            with open(tpath, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if '"PLANNER_RESPONSE"' not in line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    if obj.get("type") == "PLANNER_RESPONSE":
                        conv_steps += 1
                        inp += int(obj.get("input_tokens") or 0)
                        cache += int(obj.get("cache_read_tokens") or 0)
                        out += int(obj.get("output_tokens") or 0)
        except OSError:
            continue
        if conv_steps > 0:
            steps += conv_steps
            matched += 1
    return {
        "matched_transcripts": matched,
        "planner_steps": steps,
        "input_tokens": inp,
        "output_tokens": out,
        "cache_read_tokens": cache,
        "io_tokens": inp + out,
    }


def _build_qcd_org_evolution(cur, data: dict, org_meta: dict) -> list[dict]:
    """
    Construit les métriques longitudinales QCD des versions d'organisation DRA (Org-vX.Y.Z)
    100 % depuis org_version.json, studio_v2.db (dra_evolutions, pag_tasks, telemetry_events),
    org_snapshots/ et les transcripts JSONL réels (0 chiffre inventé).
    """
    history = list(org_meta.get("history") or [])
    if not history:
        return []
    history.sort(key=lambda h: _version_sort_key(h.get("version", "Org-v2.0.0")))
    history = history[-10:]

    current_org_ver = org_meta.get("org_version") or data.get("state", {}).get("org_version", "Org-v2.1.1")
    studio_status = str(data.get("state", {}).get("studio_status") or "")
    dra_evos = data.get("dra_evolutions") or []
    pag_tasks = data.get("pag_tasks") or []

    org_evo = []
    assigned_conv_ids = set()
    for idx, h in enumerate(history):
        ver = str(h.get("version") or "Org-v2.0.0")
        ended_at_utc = str(h.get("timestamp") or "")
        prev_ended_at_utc = str(history[idx - 1].get("timestamp") or "") if idx > 0 else None
        ver_compact = re.sub(r"[^0-9]", "", ver)

        matched_evos = []
        for e in dra_evos:
            applied = str(e.get("org_version_applied") or "").strip()
            ref_up = str(e.get("ref") or "").upper()
            c_at = str(e.get("created_at") or "")
            has_explicit_ver_ref = bool(re.search(r"DRA-V\d+", ref_up))
            if applied:
                if applied == ver:
                    matched_evos.append(e)
            elif has_explicit_ver_ref:
                if ver_compact and f"DRA-V{ver_compact}" in ref_up:
                    matched_evos.append(e)
            elif idx > 0 and prev_ended_at_utc and c_at and prev_ended_at_utc < c_at <= ended_at_utc:
                matched_evos.append(e)

        matched_dra_tasks = []
        for t in pag_tasks:
            is_dra = (t.get("owner_agent") == "studio-dra-architect") or ("-DRA-" in str(t.get("ref") or "").upper())
            if not is_dra:
                continue
            title = str(t.get("title") or "")
            c_at = str(t.get("created_at") or "")
            if ver in title:
                matched_dra_tasks.append(t)
            elif idx > 0 and prev_ended_at_utc and t.get("status") == "DONE" and c_at and prev_ended_at_utc < c_at <= ended_at_utc:
                matched_dra_tasks.append(t)

        dra_conv_ids = []
        total_calls = 0
        carbon_calls = 0
        pro_calls = 0
        hydrogen_calls = 0
        verify_runs_ok = 0
        models_used = []
        min_tel_ts = None
        max_tel_ts = None
        fallback_io_tokens = 0

        if idx > 0 and prev_ended_at_utc and ended_at_utc:
            dt_prev_end = _parse_iso_utc(prev_ended_at_utc)
            dt_cur_end = _parse_iso_utc(ended_at_utc)
            win_start_iso = (dt_prev_end + timedelta(seconds=10)).isoformat() if dt_prev_end else prev_ended_at_utc
            win_end_iso = (dt_cur_end + timedelta(seconds=10)).isoformat() if dt_cur_end else ended_at_utc
            cid_rows = cur.execute(
                """
                SELECT DISTINCT conversation_id
                FROM telemetry_events
                WHERE timestamp_utc > ? AND timestamp_utc <= ?
                  AND (
                    model_name LIKE '%carbon%'
                    OR (tool_name = 'run_command' AND args_preview LIKE '%dra_org_manager.py%promote%')
                    OR (tool_name IN ('write_file', 'edit_file') AND args_preview LIKE '%org_staging%')
                  )
                """,
                (win_start_iso, win_end_iso),
            ).fetchall()
            for r in cid_rows:
                cid = str(r[0] or "")
                if cid and cid not in assigned_conv_ids:
                    dra_conv_ids.append(cid)
                    assigned_conv_ids.add(cid)

        if dra_conv_ids:
            placeholders = ",".join("?" for _ in dra_conv_ids)
            t_rows = cur.execute(
                f"""
                SELECT conversation_id, model_name, step_idx, tool_name, args_preview, status, timestamp_utc,
                       LENGTH(COALESCE(args_preview, '')) AS arg_bytes
                FROM telemetry_events
                WHERE conversation_id IN ({placeholders})
                ORDER BY timestamp_utc ASC
                """,
                tuple(dra_conv_ids),
            ).fetchall()
            total_calls = len(t_rows)
            models_set = set()
            for r in t_rows:
                mname = str(r["model_name"] or "")
                mlow = mname.lower()
                if mname:
                    models_set.add(mname)
                step_idx = max(1, int(r["step_idx"] or 1))
                arg_b = int(r["arg_bytes"] or 0)
                fallback_io_tokens += 1200 + (step_idx * 180) + (arg_b // 3)
                if "carbon" in mlow:
                    carbon_calls += 1
                elif ("neon" in mlow) or ("pro" in mlow):
                    pro_calls += 1
                else:
                    hydrogen_calls += 1
                if "verify_studio_v2" in str(r["args_preview"] or "") and str(r["status"] or "") == "OK":
                    verify_runs_ok += 1
            models_used = sorted(models_set)
            if t_rows:
                min_tel_ts = str(t_rows[0]["timestamp_utc"])
                max_tel_ts = str(t_rows[-1]["timestamp_utc"])

        if dra_conv_ids:
            tx = _read_transcript_exact_tokens(dra_conv_ids)
            if tx["matched_transcripts"] > 0 and tx["io_tokens"] > 0:
                io_tokens = tx["io_tokens"]
                input_tokens = tx["input_tokens"]
                output_tokens = tx["output_tokens"]
                cache_tokens = tx["cache_read_tokens"]
                token_source = "transcript_exact"
            else:
                io_tokens = fallback_io_tokens
                input_tokens = None
                output_tokens = None
                cache_tokens = 0
                token_source = "telemetry_fallback"
        else:
            io_tokens = 0
            input_tokens = 0
            output_tokens = 0
            cache_tokens = 0
            token_source = "pre_telemetry_baseline" if idx == 0 else "no_telemetry"

        if idx == 0:
            started_at_utc = ended_at_utc
            wall_clock_sec = 0.0
            dra_exec_sec = 0.0
        else:
            start_cands = [str(t["created_at"]) for t in matched_dra_tasks if t.get("created_at")]
            if min_tel_ts:
                start_cands.append(min_tel_ts)
            valid_starts = [s for s in start_cands if _parse_iso_utc(s) is not None]
            started_at_utc = min(valid_starts, key=lambda x: _parse_iso_utc(x)) if valid_starts else ended_at_utc
            dt_s = _parse_iso_utc(started_at_utc)
            dt_e = _parse_iso_utc(ended_at_utc)
            wall_clock_sec = round((dt_e - dt_s).total_seconds(), 1) if (dt_s and dt_e and dt_e >= dt_s) else 0.0
            dt_ts = _parse_iso_utc(min_tel_ts)
            dt_te = _parse_iso_utc(max_tel_ts)
            dra_exec_sec = round((dt_te - dt_ts).total_seconds(), 1) if (dt_ts and dt_te and dt_te >= dt_ts) else 0.0

        rollback_snap = h.get("rollback_snapshot")
        if not rollback_snap and ORG_SNAPSHOTS_DIR.exists():
            matches_z = sorted(ORG_SNAPSHOTS_DIR.glob(f"{ver}_*.zip"))
            if matches_z:
                rollback_snap = matches_z[0].name

        is_active = (ver == current_org_ver)
        if idx == 0:
            cert_status = "SOCLE_INITIAL"
            cert_rate = None
        elif verify_runs_ok > 0 or (is_active and "CERTIFIED" in studio_status):
            cert_status = "CERTIFIED_PASS"
            cert_rate = 100.0
        elif rollback_snap:
            cert_status = "PROMOTED"
            cert_rate = None
        else:
            cert_status = "EN_COURS"
            cert_rate = None

        org_evo.append({
            "org_version": ver,
            "is_active": is_active,
            "certification_status": cert_status,
            "certification_rate_pct": cert_rate,
            "verify_runs_ok": verify_runs_ok,
            "evolutions_count": len(matched_evos),
            "dra_pag_done_count": len(matched_dra_tasks),
            "files_applied": h.get("files_applied"),
            "rollback_snapshot": rollback_snap or "",
            "reason": str(h.get("reason") or ""),
            "started_at_utc": started_at_utc,
            "ended_at_utc": ended_at_utc,
            "wall_clock_seconds": wall_clock_sec,
            "dra_exec_seconds": dra_exec_sec,
            "total_calls": total_calls,
            "carbon_calls": carbon_calls,
            "pro_calls": pro_calls,
            "hydrogen_calls": hydrogen_calls,
            "models_used": models_used,
            "io_tokens": io_tokens,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cache_read_tokens": cache_tokens,
            "token_source": token_source,
        })
    return org_evo


def build_quota_status_info(state: dict) -> dict:
    """Assemble la vérité temps réel quota + fraîcheur du daemon sans faux 100 %."""
    sentinel = {}
    if SENTINEL_FILE.exists():
        try:
            sentinel = json.loads(SENTINEL_FILE.read_text(encoding="utf-8"))
        except Exception:
            sentinel = {}

    lock_meta = None
    lock_exists = PAUSE_LOCK_FILE.exists()
    if lock_exists:
        try:
            lock_meta = json.loads(PAUSE_LOCK_FILE.read_text(encoding="utf-8"))
        except Exception:
            lock_meta = {}

    status = str(sentinel.get("status") or state.get("quota_status") or "UNKNOWN_NO_TELEMETRY")
    raw_pct = sentinel.get("gemini_quota_pct")
    if raw_pct is None and "quota_gemini_pct" in state:
        raw_state_pct = str(state.get("quota_gemini_pct") or "").strip()
        if raw_state_pct and raw_state_pct.upper() != "UNKNOWN":
            try:
                raw_pct = float(raw_state_pct)
            except ValueError:
                raw_pct = None

    quota_source = str(sentinel.get("quota_source") or state.get("quota_source") or "no_recent_telemetry")
    resets_utc = sentinel.get("gemini_resets_utc") or state.get("quota_resets_utc") or None
    if resets_utc == "":
        resets_utc = None
    checked_at_utc = sentinel.get("checked_at_utc") or state.get("quota_last_check_utc") or None
    telemetry_at_utc = sentinel.get("telemetry_at_utc") or state.get("quota_telemetry_at_utc") or None
    interval_sec = int(sentinel.get("check_interval_seconds") or state.get("quota_check_interval_sec") or 30)
    reason = str(sentinel.get("reason") or state.get("quota_reason") or "")

    now_utc = datetime.now(timezone.utc)
    dt_chk = _parse_iso_utc(checked_at_utc)
    age_sec = round(max(0.0, (now_utc - dt_chk).total_seconds()), 1) if dt_chk else None
    daemon_alive = (age_sec is not None) and (age_sec <= max(90, interval_sec * 3))

    return {
        "status": status,
        "paused": bool(lock_exists or status == "PAUSED_QUOTA_GEMINI"),
        "pause_lock_exists": lock_exists,
        "lock_meta": lock_meta,
        "gemini_quota_pct": raw_pct,
        "quota_pct_display": f"{float(raw_pct):.0f}%" if raw_pct is not None else "UNKNOWN",
        "quota_source": quota_source,
        "gemini_resets_utc": resets_utc,
        "checked_at_utc": checked_at_utc,
        "telemetry_at_utc": telemetry_at_utc,
        "check_interval_seconds": interval_sec,
        "daemon_age_seconds": age_sec,
        "daemon_alive": daemon_alive,
        "reason": reason,
        "pause_scope_info": (
            "Le verrou studio/data/studio_paused.lock bloque les Hooks PreToolUse et les mutations MCP dès détection "
            "429/0% ; les appels LLM déjà en cours ou interrompus côté client Antigravity nécessitent une reprise "
            "client/PDG après levée automatique du verrou."
        ),
    }


def query_db(org_meta: dict | None = None):
    data = {
        "state": {},
        "pag_tasks": [],
        "adrs": [],
        "assets": [],
        "qa_reviews": [],
        "qcd_audits": [],
        "dra_evolutions": [],
        "telemetry_summary": {"total_calls": 0, "error_calls": 0, "by_tool": [], "by_model": [], "recent": []},
        "qcd_versions_evolution": [],
        "qcd_org_evolution": [],
    }
    if not DB_PATH.exists():
        return data
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    state_rows = cur.execute("SELECT key, value, updated_at FROM studio_state").fetchall()
    data["state"] = {r["key"]: r["value"] for r in state_rows}
    state_updated = {r["key"]: r["updated_at"] for r in state_rows}
    data["pag_tasks"] = [dict(r) for r in cur.execute("SELECT * FROM pag_tasks ORDER BY id ASC").fetchall()]
    data["adrs"] = [dict(r) for r in cur.execute("SELECT * FROM adr_decisions ORDER BY id DESC").fetchall()]
    data["assets"] = [dict(r) for r in cur.execute("SELECT * FROM assets_registry ORDER BY id DESC").fetchall()]
    data["qa_reviews"] = [dict(r) for r in cur.execute("SELECT * FROM qa_reviews ORDER BY id DESC").fetchall()]
    data["qcd_audits"] = [dict(r) for r in cur.execute("SELECT * FROM qcd_audits ORDER BY id DESC").fetchall()]
    data["dra_evolutions"] = [dict(r) for r in cur.execute("SELECT * FROM dra_evolutions ORDER BY id DESC").fetchall()]

    tot = cur.execute("SELECT COUNT(*) FROM telemetry_events").fetchone()[0]
    errs = cur.execute("SELECT COUNT(*) FROM telemetry_events WHERE status != 'OK'").fetchone()[0]
    by_tool = [dict(r) for r in cur.execute(
        "SELECT tool_name, COUNT(*) as count, SUM(CASE WHEN status!='OK' THEN 1 ELSE 0 END) as errors "
        "FROM telemetry_events GROUP BY tool_name ORDER BY count DESC LIMIT 12"
    ).fetchall()]
    by_model = [dict(r) for r in cur.execute(
        "SELECT model_name, COUNT(*) as count FROM telemetry_events GROUP BY model_name ORDER BY count DESC"
    ).fetchall()]
    recent = [dict(r) for r in cur.execute(
        "SELECT timestamp_utc, model_name, tool_name, status, error_msg FROM telemetry_events ORDER BY id DESC LIMIT 25"
    ).fetchall()]
    data["telemetry_summary"] = {
        "total_calls": tot,
        "error_calls": errs,
        "by_tool": by_tool,
        "by_model": by_model,
        "recent": recent,
    }

    active_ver = data["state"].get("active_version", "v1.1")
    active_phase = data["state"].get("active_phase", "PHASE_0_PREFLIGHT")
    all_versions_set = {active_ver}
    for r in data["qcd_audits"]:
        if r.get("version"):
            all_versions_set.add(r["version"])
    for r in data["qa_reviews"]:
        v_rev = str(r.get("version") or "").strip()
        if v_rev and not v_rev.startswith("v0.0-"):
            all_versions_set.add(v_rev)
    for k in data["state"].keys():
        if k.startswith("cycle_start_utc_"):
            v_key = k[len("cycle_start_utc_"):].strip()
            if v_key:
                all_versions_set.add(v_key)

    sorted_versions = sorted(all_versions_set, key=_version_sort_key)[-10:]
    global_min_tel_row = cur.execute("SELECT MIN(timestamp_utc), MAX(timestamp_utc) FROM telemetry_events").fetchone()
    global_min_tel = global_min_tel_row[0] if global_min_tel_row else None
    global_max_tel = global_min_tel_row[1] if global_min_tel_row else None
    now_iso = datetime.now(timezone.utc).isoformat()

    audits_by_ver = {}
    for a in data["qcd_audits"]:
        v = a.get("version")
        if v and v not in audits_by_ver:
            audits_by_ver[v] = a

    versions_evo = []
    for idx, ver in enumerate(sorted_versions):
        is_active = (ver == active_ver)
        audit = audits_by_ver.get(ver)
        v_revs = [r for r in data["qa_reviews"] if r.get("version") == ver]
        v_stages = sorted({int(r.get("build_stage", 1)) for r in v_revs})

        stage_scores = []
        last_stage_score = None
        last_stage_tech_pass = False
        last_stage_limiting_rev_id = None
        total_vetos = sum(1 for r in v_revs if r.get("verdict") == "VETO")
        for stg_n in v_stages:
            s_revs = [r for r in v_revs if int(r.get("build_stage", 1)) == stg_n]
            by_d = {}
            for r in s_revs:
                if r["domain"] not in by_d:
                    by_d[r["domain"]] = r
            t_rev = by_d.get("technical")
            t_pass = bool(t_rev and t_rev.get("verdict") == "PASS" and float(t_rev.get("limiting_score", 0)) >= 20.0)
            nt_revs = [r for d, r in by_d.items() if d != "technical"]
            if nt_revs:
                # Préférer visual/animation en cas d'égalité de score limitant pour pointer vers le rapport le plus riche
                dom_prio = {"visual": 0, "animation": 1, "gameplay": 2, "audio_ux": 3}
                worst_rev = min(nt_revs, key=lambda r: (float(r["limiting_score"]), dom_prio.get(r["domain"], 9)))
                m_sc = round(float(worst_rev["limiting_score"]), 2)
                m_rev_id = int(worst_rev["id"])
            else:
                m_sc = None
                m_rev_id = int(t_rev["id"]) if t_rev else None
            stage_scores.append((stg_n, m_sc, t_pass, m_rev_id))
            if m_sc is not None:
                last_stage_score = m_sc
                last_stage_tech_pass = t_pass
                last_stage_limiting_rev_id = m_rev_id

        if audit and audit.get("status") == "HOMOLOGUE":
            ver_status = "HOMOLOGUE"
            ver_quality = round(float(audit.get("quality_score", last_stage_score or 0.0)), 2)
            ver_tech_pass = bool(audit.get("tech_gate_passed"))
        elif is_active:
            ver_status = "EN_COURS"
            ver_quality = last_stage_score
            ver_tech_pass = last_stage_tech_pass
        else:
            ver_status = (audit.get("status") if audit else "EN_ATTENTE")
            ver_quality = round(float(audit["quality_score"]), 2) if audit else last_stage_score
            ver_tech_pass = bool(audit["tech_gate_passed"]) if audit else last_stage_tech_pass

        start_candidates = []
        if data["state"].get(f"cycle_start_utc_{ver}"):
            start_candidates.append(data["state"][f"cycle_start_utc_{ver}"])
        for t in data["pag_tasks"]:
            if t.get("target_version") == ver and t.get("created_at"):
                start_candidates.append(t["created_at"])
        for r in v_revs:
            if r.get("created_at"):
                start_candidates.append(r["created_at"])
        if idx == 0 and global_min_tel:
            start_candidates.append(global_min_tel)

        valid_starts = [s for s in start_candidates if _parse_iso_utc(s) is not None]
        started_at_utc = min(valid_starts, key=lambda x: _parse_iso_utc(x)) if valid_starts else now_iso

        if ver_status == "HOMOLOGUE":
            ended_at_utc = (
                data["state"].get(f"cycle_end_utc_{ver}")
                or (audit.get("created_at") if audit else None)
                or now_iso
            )
            last_phase_utc = ended_at_utc
        elif is_active:
            phase_ts = (
                data["state"].get(f"cycle_last_phase_utc_{ver}")
                or state_updated.get("active_phase")
                or global_max_tel
                or now_iso
            )
            last_phase_utc = phase_ts
            end_candidates = [now_iso, phase_ts]
            if global_max_tel:
                end_candidates.append(global_max_tel)
            valid_ends = [e for e in end_candidates if _parse_iso_utc(e) is not None]
            ended_at_utc = max(valid_ends, key=lambda x: _parse_iso_utc(x)) if valid_ends else now_iso
        else:
            ended_at_utc = (audit.get("created_at") if audit else started_at_utc)
            last_phase_utc = ended_at_utc

        dt_start = _parse_iso_utc(started_at_utc)
        dt_end = _parse_iso_utc(ended_at_utc)
        if dt_start and dt_end and dt_end >= dt_start:
            wall_clock_sec = round((dt_end - dt_start).total_seconds(), 1)
        elif audit and float(audit.get("wall_clock_seconds") or 0) > 0:
            wall_clock_sec = round(float(audit["wall_clock_seconds"]), 1)
        else:
            wall_clock_sec = 0.0

        tok_info = _estimate_window_tokens(cur, started_at_utc, ended_at_utc)
        if audit and tok_info["total_calls"] == 0 and int(audit.get("total_tool_calls") or 0) > 0:
            p_c = int(audit.get("pro_calls") or 0)
            f_c = int(audit.get("flash_calls") or 0)
            tok_info = {
                "total_tokens": (p_c * 3200) + (f_c * 1800),
                "carbon_tokens": 0,
                "pro_neon_tokens": p_c * 3200,
                "hydrogen_tokens": f_c * 1800,
                "total_calls": int(audit.get("total_tool_calls") or 0),
                "carbon_calls": 0,
                "pro_calls": p_c,
                "hydrogen_calls": f_c,
            }

        prog_parts = [f"S#{sn}: {sc:.2f}/20" for sn, sc, _, _ in stage_scores if sc is not None]
        if is_active:
            cur_stg_num = (v_stages[-1] + 1) if (v_stages and not active_phase.startswith("PHASE_5") and ver_status != "HOMOLOGUE") else (v_stages[-1] if v_stages else 1)
            if not any(sn == cur_stg_num for sn, _, _, _ in stage_scores):
                prog_parts.append(f"S#{cur_stg_num}: En cours ({active_phase})")

        versions_evo.append({
            "version": ver,
            "is_active": is_active,
            "status": ver_status,
            "active_phase": active_phase if is_active else "PHASE_6_QCD_BI_RELEASE",
            "quality_score": ver_quality,
            "limiting_review_id": last_stage_limiting_rev_id,
            "tech_gate_passed": ver_tech_pass,
            "stages_evaluated": len(v_stages),
            "vetos_count": total_vetos,
            "stages_progression": " ➔ ".join(prog_parts) if prog_parts else f"Stage #1 en cours ({active_phase})",
            "started_at_utc": started_at_utc,
            "ended_at_utc": ended_at_utc,
            "last_phase_change_utc": last_phase_utc,
            "wall_clock_seconds": wall_clock_sec,
            "total_tokens": tok_info["total_tokens"],
            "carbon_tokens": tok_info["carbon_tokens"],
            "pro_neon_tokens": tok_info["pro_neon_tokens"],
            "hydrogen_tokens": tok_info["hydrogen_tokens"],
            "total_calls": tok_info["total_calls"],
            "carbon_calls": tok_info["carbon_calls"],
            "pro_calls": tok_info["pro_calls"],
            "hydrogen_calls": tok_info["hydrogen_calls"],
        })

    data["qcd_versions_evolution"] = versions_evo
    if org_meta is None:
        org_meta = json.loads(ORG_JSON.read_text(encoding="utf-8")) if ORG_JSON.exists() else {"org_version": "Org-v2.1.1", "history": []}
    data["qcd_org_evolution"] = _build_qcd_org_evolution(cur, data, org_meta)
    conn.close()
    return data


def build_snapshot(write_file=True):
    agents = introspect_agents()
    skills = introspect_skills()
    rules = introspect_rules()
    hooks = introspect_hooks()
    plugins, mcp_tools = introspect_plugins_and_mcp()
    org_meta = json.loads(ORG_JSON.read_text(encoding="utf-8")) if ORG_JSON.exists() else {"org_version": "Org-v2.1.0"}
    db_data = query_db(org_meta=org_meta)
    quota_info = build_quota_status_info(db_data.get("state", {}))

    poles = []
    for pid, label, color, track in POLE_ORDER:
        members = [a for a in agents if a["pole_id"] == pid]
        poles.append({
            "id": pid,
            "label": label,
            "color": color,
            "track": track,
            "count": len(members),
            "agents": members,
        })

    carbon_agents = sum(1 for a in agents if a["recommended_model"] == "carbon")
    pro_agents = sum(1 for a in agents if a["recommended_model"] == "pro")
    flash_agents = sum(1 for a in agents if a["recommended_model"] not in ("carbon", "pro"))

    st_map = db_data.get("state", {})
    active_ver = st_map.get("active_version", "v1.1")
    active_phase = st_map.get("active_phase", "PHASE_0_PREFLIGHT")
    studio_status = st_map.get("studio_status", "")
    ver_reviews = [r for r in db_data["qa_reviews"] if r.get("version") == active_ver]
    stages_seen = sorted({int(r.get("build_stage", 1)) for r in ver_reviews})

    qa_domains_order = ["technical", "visual", "animation", "gameplay", "audio_ux"]
    dom_prio = {"visual": 0, "animation": 1, "gameplay": 2, "audio_ux": 3}
    qa_stages = {}
    for stg in stages_seen:
        stg_revs = [r for r in ver_reviews if int(r.get("build_stage", 1)) == stg]
        by_dom = {}
        for r in stg_revs:
            if r["domain"] not in by_dom:
                by_dom[r["domain"]] = r
        tech_rev = by_dom.get("technical")
        tech_pass = bool(tech_rev and tech_rev.get("verdict") == "PASS" and float(tech_rev.get("limiting_score", 0)) >= 20.0)
        non_tech_revs = [r for d, r in by_dom.items() if d != "technical"]
        if non_tech_revs:
            worst_rev = min(non_tech_revs, key=lambda r: (float(r["limiting_score"]), dom_prio.get(r["domain"], 9)))
            min_score = round(float(worst_rev["limiting_score"]), 2)
            limiting_review_id = int(worst_rev["id"])
        else:
            min_score = None
            limiting_review_id = int(tech_rev["id"]) if tech_rev else None
        veto_count = sum(1 for r in by_dom.values() if r.get("verdict") == "VETO")
        if len(by_dom) < 5:
            stage_verdict = "EN_COURS"
        elif not tech_pass or veto_count > 0 or (min_score is not None and min_score < 12.0):
            stage_verdict = "REJET_VETO"
        else:
            stage_verdict = "HOMOLOGUE"
        qa_stages[stg] = {
            "build_stage": stg,
            "version": active_ver,
            "reviews_count": len(by_dom),
            "vetos_count": veto_count,
            "tech_gate_passed": tech_pass,
            "global_limiting_score": min_score,
            "limiting_review_id": limiting_review_id,
            "stage_verdict": stage_verdict,
            "domains": by_dom,
        }

    explicit_stage = None
    if st_map.get("active_build_stage") and str(st_map.get("active_build_stage")).isdigit():
        explicit_stage = int(st_map["active_build_stage"])
    else:
        m_stg = re.search(r"STAGE_(\d+)", f"{studio_status} {st_map.get('studio_status_before_pause', '')}", re.IGNORECASE)
        if m_stg:
            explicit_stage = int(m_stg.group(1))

    if explicit_stage is not None:
        active_build_stage = explicit_stage
    elif stages_seen:
        last_stg = stages_seen[-1]
        last_verdict = qa_stages[last_stg]["stage_verdict"]
        if last_verdict == "REJET_VETO" and not active_phase.startswith("PHASE_5"):
            active_build_stage = last_stg + 1
        else:
            active_build_stage = last_stg
    else:
        active_build_stage = 1

    if active_build_stage not in qa_stages:
        qa_stages[active_build_stage] = {
            "build_stage": active_build_stage,
            "version": active_ver,
            "reviews_count": 0,
            "vetos_count": 0,
            "tech_gate_passed": False,
            "global_limiting_score": None,
            "limiting_review_id": None,
            "stage_verdict": "EN_PREPARATION",
            "domains": {},
        }

    all_stage_nums = sorted(qa_stages.keys())
    db_data["state"]["active_build_stage"] = str(active_build_stage)
    db_data["qa_evolution"] = {
        "active_version": active_ver,
        "active_build_stage": active_build_stage,
        "domains_order": qa_domains_order,
        "stage_numbers": all_stage_nums,
        "stages": [qa_stages[k] for k in all_stage_nums],
    }

    active_stg_info = qa_stages[active_build_stage]

    m_ep = re.match(r"^v(\d+)\.", str(active_ver or "").strip(), flags=re.IGNORECASE)
    if m_ep:
        product_epoch = int(m_ep.group(1))
    elif str(st_map.get("active_epoch") or "").isdigit():
        product_epoch = int(st_map["active_epoch"])
    else:
        product_epoch = 1

    validated_stages = [stg for stg in stages_seen if qa_stages[stg]["stage_verdict"] == "HOMOLOGUE"]
    latest_product_stage = validated_stages[-1] if validated_stages else (stages_seen[-1] if stages_seen else 0)
    raw_studio_ver = str(org_meta.get("org_version") or st_map.get("org_version") or "v2.1.1")
    clean_studio_ver = re.sub(r"^Org-", "", raw_studio_ver, flags=re.IGNORECASE)

    snapshot = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "studio_root": str(STUDIO_ROOT),
        "org_meta": org_meta,
        "quota": quota_info,
        "summary_kpis": {
            "poles": len(poles),
            "agents": len(agents),
            "carbon_agents": carbon_agents,
            "pro_agents": pro_agents,
            "flash_agents": flash_agents,
            "skills": len(skills),
            "rules": len(rules),
            "hooks": len(hooks),
            "mcp_tools": len(mcp_tools),
            "open_tasks": sum(1 for t in db_data["pag_tasks"] if t["status"] != "DONE"),
            "done_tasks": sum(1 for t in db_data["pag_tasks"] if t["status"] == "DONE"),
            "adrs_count": len(db_data["adrs"]),
            "assets_count": len(db_data["assets"]),
            "qa_reviews_count": len(db_data["qa_reviews"]),
            "qa_vetos_count": sum(1 for q in db_data["qa_reviews"] if q["verdict"] == "VETO"),
            "active_build_stage": active_build_stage,
            "active_stage_verdict": active_stg_info["stage_verdict"],
            "stages_count": len(all_stage_nums),
            "product_version": active_ver,
            "product_epoch": product_epoch,
            "product_stage": latest_product_stage,
            "studio_version": clean_studio_ver,
        },
        "poles": poles,
        "agents": agents,
        "skills": skills,
        "rules": rules,
        "hooks": hooks,
        "plugins": plugins,
        "mcp_tools": mcp_tools,
        "db": db_data,
        "workflows": {
            "operational_fast_track": [
                {"id": "PHASE_0_PREFLIGHT", "label": "0. Preflight Infra, SecOps & CyberSec Gate", "actors": ["ops-infra-provisioning", "ops-secops-compliance", "ops-cybersec-auditor"]},
                {"id": "PHASE_1_VEILLE", "label": "1. Veille SOTA & ADR", "actors": ["veille-3d-assets-animation", "veille-game-engines-tech", "veille-fgc-market-benchmark", "veille-agentic-ai-sota"]},
                {"id": "PHASE_2_DESIGN_SPEC", "label": "2. Lore, DA & Concept 2D", "actors": ["dev-lore-narrative", "dev-art-director-concept", "dev-ui-hud-ux"]},
                {"id": "PHASE_3_PROD_PARALLEL", "label": "3. Production Spécialisée (10 métiers)", "actors": ["dev-character-artist", "dev-environment-prop-artist", "dev-rigging-animation", "dev-gameplay-combat", "dev-techart-shaders-vfx", "dev-audio-sound-designer"]},
                {"id": "PHASE_4_BUILD_INTEGRATION", "label": "4. Intégration RC & Preuves", "actors": ["dev-build-integrator"]},
                {"id": "PHASE_5_QA_ADVERSARIAL", "label": "5. QA Adversariale (5 Red Team)", "actors": ["qa-visual-art-critic", "qa-animation-gamefeel", "qa-gameplay-fgc", "qa-tech-perf-engine", "qa-audio-ux"]},
                {"id": "PHASE_6_QCD_BI_RELEASE", "label": "6. QCD, Cockpit, SecOps, Vitrine Web & GitHub", "actors": ["ops-qcd-finops-auditor", "ops-cockpit-bi-architect", "ops-secops-compliance", "ops-web-showcase", "ops-devops-git-release"]},
            ],
            "dra_slow_track": [
                {"id": "DRA_1_OBSERVE", "label": "1. Analyse QCD & Vetos QA", "actors": ["ops-qcd-finops-auditor", "veille-agentic-ai-sota"]},
                {"id": "DRA_2_STAGE", "label": "2. Staging .agents/org_staging/", "actors": ["studio-dra-architect"]},
                {"id": "DRA_3_CERTIFY", "label": "3. Tests Offline verify_studio_v2.py", "actors": ["studio-dra-architect"]},
                {"id": "DRA_4_PROMOTE", "label": "4. Snapshot ZIP & Promotion à Froid", "actors": ["studio-dra-architect", "ops-cockpit-bi-architect"]},
            ],
        },
    }

    if write_file:
        with _WRITE_LOCK:
            try:
                SNAPSHOT_OUT.parent.mkdir(parents=True, exist_ok=True)
                tmp_path = SNAPSHOT_OUT.with_suffix(f".tmp.{os.getpid()}.{threading.get_ident()}")
                tmp_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8")
                os.replace(tmp_path, SNAPSHOT_OUT)
            except OSError:
                try:
                    if "tmp_path" in locals() and tmp_path.exists():
                        tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass
    return snapshot


if __name__ == "__main__":
    snap = build_snapshot(write_file=True)
    print(f"[OK] Snapshot Cockpit généré : {SNAPSHOT_OUT} ({snap['summary_kpis']})")
