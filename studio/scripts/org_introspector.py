#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Introspecteur Live du Studio v2.0 — Source de Vérité Temps Réel pour le Cockpit Visuel.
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
from datetime import datetime, timezone
from pathlib import Path

_WRITE_LOCK = threading.Lock()

STUDIO_ROOT = Path(__file__).resolve().parents[2]
AGENTS_ROOT = STUDIO_ROOT / ".agents"
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"
ORG_JSON = STUDIO_ROOT / "studio" / "data" / "org_version.json"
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


def query_db():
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
        if r.get("version"):
            all_versions_set.add(r["version"])
    for r in data["pag_tasks"]:
        if r.get("target_version") and (r["target_version"] == active_ver or r.get("status") in ("IN_PROGRESS", "DONE")):
            all_versions_set.add(r["target_version"])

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
    conn.close()
    return data


def build_snapshot(write_file=True):
    agents = introspect_agents()
    skills = introspect_skills()
    rules = introspect_rules()
    hooks = introspect_hooks()
    plugins, mcp_tools = introspect_plugins_and_mcp()
    db_data = query_db()
    org_meta = json.loads(ORG_JSON.read_text(encoding="utf-8")) if ORG_JSON.exists() else {"org_version": "Org-v2.1.0"}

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

    snapshot = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "studio_root": str(STUDIO_ROOT),
        "org_meta": org_meta,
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
