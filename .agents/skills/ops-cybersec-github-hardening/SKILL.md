---
name: ops-cybersec-github-hardening
description: >-
  Use when conducting deep cybersecurity code audits (Python, GDScript, JS, Batch, Hooks), full Git history secret/PII forensics (git log --all), .gitignore and SECURITY.md verification, and GitHub repository Pre-Public Readiness hardening (Branch Protection, Secret Scanning, Push Protection, Dependabot, Pages/Actions permissions).
---

# Protocole Cybersécurité Code, Forensique Git & Hardening GitHub (*Pre-Public Readiness*)

## 1. Audit SAST Multi-Langages (Zéro Complaisance)
1. **Python (`studio/`, `assets_pipeline/`, `.agents/hooks/`)** :
   - Interdire toute exécution shell interpolée non sanitisée (`shell=True` avec entrée externe, `eval`, `exec`, `pickle.loads`).
   - Vérifier que chaque route HTTP de `studio/scripts/cockpit_server.py` (`/evidence/`, `/qa-report`) valide strictement les paramètres (`int` pour `id`) et applique `Path.resolve().is_relative_to(...)` contre le *Path Traversal*, ainsi que `html.escape()` contre le XSS réfléchi/stocké.
   - Exiger des requêtes SQLite 100 % paramétrées (`?`) dans `studio/mcp/` et `studio/scripts/`.
   - Vérifier que les hooks `PreToolUse` ne laissent pas passer d'écriture de secrets ou de commandes destructrices silencieusement.
2. **JavaScript & HTML (`cockpit/`, `docs/`)** :
   - Vérifier que toute donnée dynamique injectée dans `innerHTML` passe par `esc()` (échappement `&`, `<`, `>`, `"`, `'`).
   - Imposer `rel="noopener noreferrer"` sur tous les liens `target="_blank"`.
   - Bannir tout script externe non audité, tracker tiers, secret ou chemin absolu de poste développeur dans `docs/`.
3. **GDScript (`game/scripts/`) & Batch (`*.bat`)** :
   - Certifier l'absence d'`OS.execute` arbitraire, de sockets/requêtes HTTP cachées ou d'identifiants en dur dans les lanceurs `.bat`.

## 2. Forensique Intégrale de l'Historique Git (`git log --all`)
1. Scanner **tous les commits, branches et tags** (`git log --all --full-history -p` / scan regex sur tous les blobs accessibles) pour détecter :
   - Jetons GitHub (`ghp_*`, `github_pat_*`, `gho_*`, `ghs_*`), clés Google (`AIza*`), clés API (`sk-*`), blocs de clés privées PEM/SSH, URLs authentifiées (`https://user:token@...`), fichiers `.env` ou bases `studio_v2.db` contenant des traces locales.
   - Chemins personnels sensibles ou binaires géants accidentellement committés.
2. **Règle d'Élimination** : Un secret présent dans un ancien commit (même supprimé au `HEAD`) constitue un **`FAIL_BLOCKED` immédiat** exigeant révocation + purge d'historique (`git filter-repo`) avant tout passage Public.

## 3. Hygiène `.gitignore` & Politique `SECURITY.md`
1. **`.gitignore`** : Doit exclure `.env*`, `*.pem`, `*.key`, `studio/data/studio_v2.db`, `studio/data/*.log`, `studio/data/*.lock`, `studio/data/quota_sentinel.json`, `cockpit/data/studio_snapshot.json`, `game/.godot/`, `__pycache__/`, `.cache/`, `*.blend`, `*.blend1` et caches lourds reproductibles.
2. **`SECURITY.md`** : Doit exister à la racine du dépôt, définir les versions supportées et orienter tout signalement vers *GitHub Private Vulnerability Reporting* (jamais d'issue publique pour une faille 0-day).

## 4. Checklist de Durcissement GitHub (*Repository Hardening*)
- **Branch Protection / Ruleset (`main`)** : Bloquer `force push` et suppression de `main`, exiger l'historique linéaire/propre.
- **Secret Scanning & Push Protection** : Activés dans *Settings -> Code security*.
- **Dependabot Alerts & Security Updates** : Activés pour surveiller les CVE dépendances.
- **Private Vulnerability Reporting** : Activé pour recevoir les rapports de sécurité en privé.
- **GitHub Actions & GitHub Pages** : Permissions par défaut du `GITHUB_TOKEN` réglées sur *Read repository contents and packages permissions* (`contents: read`) ; Actions tierces épinglées sur un hash SHA de commit complet ; déploiement GitHub Pages restreint à la branche `main` (`/docs`).

## 5. Verdict Binaire & Gate Souverain
- Émettre le rapport `docs/security/AUDIT_CYBERSEC_PRE_PUBLIC_<VERSION>.md` concluant par **`VERDICT: PASS`** ou **`VERDICT: FAIL_BLOCKED`**.
- **Gate Inviolable** : Tant que le verdict n'est pas `PASS` **et** que le PDG n'a pas basculé le dépôt en Public, le dépôt demeure Privé et `ops-web-showcase` reste bloqué.
