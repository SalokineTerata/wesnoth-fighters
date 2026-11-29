#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hook PreToolUse (run_command) — Sécurité système fail-closed (0 faux positif) :
1. Échoue fermé (deny) sur stdin vide ou JSON invalide/non-objet.
2. Bloque tout secret/token exposé en ligne de commande (ghp_, github_pat_, gh[ousr]_, AIza, sk-, hf_, AKIA, user:pass@, PEM).
3. Bloque toute commande hors exemptions strictes (quota_sentinel.py check/status/resume, check_quota.bat --once/--status/--resume) si studio/data/studio_paused.lock est actif (Invariant 8).
4. Exige -b / --background uniquement si l'exécutable blender est réellement invoqué.
5. Protège contre tout git push forcé vers main (--force, -f, -uf, +main, +refs/heads/main) -> force_ask.
6. Protège contre les suppressions récursives destructrices sans accord PDG (rm -rf / rm -fr / Remove-Item -Recurse / rd /s) -> force_ask.
7. Exige validation PDG (force_ask) pour les installations de nouveaux logiciels (winget/choco/scoop/msiexec).
"""

import json
import os
import re
import sys
from pathlib import Path

ENV_STUDIO_ROOT = os.environ.get("WESNOTH_STUDIO_ROOT", "").strip()
STUDIO_ROOT = Path(ENV_STUDIO_ROOT) if ENV_STUDIO_ROOT else Path(__file__).resolve().parents[2]
PAUSE_LOCK_FILE = STUDIO_ROOT / "studio" / "data" / "studio_paused.lock"

SHELL_CHAIN_RE = re.compile(r"(?:&&|\|\||[;|&`<>]|\$\(|\r|\n)")
EXEMPT_SENTINEL_RE = re.compile(
    r'^(?:(?:"[^"]*[\\/]python(?:3|\d+(?:\.\d+)?)?(?:\.exe)?"|\'[^\']*[\\/]python(?:3|\d+(?:\.\d+)?)?(?:\.exe)?\'|(?:[A-Za-z]:[\\/][^\s"\']*[\\/]|[./\\]*)?python(?:3|\d+(?:\.\d+)?)?(?:\.exe)?)\s+(?:-[Xu](?:\s+utf8)?\s+)*)?'
    r'(?:"(?:[^"]*[\\/])?studio[\\/]scripts[\\/]quota_sentinel\.py"|\'(?:[^\']*[\\/])?studio[\\/]scripts[\\/]quota_sentinel\.py\'|"quota_sentinel\.py"|\'quota_sentinel\.py\'|(?:[A-Za-z]:[\\/][^\s"\']*[\\/]|[./\\]*)?studio[\\/]scripts[\\/]quota_sentinel\.py|quota_sentinel\.py)'
    r'\s+(?:check(?:\s+--json)?|status|resume)$',
    re.IGNORECASE,
)
EXEMPT_BAT_RE = re.compile(
    r'^(?:"(?:[^"]*[\\/])?check_quota\.bat"|\'(?:[^\']*[\\/])?check_quota\.bat\'|(?:[A-Za-z]:[\\/][^\s"\']*[\\/]|[./\\]*)?check_quota\.bat)'
    r'\s+(?:--once|--status|--resume)$',
    re.IGNORECASE,
)

SECRET_PATTERNS = [
    (r"ghp_[A-Za-z0-9]{20,}", "Token GitHub Classic (ghp_) détecté dans la commande"),
    (r"github_pat_[A-Za-z0-9_]{20,}", "Token GitHub Fine-Grained (github_pat_) détecté dans la commande"),
    (r"gh[ousr]_[A-Za-z0-9]{20,}", "Token GitHub (gh[ousr]_) détecté dans la commande"),
    (r"AIza[0-9A-Za-z\-_]{30,}", "Clé API Google (AIza) détectée dans la commande"),
    (r"sk-(?:proj-)?[A-Za-z0-9\-_]{20,}", "Clé API Secrète (sk-) détectée dans la commande"),
    (r"hf_[A-Za-z0-9]{20,}", "Token Hugging Face (hf_) détecté dans la commande"),
    (r"AKIA[0-9A-Z]{16}", "Clé AWS Access Key (AKIA) détectée dans la commande"),
    (r"https?://[^\s/:@]+:[^\s/@]+@", "URL avec identifiants/token intégrés (https://user:pass@) détectée dans la commande"),
    (r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "Clé privée cryptographique détectée dans la commande"),
]


def respond(decision, reason):
    payload = json.dumps({"decision": decision, "reason": reason}, ensure_ascii=True)
    sys.stdout.buffer.write(payload.encode("utf-8"))
    sys.stdout.buffer.flush()
    sys.exit(0)


def _is_pause_exempt_command(cmd: str) -> bool:
    s = str(cmd or "").strip()
    if not s or SHELL_CHAIN_RE.search(s):
        return False
    return bool(EXEMPT_SENTINEL_RE.match(s) or EXEMPT_BAT_RE.match(s))


def _read_pause_lock_meta() -> dict:
    try:
        data = json.loads(PAUSE_LOCK_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main():
    raw = sys.stdin.read()
    if not raw.strip():
        respond("deny", "[HOOK PRETOOLUSE FAIL-CLOSED] Payload stdin vide — commande bloquée par sécurité.")
    try:
        payload = json.loads(raw)
    except Exception as exc:
        respond("deny", f"[HOOK PRETOOLUSE FAIL-CLOSED] Payload JSON invalide ({exc}) — commande bloquée par sécurité.")
    if not isinstance(payload, dict):
        respond("deny", "[HOOK PRETOOLUSE FAIL-CLOSED] Payload JSON non-objet — commande bloquée par sécurité.")

    tc = payload.get("toolCall", {}) or {}
    args = tc.get("args", {}) or {}
    cmd = str(args.get("CommandLine", args.get("command", "")))

    # 1. Anti-Secret Leak Gate en ligne de commande (Invariant 7)
    for pat, label in SECRET_PATTERNS:
        if re.search(pat, cmd):
            respond(
                "deny",
                f"[HOOK SECOPS — INVARIANT 7] Commande bloquée : {label}. "
                "Ne jamais exposer de secret/token en clair dans une commande shell ou git."
            )

    # 2. Verrou déterministe Pause Quota Gemini (Invariant 8)
    if PAUSE_LOCK_FILE.exists() and not _is_pause_exempt_command(cmd):
        meta = _read_pause_lock_meta()
        lock_reason = meta.get("reason") or "Verrou studio_paused.lock actif (PAUSED_QUOTA_GEMINI)."
        lock_resets = meta.get("gemini_resets_utc") or "Inconnu"
        respond(
            "deny",
            f"[HOOK PAUSE QUOTA — INVARIANT 8] Studio en pause déterministe (studio_paused.lock actif). "
            f"Commande bloquée. Raison : {lock_reason}. Reset Gemini prévu (UTC) : {lock_resets}. "
            "Seuls `quota_sentinel.py (check|status|resume)` et `check_quota.bat (--once|--status|--resume)` sont autorisés."
        )

    # 3. Blender headless uniquement si réellement exécuté comme commande (pas dans un chemin/commentaire python)
    blender_exec_match = re.search(
        r'(?:^|[;&|\n]\s*)(?:&\s*)?["\']?(?:[A-Za-z]:\\[^"\']*\\)?blender(?:\.exe)?["\']?(?:\s|$)',
        cmd,
        flags=re.IGNORECASE,
    )
    if blender_exec_match:
        if not re.search(r'(?:\s|^)(?:-b|--background)(?:\s|$)', cmd):
            respond(
                "deny",
                "[HOOK GPU GUARD] Exécution de Blender sans mode headless bloquée : "
                "ajoutez impérativement -b ou --background pour protéger la RTX 2060."
            )

    # 4. Protection anti-force-push sur main (couvre --force, -f, flags groupés -uf, refspec +main / +refs/heads/main)
    if re.search(r'\bgit\s+(?:-[^\s]+\s+)*push\b', cmd, flags=re.IGNORECASE):
        has_force_flag = re.search(r'(?:--force(?:-[a-z-]+)?\b|(?<!-)-[a-zA-Z]*f[a-zA-Z]*\b)', cmd, flags=re.IGNORECASE)
        targets_main = re.search(r'(?<![A-Za-z0-9_/-])(?:refs/heads/)?main(?![A-Za-z0-9_/-])', cmd, flags=re.IGNORECASE)
        has_plus_main = re.search(
            r'(?:^|[\s"\':])\+(?:[^\s:]*:)?(?:refs/heads/)?main(?![A-Za-z0-9_/-])',
            cmd,
            flags=re.IGNORECASE,
        )
        if (has_force_flag and targets_main) or has_plus_main:
            respond(
                "force_ask",
                "[HOOK GIT SHIELD] Push forcé sur la branche 'main' détecté — approbation explicite du PDG requise."
            )

    # 5. Protection suppressions récursives destructrices (Invariant 12 : rm -rf, rm -fr, Remove-Item -Recurse, rd /s)
    if re.search(
        r'\brm\s+-[a-zA-Z]*(?:r[a-zA-Z]*f|f[a-zA-Z]*r)[a-zA-Z]*\b'
        r'|\brm\s+(?:-[a-zA-Z]+\s+)*-[a-zA-Z]*r[a-zA-Z]*\b'
        r'|\bRemove-Item\b[^\n]*-Recurse\b'
        r'|\brd\s+/s\b'
        r'|\brmdir\s+/s\b',
        cmd,
        flags=re.IGNORECASE,
    ):
        respond(
            "force_ask",
            "[HOOK SAFETY — INVARIANT 12] Suppression récursive détectée — accord explicite du PDG obligatoire."
        )

    # 6. PDG Approval Gate sur installation de nouveaux logiciels système (Invariant 7)
    if re.search(r'\b(winget\s+install|choco\s+install|scoop\s+install|msiexec\s+/i)\b', cmd, flags=re.IGNORECASE):
        respond(
            "force_ask",
            "[HOOK INFRA — INVARIANT 7 PDG_APPROVAL_REQUIRED] Installation d'un logiciel système détectée : "
            "validation souveraine du PDG requise avant exécution par ops-infra-provisioning."
        )

    respond("allow", "Commande autorisée.")


if __name__ == "__main__":
    main()
