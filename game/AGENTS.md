# ⚙️ RULES LOCALES — MOTEUR & CODE DU JEU (`game/`)

1. **Accès Strict** : Seuls les agents du **Pôle 2 (Production)** ont le droit de modifier `game/`. Interdiction absolue pour `studio-ops-coordinator`, `studio-dra-architect` et le Pôle 3 (QA).
2. **Déterminisme 60 Hz** : La simulation de combat tourne à pas fixe (`1/60 s`), découplée du framerate de rendu, avec frame-data externalisée dans `game/data/fighters/*.json`.
3. **Retargeting Humanoïde Standardisé** : Tous les combattants humanoïdes partagent un squelette compatible `SkeletonProfileHumanoid` (Mixamo / UniRig) et des `AnimationLibrary` modulaires.
4. **Budget Temps Réel (RTX 2060 6 Go VRAM)** : 60 FPS constants (`< 16.66 ms/frame`), zéro erreur console, tests automatisés headless obligatoires avant toute soumission en QA.
5. **Fidélité Lore *The Battle for Wesnoth*** : Noms, factions, arènes et esthétique médiévale-fantastique strictement fidèles à l'univers d'Irdya.
