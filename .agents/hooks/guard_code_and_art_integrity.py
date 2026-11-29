#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hook PreToolUse (write_file | edit_file) — Verrou déterministe fail-closed anti-fraude :
1. Échoue fermé (deny) sur stdin vide ou JSON invalide/non-objet.
2. Bloque toute écriture hors exemptions strictes si studio/data/studio_paused.lock est actif (Invariant 8).
3. Bloque toute fuite de secrets/tokens (GitHub PAT/OAuth/App, Google AIza, OpenAI sk-, HuggingFace hf_, AWS AKIA, URLs user:pass@, clés privées PEM).
4. Bloque les primitives BMesh procédurales dans assets_pipeline/ et game/ (Invariant 4).
5. Bloque la falsification de scores métrologiques (np.clip de complaisance dans studio/qa/ et studio/mcp/).
"""

import json
import os
import posixpath
import re
import sys
from pathlib import Path

ENV_STUDIO_ROOT = os.environ.get("WESNOTH_STUDIO_ROOT", "").strip()
STUDIO_ROOT = Path(ENV_STUDIO_ROOT) if ENV_STUDIO_ROOT else Path(__file__).resolve().parents[2]
PAUSE_LOCK_FILE = STUDIO_ROOT / "studio" / "data" / "studio_paused.lock"

PAUSE_EXEMPT_REL_PATHS = {
    "studio/data/studio_paused.lock",
    "studio/data/quota_sentinel.json",
    "studio/data/quota_daemon.log",
    "cockpit/data/studio_snapshot.json",
    "studio/scripts/quota_sentinel.py",
    "check_quota.bat",
}

SECRET_PATTERNS = [
    (r"ghp_[A-Za-z0-9]{20,}", "Token GitHub Classic (ghp_) détecté en clair"),
    (r"github_pat_[A-Za-z0-9_]{20,}", "Token GitHub Fine-Grained (github_pat_) détecté en clair"),
    (r"gh[ousr]_[A-Za-z0-9]{20,}", "Token GitHub (gh[ousr]_) détecté en clair"),
    (r"AIza[0-9A-Za-z\-_]{30,}", "Clé API Google (AIza) détectée en clair"),
    (r"sk-(?:proj-)?[A-Za-z0-9\-_]{20,}", "Clé API Secrète (sk-) détectée en clair"),
    (r"hf_[A-Za-z0-9]{20,}", "Token Hugging Face (hf_) détecté en clair"),
    (r"AKIA[0-9A-Z]{16}", "Clé AWS Access Key (AKIA) détectée en clair"),
    (r"https?://[^\s/:@]+:[^\s/@]+@", "URL avec identifiants/token intégrés (https://user:pass@) détectée en clair"),
    (r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "Clé privée cryptographique détectée"),
]

PRIMITIVE_PATTERNS = [
    r"\bbmesh\.ops\.create_cube\b",
    r"\bbmesh\.ops\.create_uvsphere\b",
    r"\bbmesh\.ops\.create_icosphere\b",
    r"\bbmesh\.ops\.create_cone\b",
    r"\bbpy\.ops\.mesh\.primitive_cube_add\b",
    r"\bbpy\.ops\.mesh\.primitive_uv_sphere_add\b",
    r"\bbpy\.ops\.mesh\.primitive_ico_sphere_add\b",
    r"\bbpy\.ops\.mesh\.primitive_cylinder_add\b",
    r"\bbpy\.ops\.mesh\.primitive_cone_add\b",
]

FAKE_SCORE_PATTERNS = [
    r"np\.clip\s*\([^)]*,\s*(?:7[0-9]|8[0-9]|9[0-9])\.?\d*\s*,",
]


def allow(reason="OK"):
    payload = json.dumps({"decision": "allow", "reason": reason}, ensure_ascii=True)
    sys.stdout.buffer.write(payload.encode("utf-8"))
    sys.stdout.buffer.flush()
    sys.exit(0)


def deny(reason):
    payload = json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=True)
    sys.stdout.buffer.write(payload.encode("utf-8"))
    sys.stdout.buffer.flush()
    sys.exit(0)


def _is_pause_exempt(target_path: str) -> bool:
    raw = str(target_path or "").strip().replace("\\", "/")
    if not raw:
        return False
    p = Path(raw)
    if p.is_absolute():
        try:
            rel = p.resolve().relative_to(STUDIO_ROOT.resolve()).as_posix().lower()
        except Exception:
            return False
    else:
        stripped = raw
        while stripped.startswith("./"):
            stripped = stripped[2:]
        rel = posixpath.normpath(stripped).lower()
        if rel.startswith("../") or rel == ".." or rel.startswith("/"):
            return False
    return rel in PAUSE_EXEMPT_REL_PATHS


def _read_pause_lock_meta() -> dict:
    try:
        data = json.loads(PAUSE_LOCK_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        deny("[HOOK PRETOOLUSE FAIL-CLOSED] Payload stdin vide — écriture bloquée par sécurité.")
    try:
        payload = json.loads(raw)
    except Exception as exc:
        deny(f"[HOOK PRETOOLUSE FAIL-CLOSED] Payload JSON invalide ({exc}) — écriture bloquée par sécurité.")
    if not isinstance(payload, dict):
        deny("[HOOK PRETOOLUSE FAIL-CLOSED] Payload JSON non-objet — écriture bloquée par sécurité.")

    tc = payload.get("toolCall", {}) or {}
    args = tc.get("args", {}) or {}
    target_path = str(args.get("Path", args.get("path", ""))).replace("\\", "/")
    text = str(args.get("Content", "")) + "\n" + str(args.get("Replacement", ""))

    # 0. Verrou déterministe Pause Quota Gemini (Invariant 8)
    if PAUSE_LOCK_FILE.exists() and not _is_pause_exempt(target_path):
        meta = _read_pause_lock_meta()
        lock_reason = meta.get("reason") or "Verrou studio_paused.lock actif (PAUSED_QUOTA_GEMINI)."
        lock_resets = meta.get("gemini_resets_utc") or "Inconnu"
        deny(
            f"[HOOK PAUSE QUOTA — INVARIANT 8] Studio en pause déterministe (studio_paused.lock actif). "
            f"Écriture bloquée sur '{target_path}'. Raison : {lock_reason}. "
            f"Reset Gemini prévu (UTC) : {lock_resets}. "
            "Exécutez `check_quota.bat --once` (ou `--resume`) après retour du quota pour lever le verrou."
        )

    # Exemption strictement ciblée sur les hooks de sécurité eux-mêmes (jamais sur /studio/tests/)
    norm_lower = target_path.lower()
    norm_slash = "/" + norm_lower.lstrip("/")
    is_security_self = (
        "/.agents/hooks/" in norm_slash
        or "/.agents/org_staging/hooks/" in norm_slash
        or norm_lower.endswith("/guard_code_and_art_integrity.py")
        or norm_lower == "guard_code_and_art_integrity.py"
        or norm_lower.endswith("/guard_command_safety.py")
        or norm_lower == "guard_command_safety.py"
    )

    # 1. Anti-Secret Leak Gate (universel, même dans les docs et tests)
    if not is_security_self:
        for pat, label in SECRET_PATTERNS:
            if re.search(pat, text):
                deny(
                    f"[HOOK SECOPS — INVARIANT 7] Écriture bloquée sur '{target_path}' : {label}. "
                    "Utiliser exclusivement des variables d'environnement ou le credential store Git local."
                )

    # 2. Anti-Primitives BMesh Gate sur assets_pipeline/ et game/ (Invariant 4)
    if ("/assets_pipeline/" in norm_slash or "/game/" in norm_slash) and norm_lower.endswith(".py"):
        for pat in PRIMITIVE_PATTERNS:
            if re.search(pat, text):
                deny(
                    f"[HOOK ART INTEGRITY — INVARIANT 4] Primitives géométriques BMesh interdites détectées ({pat}) "
                    f"dans '{target_path}'. Utilisez obligatoirement le Pipeline Pro : Concept 2D -> Mixamo/CC0 ou "
                    "Hunyuan3D/TRELLIS -> Retopologie/UV/Bake Blender."
                )

    # 3. Anti-Fake-Score Gate dans les scripts QA/métrologie (Invariant 6)
    if ("/studio/qa/" in norm_slash or "/studio/mcp/" in norm_slash) and norm_lower.endswith(".py"):
        for pat in FAKE_SCORE_PATTERNS:
            if re.search(pat, text):
                deny(
                    f"[HOOK QA ANTI-FRAUDE — INVARIANT 6] Falsification de score métrologique détectée ({pat}) "
                    f"dans '{target_path}'. Les scores doivent refléter la mesure brute réelle."
                )

    allow("Contrôles d'intégrité code/art/secrets validés.")


if __name__ == "__main__":
    main()
