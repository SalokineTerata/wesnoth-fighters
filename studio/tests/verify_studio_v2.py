#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Suite de Certification Automatisée — Wesnoth Fighters Studio v2.0 (Org-v2.1.1).
Vérifie 100 % des contrats Antigravity 2.0 :
1. 28 agents valides (hiérarchie 3 paliers Gemini 4 : 1 Carbon + 7 Neon + 20 Hydrogen, 0 view_file déprécié, read_file présent sur QA multimodale, moindre privilège vérifié), harmonisation chemin CyberSec et garde PAG dans AGENTS.md.
2. 15 skills valides avec frontmatter name + description (dont ops-cybersec-github-hardening harmonisé).
3. 4 Rules AGENTS.md toutes strictement < 24 000 octets.
4. Plugin MCP + mcp_config.json + hooks.json valides.
5. Tests unitaires LIVE des 4 Hooks (fail-closed stdin vide/JSON invalide, anti-secrets multi-fournisseurs sans exemption /studio/tests/, blocage BMesh primitives, blocage Blender GUI, contournements +main/-uf/rm -fr, télémétrie SQLite).
6. Tests JSON-RPC LIVE du serveur MCP (16 outils + Org-v2.1.1 + verrou anti-complaisance QA sans image + Loi du Facteur Limitant + auto-ticket Veille).
7. Contrôles Cockpit JS (gestion PHASE_ et DRA_ dans renderFlows, 3 paliers Gemini 4, boutons /qa-report) + Test HTTP réel du serveur Cockpit (/api/snapshot, /, et /qa-report?id=...).
8. Test DRA Org Manager (statut Org-v2.1.1 + snapshot ZIP de rollback).
"""

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDIO_ROOT / "studio" / "scripts"))
sys.path.insert(0, str(STUDIO_ROOT / "studio" / "mcp"))

import org_introspector
import wesnoth_v2_mcp_server as mcp_srv

ERRORS = []


def check(cond, msg):
    if cond:
        print(f"  [PASS] {msg}")
    else:
        print(f"  [FAIL] {msg}")
        ERRORS.append(msg)


def run_hook_raw(script_name, raw_input):
    p = STUDIO_ROOT / ".agents" / "hooks" / script_name
    res = subprocess.run(
        [sys.executable, str(p)],
        input=raw_input,
        capture_output=True,
        text=True,
        cwd=str(STUDIO_ROOT / ".agents"),
        timeout=10,
    )
    assert res.returncode == 0, f"Hook {script_name} exit {res.returncode}: {res.stderr}"
    return json.loads(res.stdout)


def run_hook(script_name, payload):
    return run_hook_raw(script_name, json.dumps(payload))


def test_agents_skills_rules():
    print("\n=== 1. VÉRIFICATION AGENTS (28), SKILLS (15) & RULES (<24 KB) ===")
    agents = org_introspector.introspect_agents()
    check(len(agents) == 28, f"Nombre exact d'agents spécialisés : {len(agents)} == 28")

    by_name = {a["name"]: a for a in agents}
    check(
        by_name.get("studio-dra-architect", {}).get("recommended_model") == "carbon",
        "studio-dra-architect configuré sur recommended_model: carbon (Gemini 4 Carbon High)",
    )
    check(
        "ops-cybersec-auditor" in by_name and by_name["ops-cybersec-auditor"]["recommended_model"] == "pro",
        "Nouvel agent ops-cybersec-auditor présent en Pôle 4 (recommended_model: pro / Neon)",
    )
    check(
        "ops-web-showcase" in by_name and by_name["ops-web-showcase"]["recommended_model"] == "flash",
        "Nouvel agent ops-web-showcase présent en Pôle 4 (recommended_model: flash / Hydrogen)",
    )

    carbon_cnt = sum(1 for a in agents if a["recommended_model"] == "carbon")
    pro_cnt = sum(1 for a in agents if a["recommended_model"] == "pro")
    flash_cnt = sum(1 for a in agents if a["recommended_model"] == "flash")
    check(
        (carbon_cnt, pro_cnt, flash_cnt) == (1, 7, 20),
        f"Hiérarchie Gemini 4 à 3 paliers respectée : {carbon_cnt} Carbon • {pro_cnt} Neon (Pro) • {flash_cnt} Hydrogen == (1, 7, 20)",
    )

    bad_tools = [f"{a['name']}:view_file" for a in agents if "view_file" in a["tools"]]
    check(len(bad_tools) == 0, f"Zéro outil déprécié view_file dans tools: ({bad_tools})")

    qa_vis = by_name.get("qa-visual-art-critic", {})
    qa_anim = by_name.get("qa-animation-gamefeel", {})
    check(
        "read_file" in qa_vis.get("tools", []) and "read_file" in qa_anim.get("tools", []),
        "Correctif Red Team v1.1 : read_file déclaré dans tools: de qa-visual-art-critic et qa-animation-gamefeel",
    )

    coord = by_name.get("studio-ops-coordinator")
    check(
        coord is not None and "write_file" not in coord["tools"] and "edit_file" not in coord["tools"],
        "Séparation pouvoirs : studio-ops-coordinator sans write_file/edit_file",
    )

    skills = org_introspector.introspect_skills()
    check(len(skills) == 15, f"Nombre exact de skills métier SOTA : {len(skills)} == 15")
    skill_names = {s["name"] for s in skills}
    check("ops-cybersec-github-hardening" in skill_names, "Skill dédiée ops-cybersec-github-hardening présente")
    missing_refs = [f"{a['name']}->{sk}" for a in agents for sk in a["skills"] if sk not in skill_names]
    check(len(missing_refs) == 0, f"Tous les skills référencés par les agents existent ({missing_refs})")

    rules = org_introspector.introspect_rules()
    check(len(rules) >= 4, f"Rules hiérarchiques présentes : {len(rules)}")
    check(all(r["compliant"] for r in rules), "Toutes les Rules respectent strictement la limite Antigravity < 24 KB")

    root_agents_md = (STUDIO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    check(
        "Org-v2.1.1" in root_agents_md
        and "pag_add_task" in root_agents_md
        and "pag_update_task" in root_agents_md
        and "studio-ops-coordinator" in root_agents_md
        and "studio-dra-architect" in root_agents_md
        and "PAG-VETO" in root_agents_md
        and "PDG" in root_agents_md,
        "AGENTS.md : en-tête Org-v2.1.1 et règle de garde écriture PAG inscrite dans l'Invariant 2",
    )

    cyber_paths = [
        STUDIO_ROOT / ".agents" / "agents" / "ops-cybersec-auditor" / "agent.md",
        STUDIO_ROOT / ".agents" / "agents" / "ops-web-showcase" / "agent.md",
        STUDIO_ROOT / ".agents" / "skills" / "ops-cybersec-github-hardening" / "SKILL.md",
    ]
    for cp in cyber_paths:
        txt = cp.read_text(encoding="utf-8")
        rel_cp = cp.relative_to(STUDIO_ROOT).as_posix()
        check(
            "docs/security/AUDIT_CYBERSEC_PRE_PUBLIC_" in txt
            and "studio/security/CYBERSEC_PRE_PUBLIC_AUDIT_" not in txt,
            f"Chemin rapport CyberSec harmonisé vers docs/security/AUDIT_CYBERSEC_PRE_PUBLIC_* dans {rel_cp}",
        )


def test_hooks_live():
    print("\n=== 2. CERTIFICATION LIVE DES 4 HOOKS DÉTERMINISTES ===")
    ss = run_hook("session_start_context.py", {"conversationId": "test-conv", "modelName": "gemini-4-carbon-high"})
    check("injectSteps" in ss and len(ss["injectSteps"]) == 1, "Hook SessionStart injecte le contexte live SQLite")

    # Tests fail-closed PreToolUse (stdin vide et JSON invalide)
    for hk in ("guard_code_and_art_integrity.py", "guard_command_safety.py"):
        r_empty = run_hook_raw(hk, "")
        check(r_empty.get("decision") == "deny", f"Hook {hk} fail-closed (deny) sur stdin vide")
        r_bad = run_hook_raw(hk, "{invalid-json")
        check(r_bad.get("decision") == "deny", f"Hook {hk} fail-closed (deny) sur JSON invalide")

    r_prim = run_hook("guard_code_and_art_integrity.py", {
        "toolCall": {
            "name": "write_file",
            "args": {"Path": "D:/dev/wesnoth-fighters/assets_pipeline/bad_hero.py", "Content": "bmesh.ops.create_cube(bm, size=1.0)"}
        }
    })
    check(r_prim.get("decision") == "deny", "Hook PreToolUse BLOQUE bmesh.ops.create_cube dans assets_pipeline/")

    fake_tok = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
    r_sec = run_hook("guard_code_and_art_integrity.py", {
        "toolCall": {
            "name": "write_file",
            "args": {"Path": "D:/dev/wesnoth-fighters/README_test.md", "Content": f"token={fake_tok}"}
        }
    })
    check(r_sec.get("decision") == "deny", "Hook PreToolUse BLOQUE les fuites de token GitHub PAT")

    # Vérification suppression exemption globale /studio/tests/ + couverture multi-secrets (concaténations sûres)
    test_secrets = [
        ("sk-", "sk-" + "proj-" + "AbCdEf1234567890GhIjKlMnOp"),
        ("gho_", "gho_" + "A1b2C3d4E5f6G7h8I9j0K1l2"),
        ("hf_", "hf_" + "A1b2C3d4E5f6G7h8I9j0K1l2"),
        ("AKIA", "AKIA" + "IOSFODNN7EXAMPLE"),
        ("url-creds", "https://" + "demo_user:" + "tok_secret@" + "example.com/repo.git"),
    ]
    for s_label, s_val in test_secrets:
        r_code_sec = run_hook("guard_code_and_art_integrity.py", {
            "toolCall": {
                "name": "write_file",
                "args": {"Path": "D:/dev/wesnoth-fighters/studio/tests/leak_probe.py", "Content": f"SECRET={s_val}"}
            }
        })
        check(
            r_code_sec.get("decision") == "deny",
            f"Hook guard_code_and_art_integrity BLOQUE secret ({s_label}) même dans /studio/tests/",
        )
        r_cmd_sec = run_hook("guard_command_safety.py", {
            "toolCall": {
                "name": "run_command",
                "args": {"CommandLine": f"git ls-remote {s_val}"}
            }
        })
        check(
            r_cmd_sec.get("decision") == "deny",
            f"Hook guard_command_safety BLOQUE secret ({s_label}) en ligne de commande",
        )

    r_ok = run_hook("guard_code_and_art_integrity.py", {
        "toolCall": {
            "name": "write_file",
            "args": {"Path": "D:/dev/wesnoth-fighters/assets_pipeline/clean_bake.py", "Content": "import bpy\nprint('bake')"}
        }
    })
    check(r_ok.get("decision") == "allow", "Hook PreToolUse AUTORISE les scripts propres de baking")

    # Contournements git push force et rm -fr -> force_ask
    for risky_cmd in ("git push origin +main", "git push -uf origin main", "rm -fr tmp_dir"):
        r_risk = run_hook("guard_command_safety.py", {
            "toolCall": {"name": "run_command", "args": {"CommandLine": risky_cmd}}
        })
        check(
            r_risk.get("decision") == "force_ask",
            f"Hook guard_command_safety exige validation PDG (force_ask) sur '{risky_cmd}'",
        )

    r_push_ok = run_hook("guard_command_safety.py", {
        "toolCall": {"name": "run_command", "args": {"CommandLine": "git push -u origin main"}}
    })
    check(r_push_ok.get("decision") == "allow", "Hook guard_command_safety AUTORISE git push -u origin main (sans force)")

    r_bl_bad = run_hook("guard_command_safety.py", {
        "toolCall": {"name": "run_command", "args": {"CommandLine": '"C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -P script.py'}}
    })
    check(r_bl_bad.get("decision") == "deny", "Hook run_command BLOQUE Blender sans -b/--background")

    r_bl_ok = run_hook("guard_command_safety.py", {
        "toolCall": {"name": "run_command", "args": {"CommandLine": '"C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b -P script.py'}}
    })
    check(r_bl_ok.get("decision") == "allow", "Hook run_command AUTORISE Blender en mode headless (-b)")

    r_py_nfp = run_hook("guard_command_safety.py", {
        "toolCall": {"name": "run_command", "args": {"CommandLine": 'python -c "import os; print(os.path.exists(r\'C:\\Program Files\\Blender Foundation\'))"'}}
    })
    check(r_py_nfp.get("decision") == "allow", "Hook run_command ZERO faux positif sur chemins Python mentionnant Blender")

    r_winget = run_hook("guard_command_safety.py", {
        "toolCall": {"name": "run_command", "args": {"CommandLine": "winget install SomeTool"}}
    })
    check(r_winget.get("decision") == "force_ask", "Hook run_command exige validation PDG (force_ask) sur winget install")

    r_tel = run_hook("telemetry_post_tool.py", {
        "conversationId": "verify-suite",
        "modelName": "gemini-4-carbon-high",
        "stepIdx": 1,
        "toolCall": {"name": "verify_probe", "args": {"k": "v"}},
    })
    check(r_tel == {}, "Hook PostToolUse retourne {} et enregistre en SQLite")
    conn = sqlite3.connect(str(STUDIO_ROOT / "studio" / "data" / "studio_v2.db"))
    cnt = conn.execute("SELECT COUNT(*) FROM telemetry_events WHERE conversation_id='verify-suite'").fetchone()[0]
    conn.execute("DELETE FROM telemetry_events WHERE conversation_id='verify-suite'")
    conn.commit()
    conn.close()
    check(cnt >= 1, "Hook PostToolUse persiste réellement dans telemetry_events")


def test_mcp_server_live():
    print("\n=== 3. CERTIFICATION JSON-RPC DU SERVEUR MCP (16 OUTILS & VERROUS QA) ===")
    proc = subprocess.Popen(
        [sys.executable, str(STUDIO_ROOT / "studio" / "mcp" / "wesnoth_v2_mcp_server.py")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    def rpc(obj):
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())

    r_init = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    check(r_init["result"]["serverInfo"]["name"] == "wesnoth-studio-v2-mcp", "MCP initialize OK")

    r_list = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tools = r_list["result"]["tools"]
    check(len(tools) == 16, f"Serveur MCP expose exactement 16 outils ({len(tools)})")

    r_state = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "studio_get_state", "arguments": {}}})
    st_data = json.loads(r_state["result"]["content"][0]["text"])
    check(st_data["state"].get("org_version") == "Org-v2.1.1", f"MCP studio_get_state lit Org-v2.1.1 (actuel: {st_data['state'].get('org_version')})")

    r_noimg = rpc({
        "jsonrpc": "2.0", "id": 4, "method": "tools/call",
        "params": {
            "name": "qa_submit_review",
            "arguments": {
                "version": "v0.0-test",
                "domain": "visual",
                "reviewer_agent": "qa-visual-art-critic",
                "criteria": {"silhouette": 18.0, "textures": 4.5},
                "evidence_paths": ["studio/qa/evidence/inexistant.png"],
                "summary": "Test sans image",
            },
        },
    })
    noimg_res = json.loads(r_noimg["result"]["content"][0]["text"])
    check(noimg_res.get("ok") is False, "Verrou MCP Anti-Complaisance BLOQUE qa_submit_review visuel sans preuve PNG réelle")

    tmp_img = STUDIO_ROOT / "studio" / "qa" / "evidence" / "_verify_probe.png"
    tmp_img.parent.mkdir(parents=True, exist_ok=True)
    tmp_img.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 2048)
    try:
        r_veto = rpc({
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {
                "name": "qa_submit_review",
                "arguments": {
                    "version": "v0.0-test",
                    "build_stage": 1,
                    "domain": "visual",
                    "reviewer_agent": "qa-visual-art-critic",
                    "criteria": {"silhouette": 18.0, "lighting": 17.5, "textures": 4.5},
                    "threshold_required": 12.0,
                    "evidence_paths": ["studio/qa/evidence/_verify_probe.png"],
                    "summary": "Textures plastiques inacceptables",
                },
            },
        })
        v_res = json.loads(r_veto["result"]["content"][0]["text"])
        check(
            v_res.get("ok") is True and v_res["limiting_score"] == 4.5 and v_res["verdict"] == "VETO" and bool(v_res["veille_ticket_ref"]),
            f"Verrou MCP Facteur Limitant strict = 4.5/20 -> VETO + Auto-ticket Veille ({v_res.get('veille_ticket_ref')})"
        )
    finally:
        if tmp_img.exists():
            tmp_img.unlink()
        conn = sqlite3.connect(str(STUDIO_ROOT / "studio" / "data" / "studio_v2.db"))
        conn.execute("DELETE FROM qa_reviews WHERE version='v0.0-test'")
        conn.execute("DELETE FROM pag_tasks WHERE target_version='v0.0-test'")
        conn.commit()
        conn.close()

    proc.terminate()
    proc.wait(timeout=5)


def test_cockpit_and_dra():
    print("\n=== 4. CERTIFICATION COCKPIT VISUEL LIVE (/qa-report, PHASE_/DRA_, 3 PALIERS) & DRA MANAGER ===")
    snap = org_introspector.build_snapshot(write_file=True)
    kpis = snap["summary_kpis"]
    check(
        kpis["agents"] == 28 and kpis["skills"] == 15 and kpis["mcp_tools"] == 16
        and kpis.get("carbon_agents") == 1 and kpis.get("pro_agents") == 7 and kpis.get("flash_agents") == 20,
        f"Introspection Live Cockpit cohérente (28 agents [1C/7N/20H], 15 skills, 16 MCP)",
    )

    # Contrôle statique de cockpit/app.js : gestion explicite de PHASE_ et DRA_ dans renderFlows + boutons /qa-report + 3 paliers
    app_js = (STUDIO_ROOT / "cockpit" / "app.js").read_text(encoding="utf-8")
    m_rf = re.search(r"function\s+renderFlows\s*\([^)]*\)\s*\{(.*?)\nfunction\s+renderQa\b", app_js, flags=re.DOTALL)
    rf_body = m_rf.group(1) if m_rf else ""
    check(
        bool(rf_body) and ("PHASE_" in rf_body) and ("DRA_" in rf_body) and ("extractDraIndex" in rf_body),
        "Cockpit app.js : renderFlows gère explicitement les préfixes PHASE_ et DRA_",
    )
    check(
        "★ CARBON (DRA)" in app_js and "★ NEON (Pro)" in app_js and "⚡ HYDROGEN (Exécution)" in app_js,
        "Cockpit app.js : affiche les 3 paliers Gemini 4 (CARBON, NEON, HYDROGEN)",
    )
    check(
        "/qa-report?id=" in app_js,
        "Cockpit app.js : intègre le bouton-icône cliquable vers /qa-report?id=<review_id>",
    )

    # Préparer un review_id de test (existant ou sonde éphémère) pour certifier GET /qa-report?id=...
    conn = sqlite3.connect(str(STUDIO_ROOT / "studio" / "data" / "studio_v2.db"))
    row = conn.execute("SELECT id FROM qa_reviews ORDER BY id DESC LIMIT 1").fetchone()
    probe_created = False
    if row:
        probe_id = int(row[0])
    else:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO qa_reviews (
                version, build_stage, domain, reviewer_agent, criteria_json,
                limiting_criterion, limiting_score, threshold_required, verdict,
                evidence_paths_json, summary, veille_ticket_ref, created_at
            ) VALUES ('v0.0-probe', 1, 'technical', 'qa-tech-perf-engine', '{"fps_60hz": 20.0}',
                      'fps_60hz', 20.0, 20.0, 'PASS', '[]', 'Probe QA report endpoint', '', '2026-11-28T00:00:00Z')
            """
        )
        probe_id = int(cur.lastrowid)
        probe_created = True
        conn.commit()
    conn.close()

    env = os.environ.copy()
    env["WESNOTH_COCKPIT_PORT"] = "8099"
    srv = subprocess.Popen([sys.executable, str(STUDIO_ROOT / "studio" / "scripts" / "cockpit_server.py")], env=env)
    try:
        time.sleep(1.0)
        with urllib.request.urlopen("http://127.0.0.1:8099/api/snapshot", timeout=5) as resp:
            check(resp.status == 200, "Cockpit HTTP API /api/snapshot retourne 200 OK")
            body = json.loads(resp.read().decode("utf-8"))
            check(len(body["poles"]) == 6, "Cockpit API expose les 6 Pôles organisationnels")
        with urllib.request.urlopen("http://127.0.0.1:8099/", timeout=5) as resp:
            html_idx = resp.read().decode("utf-8")
            check(resp.status == 200 and "Wesnoth Fighters" in html_idx, "Cockpit SPA index.html servi en 200 OK")
        with urllib.request.urlopen(f"http://127.0.0.1:8099/qa-report?id={probe_id}", timeout=5) as resp:
            html_rep = resp.read().decode("utf-8")
            check(
                resp.status == 200 and f"#{probe_id}" in html_rep and "criteria_json" in html_rep,
                f"Cockpit HTTP GET /qa-report?id={probe_id} retourne 200 OK avec grille complète des critères",
            )
    finally:
        srv.terminate()
        srv.wait(timeout=5)
        if probe_created:
            conn = sqlite3.connect(str(STUDIO_ROOT / "studio" / "data" / "studio_v2.db"))
            conn.execute("DELETE FROM qa_reviews WHERE id = ?", (probe_id,))
            conn.commit()
            conn.close()

    dra = subprocess.run(
        [sys.executable, str(STUDIO_ROOT / "studio" / "scripts" / "dra_org_manager.py"), "status"],
        capture_output=True, text=True
    )
    check(dra.returncode == 0 and "Org-v2.1.1" in dra.stdout, "DRA Org Manager opérationnel (Org-v2.1.1)")
    snaps = list((STUDIO_ROOT / "studio" / "data" / "org_snapshots").glob("Org-v2.1.0_*.zip"))
    check(len(snaps) >= 1, f"Snapshot ZIP de rollback Org-v2.1.0 scellé sur disque ({len(snaps)} archive(s))")


def main():
    print("====================================================================")
    print("  CERTIFICATION AUTOMATISÉE — WESNOTH FIGHTERS STUDIO v2.0 (Org-v2.1.1)")
    print("====================================================================")
    test_agents_skills_rules()
    test_hooks_live()
    test_mcp_server_live()
    test_cockpit_and_dra()
    print("\n====================================================================")
    if ERRORS:
        print(f"🔴 ÉCHEC CERTIFICATION : {len(ERRORS)} erreur(s) détectée(s)")
        for e in ERRORS:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print("🟢 100 % CERTIFIÉ — STUDIO v2.0 (Org-v2.1.1) PRÊT POUR PRODUCTION ANTIGRAVITY")
        sys.exit(0)


if __name__ == "__main__":
    main()
