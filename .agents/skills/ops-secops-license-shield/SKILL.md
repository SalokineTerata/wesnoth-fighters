---
name: ops-secops-license-shield
description: >-
  Use when auditing repository security, scanning for leaked tokens/secrets, checking dependency CVEs, verifying legal licenses of 3D/audio assets (CC0/MIT/Mixamo), and hardening .gitignore prior to GitHub sync.
---

# Protocole SecOps, Anti-Fuite Secrets & Conformité Licences

## Checklist Obligatoire Avant Tout Push GitHub
1. **Scan Anti-Secrets** : Rechercher tout jeton GitHub (`ghp_*`, `github_pat_*`), clé API Google (`AIza*`), clé secrète (`sk-*`), en-tête de clé privée PEM ou fichier `.env` dans les fichiers indexés ou modifiés. Tout secret détecté = **VETO SECOPS BLOQUANT**.
2. **Audit Licences Assets (`asset_list`)** :
   - Vérifier que chaque asset 3D, texture PBR, animation et son possède un champ `source_url` et `license` explicite et compatible (`CC0`, `MIT`, `Apache-2.0`, `CC-BY` avec `CREDITS.md` à jour, ou `Adobe Mixamo Royalty-Free`).
3. **Hygiène `.gitignore` & Poids** :
   - Exclure `.godot/`, `__pycache__/`, `*.log`, `*.tmp`, `.env*`, fichiers > 50 Mo non-LFS.
4. **Mises à Jour de Sécurité** : Identifier toute vulnérabilité CVE critique dans les dépendances Python / moteur et ouvrir une tâche vers `ops-infra-provisioning`.
