---
name: ui-hud-fgc-ergonomics
description: >-
  Use when designing and implementing the fighting game menus, 3D character select, combat HUD, training mode frame-data overlay, and keyboard/gamepad remapping.
---

# Design UI / HUD & Ergonomie FGC

## Standards Ergonomiques eSport
1. **Lisibilité Périphérique en Combat** :
   - Barres de vie haut de l'écran avec décroissance de dégâts retardés (couleur contrastée), portrait + nom + blason Wesnoth, timer central lisible en un coup d'œil, indicateurs de rounds.
   - Jauges de Super en bas de l'écran, popups de feedback (`COUNTER!`, `PUNISH!`, `FIRST ATTACK!`, `PERFECT!`).
2. **Flux Menus 0-Friction** :
   - Navigation 100 % Clavier + Manette (D-Pad/Stick + A/B) avec focus visuel net.
   - **Mode Training** intégré dès que possible (affichage optionnel Hitboxes/Hurtboxes, Frame Advantage `+2/-4`, historique d'inputs).
   - Menu Remapping persistant (`user_controls.json`) pour P1 & P2.
