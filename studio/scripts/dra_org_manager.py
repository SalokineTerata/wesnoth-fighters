#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestionnaire DRA (Amélioration Continue de l'Organisation Agentique) :
- Versioning Org-v[Majeur].[Mineur].[Patch]
- Sauvegardes ZIP automatiques dans studio/data/org_snapshots/
- Promotion à froid depuis .agents/org_staging/ (agents, skills, hooks, plugins, AGENTS.md)
- Synchronisation atomique org_version.json + studio_v2.db (studio_state.org_version)
- Rollback instantané
"""

import argparse
import json
import shutil
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[2]
AGENTS_DIR = STUDIO_ROOT / ".agents"
STAGING_DIR = AGENTS_DIR / "org_staging"
SNAPSHOTS_DIR = STUDIO_ROOT / "studio" / "data" / "org_snapshots"
ORG_JSON = STUDIO_ROOT / "studio" / "data" / "org_version.json"
DB_PATH = STUDIO_ROOT / "studio" / "data" / "studio_v2.db"


def load_meta():
    if ORG_JSON.exists():
        return json.loads(ORG_JSON.read_text(encoding="utf-8"))
    return {"org_version": "Org-v2.0.0", "history": []}


def save_meta(meta):
    ORG_JSON.parent.mkdir(parents=True, exist_ok=True)
    ORG_JSON.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sync_db_org_version(new_ver: str, now_iso: str):
    if not DB_PATH.exists():
        return
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    try:
        conn.execute(
            "INSERT INTO studio_state (key, value, updated_at) VALUES ('org_version', ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (new_ver, now_iso),
        )
        conn.commit()
    finally:
        conn.close()


def bump_version(ver: str, part: str) -> str:
    clean = ver.replace("Org-v", "")
    nums = [int(x) for x in clean.split(".")]
    while len(nums) < 3:
        nums.append(0)
    if part == "major":
        nums = [nums[0] + 1, 0, 0]
    elif part == "minor":
        nums = [nums[0], nums[1] + 1, 0]
    else:
        nums = [nums[0], nums[1], nums[2] + 1]
    return f"Org-v{nums[0]}.{nums[1]}.{nums[2]}"


def create_snapshot(label=None) -> Path:
    meta = load_meta()
    ver = label or meta["org_version"]
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    zpath = SNAPSHOTS_DIR / f"{ver}_{ts}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        root_agents_md = STUDIO_ROOT / "AGENTS.md"
        if root_agents_md.exists():
            zf.write(root_agents_md, "AGENTS.md")
        for p in AGENTS_DIR.rglob("*"):
            if p.is_file() and "org_staging" not in p.parts:
                zf.write(p, p.relative_to(STUDIO_ROOT).as_posix())
    print(f"[DRA] Snapshot ZIP créé : {zpath}")
    return zpath


def promote(bump: str, reason: str):
    meta = load_meta()
    snap_path = create_snapshot(meta["org_version"])
    applied = 0
    for sub in ("agents", "skills", "hooks", "plugins"):
        src = STAGING_DIR / sub
        dst = AGENTS_DIR / sub
        if src.exists():
            for f in src.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(src)
                    target = dst / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, target)
                    applied += 1

    staged_hooks_json = STAGING_DIR / "hooks.json"
    if staged_hooks_json.exists():
        shutil.copy2(staged_hooks_json, AGENTS_DIR / "hooks.json")
        applied += 1

    staged_agents_md = STAGING_DIR / "AGENTS.md"
    if staged_agents_md.exists():
        shutil.copy2(staged_agents_md, STUDIO_ROOT / "AGENTS.md")
        applied += 1

    # Nettoyer le contenu de org_staging après application à froid réussie (en conservant README.md)
    if STAGING_DIR.exists():
        for child in list(STAGING_DIR.iterdir()):
            if child.name == "README.md":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

    agents_count = len(list((AGENTS_DIR / "agents").glob("*/agent.md"))) if (AGENTS_DIR / "agents").exists() else 0
    skills_count = len(list((AGENTS_DIR / "skills").glob("*/SKILL.md"))) if (AGENTS_DIR / "skills").exists() else 0

    new_ver = bump_version(meta["org_version"], bump)
    now = datetime.now(timezone.utc).isoformat()
    meta["org_version"] = new_ver
    meta["updated_at"] = now
    meta["poles_count"] = 6
    meta["agents_count"] = agents_count
    meta["skills_count"] = skills_count
    meta.setdefault("hooks_count", 4)
    meta.setdefault("mcp_tools_count", 16)
    meta.setdefault("history", []).append({
        "version": new_ver,
        "timestamp": now,
        "reason": reason,
        "files_applied": applied,
        "rollback_snapshot": snap_path.name,
    })
    save_meta(meta)
    sync_db_org_version(new_ver, now)
    print(f"[DRA] Promotion à froid réussie -> {new_ver} ({applied} fichier(s) appliqué(s), {agents_count} agents, {skills_count} skills)")


def rollback(zip_name: str):
    zpath = Path(zip_name)
    if not zpath.is_absolute():
        zpath = SNAPSHOTS_DIR / zip_name
    if not zpath.exists():
        raise FileNotFoundError(f"Snapshot introuvable : {zpath}")
    with zipfile.ZipFile(zpath, "r") as zf:
        zf.extractall(STUDIO_ROOT)
    m = re_ver = zip_name.split("_")[0] if zip_name.startswith("Org-v") else None
    if re_ver:
        now = datetime.now(timezone.utc).isoformat()
        meta = load_meta()
        meta["org_version"] = re_ver
        meta["updated_at"] = now
        save_meta(meta)
        sync_db_org_version(re_ver, now)
    print(f"[DRA] Rollback restauré depuis {zpath}")


def main():
    parser = argparse.ArgumentParser(description="DRA Organization Version Manager")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("snapshot")
    p_prom = sub.add_parser("promote")
    p_prom.add_argument("--bump", choices=["major", "minor", "patch"], default="minor")
    p_prom.add_argument("--reason", required=True)
    p_rb = sub.add_parser("rollback")
    p_rb.add_argument("zip_file")

    args = parser.parse_args()
    if args.cmd == "status":
        print(json.dumps(load_meta(), indent=2, ensure_ascii=False))
    elif args.cmd == "snapshot":
        create_snapshot()
    elif args.cmd == "promote":
        promote(args.bump, args.reason)
    elif args.cmd == "rollback":
        rollback(args.zip_file)


if __name__ == "__main__":
    main()
