---
name: fgc-combat-architecture-60hz
description: >-
  Use when designing or coding deterministic 60 Hz fighting game combat mechanics: FSM states, 6-button inputs, motion input buffer (236/623/214/charge), hitboxes/hurtboxes, frame data JSON, throws, AI, and rollback netcode.
---

# Architecture Combat FGC Déterministe 60 Hz

## Invariants Gameplay
1. **Simulation Fixe 60 Hz** : Pas de dépendance au delta variable d'affichage. Toute durée s'exprime en **frames entières** (`1 frame = 16.666 ms`).
2. **Frame Data 100 % Data-Driven (`game/data/fighters/<id>.json`)** :
   - Chaque coup définit : `startup`, `active`, `recovery`, `damage`, `chip_damage`, `hitstun`, `blockstun`, `hitstop`, `pushback_hit`, `pushback_block`, `guard_type` (`HIGH`/`MID`/`LOW`), `cancel_window`, `hitboxes[]`.
3. **Input Buffer (16 frames)** :
   - Détection tolérante et sans faux positifs des quarts de cercle (`236`, `214`), Dragon Punch (`623`), charges (`[4]6`) et raccourcis choppe (`LP+LK`).
4. **Règles Compétitives Anti-Exploits** :
   - Exclusion formelle de `HIT_STUN` et `BLOCK_STUN` pour les choppes (0 tick-throw imblocable).
   - Fenêtre de déchoppe active (*Tech Break*) de 8 frames sur input dédié uniquement (0 mash-escape).
   - Sas d'invulnérabilité aux choppes de **5 frames au Wakeup** et en sortie de garde.
5. **Sérialisation & Rollback** :
   - État de match intégralement sérialisable (positions, états FSM, frames courantes, PV, jauges, projectiles) pour tests de non-régression déterministes et netcode rollback.
