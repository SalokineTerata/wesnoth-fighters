# Politique de Sécurité (`SECURITY.md`)

## Versions supportées

Les correctifs de sécurité sont publiés exclusivement sur la branche principale et les versions homologuées suivantes :

| Version / Branche | Statut de support |
| :--- | :--- |
| **`main` (`v1.1+`)** | ✅ Supportée (mises à jour de sécurité actives) |
| **Versions ou commits antérieurs** | ❌ Non supportés |

---

## Signaler une vulnérabilité (Divulgation coordonnée)

**Règle impérative** : **N'ouvrez jamais d'Issue GitHub publique, de Pull Request ou de discussion publique pour signaler une faille de sécurité** (y compris dans les scripts Python du studio, le serveur Cockpit local, les hooks, les lanceurs `.bat`, le pipeline d'assets ou le jeu Godot).

Veuillez utiliser **exclusivement** le canal privé officiel de GitHub :

- **GitHub Private Vulnerability Reporting** : [`https://github.com/SalokineTerata/wesnoth-fighters/security/advisories/new`](https://github.com/SalokineTerata/wesnoth-fighters/security/advisories/new)

### Informations recommandées dans votre signalement
- Description précise de la vulnérabilité et de son périmètre (fichier, composant, version/commit).
- Étapes de reproduction ou preuve de concept minimale.
- Impact potentiel estimé et, si applicable, piste de remédiation.

### Délais indicatifs de traitement
- **Accusé de réception** : sous **48 à 72 heures ouvrées**.
- **Triage initial et évaluation de criticité** : sous **7 jours**.
- **Publication du correctif & divulgation coordonnée** : après validation complète du correctif sur `main` et en coordination avec le rapporteur.
