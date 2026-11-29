---
name: qa-adversarial-visual-audit
description: >-
  Use when conducting strict, zero-complacency Red Team visual or animation QA audits against AAA fighting game references using real in-game screenshots and server-enforced Limiting Factor scoring.
---

# Protocole QA Artistique & Animation Adversarial (Red Team — Zéro Complaisance)

## Règles Inviolables
1. **Inspection Visuelle Réelle Obligatoire** :
   - Ouvre et inspecte visuellement chaque capture `.png` réelle dans `studio/qa/evidence/<version>/stage_<N>/` (pour la version produit `Wesnoth Fighters = v[Époque].[Cycle]` et le `Stage #1, #2, ...` en cours : Face, 3/4, Profil, Dos, Gros plan visage/mains, Arène en combat, Planche d'animation).
   - Ne note **JAMAIS** d'après des logs texte ou des déclarations du Pôle Production.
2. **Comparaison Sans Pitié aux Standards Modernes** :
   - Demande-toi honnêtement : *« Si un joueur Steam voit cette capture à côté de Granblue Fantasy Versus, Soulcalibur VI ou d'un personnage Mixamo bien éclairé, va-t-il dire "Wouah, c'est propre" ou "C'est moche / bricolé" ? »*
3. **Loi du Facteur Limitant (Verrouillée Côté Serveur MCP)** :
   - Soumets les notes détaillées par axe via `qa_submit_review` (`version` = `v[Époque].[Cycle]`, `build_stage` = numéro du `Stage #N`). Le serveur MCP calcule automatiquement `note_finale = min(axes)` — aucune compensation entre un beau décor et un personnage laid !
   - Toute note sous le seuil du cycle = **VETO BLOQUANT** + convocation automatique du Pôle Veille (`veille-3d-assets-animation`).
4. **Feedback Actionnable** :
   - Pour chaque axe < seuil, cite précisément le défaut observé sur l'image (ex : « épaule droite pincée sur frame 12 », « visage sans relief normal map », « éclairage plat sans rim light ») et la cause racine supposée.
