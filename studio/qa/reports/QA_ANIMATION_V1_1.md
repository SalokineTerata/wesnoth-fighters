# 🔴 RAPPORT RED TEAM QA ANIMATION, RIGGING & GAME FEEL — `v1.1` (BUILD STAGE 1)

> **Juge** : `qa-animation-gamefeel` (Pôle 3 — Assurance Qualité Adversariale, audit multimodal exécuté par sous-agent `self` sous modèle `pro`)  
> **Verdict Global (`animation`)** : **VETO CRITIQUE — `5.0 / 20`** *(Seuil requis `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critère Limitant** : `skinning_rig` (`5.0 / 20`)  
> **Référentiels Normatifs** : [`FGC_AAA_BENCHMARK_V1_1.md`](file:///D:/dev/wesnoth-fighters/docs/adr/FGC_AAA_BENCHMARK_V1_1.md) (`ADR-004`), [`ART_DIRECTION_BIBLE_V1_1.md`](file:///D:/dev/wesnoth-fighters/docs/art/ART_DIRECTION_BIBLE_V1_1.md), `ADR-002`

---

## 1. PREUVES VISUELLES RÉELLES INSPECTÉES

- [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png) (Postures `idle` in-game)
- [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png) (Impact `COUNTER HIT!` in-game)
- [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png) (Capture censée documenter garde + Block Spark)
- [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png) (Capture Frame `#00008`, `HITSTOP: 3f`, `P1:[ATTACK_ACTIVE] P2:[HITSTUN]`)
- [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png) (Gros plan déformation rig/skinning/arme)
- [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_combat_poses_sheet.png) (8 poses clés Blender : `IDLE`, `GUARD`, `5L_ACT`, `5M_ACT`, `5H_ACT`, `2H_ACT`, `236_SP`, `VICTORY`)
- [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_combat_poses_sheet.png) (8 poses clés Blender : `IDLE`, `CROUCH`, `5L_ACT`, `5M_ACT`, `5H_ACT`, `2H_ACT`, `214_CHG`, `VICTORY`)

---

## 2. GRILLE DE NOTATION ADVERSARIALE (LOI DU FACTEUR LIMITANT)

| Axe d'Évaluation | Note / 20 | Statut | Synthèse Factuelle |
| :--- | :---: | :---: | :--- |
| `skinning_rig` | **5.0** | **KO CRITIQUE** | **Facteur limitant** : déchirures polygonales sur tabard/cape/pagne dès la moindre flexion de jambe, pincements sévères aux chevilles, cisaillement bras/brassard, prise d'arme flottante/traversante sur la hache. |
| `locomotion_fluidity` | **7.5** | VETO | Aucune capture vidéo ou séquence d'images de marche/dash/recovery fournie ; pincement de chevilles et perte d'appui pied arrière visibles sur `2H_ACT` et `5H_ACT` des planches contact. |
| `combat_keyposes` | **8.5** | VETO | Poses d'attaque reconnaissables sur les planches, mais capture `GUARD` in-game (`v1_1_evidence_04`) totalement ratée (les deux persos en `IDLE`), main gauche orque figée en griffe tendue, interpénétration totale des corps/armes à l'impact (`03`). |
| `impact_gamefeel` | **5.5** | **KO CRITIQUE** | **0 Hit Spark et 0 Weapon Trail visibles** sur `v1_1_evidence_03` (`COUNTER HIT!`) et `v1_1_evidence_05` (`ATTACK_ACTIVE` / `HITSTOP: 3f`) ; **0 Block Spark** et 0 garde sur `v1_1_evidence_04`. |
| **NOTE FINALE (`min(axes)`)** | **5.0 / 20** | **VETO CRITIQUE** | **Rejet bloquant — Rebouclage obligatoire Pôle 1 (`veille-3d-assets-animation`).** |

---

## 3. CONSTATS FACTUELS PAR AXE

### 3.1 `skinning_rig` (`5.0 / 20` — Facteur Limitant)
1. **Éventrement des vêtements bas et capes sur toutes les poses** :
   - Sur [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png), [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png) et les 7 poses actives de [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_combat_poses_sheet.png), le tabard et la cape de Konradin se déchirent en éclats triangulaires pointus qui traversent ses hanches et cuisses.
   - Même phénomène sur le pagne (`Orc_Loincloth`) et la sangle rouge de Grashnak visibles en lambeaux déchiquetés sur [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_combat_poses_sheet.png) (`CROUCH`, `5M_ACT`, `5H_ACT`, `2H_ACT`, `VICTORY`) et in-game (`02`, `06`).
   - Cause racine vérifiée dans [`rig_and_animate_fighters.py`](file:///D:/dev/wesnoth-fighters/assets_pipeline/scripts/rig_and_animate_fighters.py#L271-L346) : attribution purement analytique des poids par distance euclidienne sommet par sommet avec seuils brutaux (`p.z < leg_z_max - 0.06`, `p.x > 0.025`), séparant violemment des sommets adjacents d'une même pièce de tissu entre `Hips`, `LeftUpperLeg` et `RightUpperLeg`.
2. **Pincement critique des chevilles et coudes/épaules** :
   - Chevilles étranglement en « sablier » nettement visible sur `swordsman_weldyn_combat_poses_sheet.png` (`GUARD`, `5H_ACT`, `2H_ACT`, `VICTORY`), `grunt_northerner_combat_poses_sheet.png` (`5M_ACT`, `2H_ACT`, `VICTORY`) et `v1_1_evidence_02`.
   - Écrasement/cisaillement de l'avant-bras droit de Grashnak à travers son brassard (`v1_1_evidence_06`), déchirure autour du cou sous le manteau de fourrure (`v1_1_evidence_06`), et perforation de la spallière/bras de Konradin (`v1_1_evidence_06`).
3. **Prise d'arme et doigts rigides** :
   - Dans `v1_1_evidence_02` et `06`, la main droite de Grashnak ne referme pas ses doigts autour du manche de la hache (le manche traverse l'avant-bras / flotte devant le poignet) ; sa main gauche reste figée dans toutes les poses avec 5 doigts droits écartés.

### 3.2 `locomotion_fluidity` (`7.5 / 20`)
- `ADR-004` (§3.2) exige une séquence visuelle prouvant l'absence de *foot-sliding* et la propreté des transitions *Startup -> Active -> Recovery*. Aucune vidéo ni séquence multi-frames en locomotion (`walk_fwd`, `walk_back`, `dash_fwd`) ou en attaque n'a été fournie dans `studio/qa/evidence/`.
- Sur les planches statiques Blender (`2H_ACT` des deux personnages, `5H_ACT` de Grashnak), le pied arrière se soulève sans articulation des phalanges ni maintien de volume de la botte.

### 3.3 `combat_keyposes` (`8.5 / 20`)
- Les poses d'intention (`5L`, `5M`, `5H`, `2H`, `236`/`214`) sur les planches contact Blender restent lisibles en silhouette de mouvement, **cependant** :
  - **Absence de preuve de pose de Garde in-game** : [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png) montre les deux combattants simplement en `IDLE` (dans [`capture_qa_evidence.gd`](file:///D:/dev/wesnoth-fighters/game/tests/capture_qa_evidence.gd#L108-L118), P1 recule en maintenant `BTN_LEFT` pendant les 13 frames de startup du `5H` de Grashnak et sort de portée, empêchant tout `BLOCK`).
  - **Interpénétration sévère à l'impact (`v1_1_evidence_03`)** : au moment du `COUNTER HIT!`, l'épée de Konradin pénètre profondément dans le torse/fourrure de Grashnak tandis que la hache de Grashnak transperce le bassin/flanc de Konradin.

### 3.4 `impact_gamefeel` (`5.5 / 20`)
- **Défaillance totale de preuve VFX sur les captures d'impact et de garde** :
  - Sur [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png) (`COUNTER HIT!` affiché sur HUD + barre rouge retardée active), **aucun Hit Spark** et **aucune traînée d'arme (Weapon Trail)** ne sont visibles à l'image.
  - Sur [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png), alors que le jeu indique explicitement `FRAME #00008 | HITSTOP: 3f | P1:[ATTACK_ACTIVE] P2:[HITSTUN]` avec hitbox rouge chevauchant la hurtbox verte, **aucun spark d'impact ni trail d'arme** n'apparaît non plus dans la scène 3D.
  - Sur [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png), **aucun Block Spark bleu acier (`#5BA4FF`)**, aucun `GUARD` et aucune garde active.
  - Cause technique probable observée dans [`CombatVFXManager.gd`](file:///D:/dev/wesnoth-fighters/game/scripts/visual/CombatVFXManager.gd#L78-L80) et [`capture_qa_evidence.gd`](file:///D:/dev/wesnoth-fighters/game/tests/capture_qa_evidence.gd#L98) : les sparks ont une durée très courte (`0.085–0.15 s`) pilotée par `_process(delta)` temps réel et non par la simulation 60 Hz déterministe (ou meurent dès qu'un `await process_frame` subit un `delta` élevé après chargement/compilation).

---

## 4. ACTIONS CORRECTIVES EXIGÉES

1. **Rebouclage Pôle 1 (`veille-3d-assets-animation`, `ADR-002`)** : Remplacer le skinning analytique brut par distance sur coques `Solidify` par un rigging/skinning véritablement conforme `ADR-002` (Mixamo / Heat-Diffuse / `Data Transfer` propre avec *Preserve Volume*, os ou poids dédiés pour tabard/cape/pagne sans séparation gauche/droite brutale, fermeture des doigts de la main droite autour de `WeaponSlot_R`, pose naturelle des doigts de la main gauche).
2. **Correction VFX Game Feel déterministe** : Synchroniser l'avancement des sparks et weapon trails sur l'horloge 60 Hz (et les geler visuellement durant `hitstop_frames` pour un hit-confirm percutant à l'écran, comme dans *SF6* / *GBVSR*).
3. **Preuves QA complètes exigées au prochain passage** :
   - Séquence multi-frames `Startup -> Active -> Recovery` in-game + boucle `walk_fwd` / `walk_back` (ou capture vidéo MP4/frames consécutives) vérifiant `0 foot-sliding`.
   - Capture réelle d'une **Garde réussie** (`GUARD` + pose de garde + Block Spark bleu acier `#5BA4FF` visible) et d'un **Hit réussi** (Hit Spark ambre/or + Weapon Trail visibles).

---

# 🔴 RÉAUDIT RED TEAM QA ANIMATION, RIGGING & GAME FEEL — BUILD STAGE #2 (`v1.1-S2`)

> **Juge** : `qa-animation-gamefeel` (Pôle 3 — Tribunal Red Team QA, modèle `gemini-4-neon-xhigh`)  
> **Verdict Global (`animation`, Stage #2)** : **VETO CRITIQUE — `5.5 / 20`** *(+0.5 vs Stage #1 `5.0/20`, seuil `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critère Limitant** : `skinning_rig` (`5.5 / 20`)  
> **Ticket Coresponsabilité Veille (Auto-MCP)** : `PAG-VETO-V11-S2-ANIMATION`  
> **Alerte P0 Intégration** : Les `.glb` riggés Stage #2 (`18:13:56` / `18:14:30`) n'ont **pas été ré-importés** dans `game/.godot/imported/` (toujours au Stage #1 `17:13`). L'audit évalue donc à la fois les planches Blender Stage #2 réelles et les captures in-game Stage #2 (`18:25`).

## 5. PREUVES STAGE #2 INSPECTÉES

- In-game Vulkan Stage #2 : [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png), [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png), [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png), [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png), [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png), [`v1_1_evidence_08_demo_ai_attract_mode.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_08_demo_ai_attract_mode.png), [`v1_1_evidence_09_startup_active_recovery_sequence.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png)
- Planches poses Blender Stage #2 : [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png)

---

## 6. GRILLE DE NOTATION COMPARATIVE STAGE #1 vs STAGE #2 (`v1.1-S2`)

| Axe d'Évaluation | Stage #1 | Stage #2 | Écart | Statut | Synthèse Factuelle Stage #2 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `skinning_rig` | 5.0 | **5.5** | +0.5 | **KO CRITIQUE** | **Facteur limitant** : le graphe soudé + transfert KDTree K=4 supprime le grand écartèlement central et le décollement des épaulières sur les planches Blender Stage #2, mais **(1) n'est pas importé en jeu (cache `.scn` Stage #1)**, **(2) les chevilles s'étranglent en tige aiguille sur les 8 poses des 2 combattants**, **(3) le pied arrière du Grunt s'écrase en `CROUCH`**, et **(4) la prise d'arme reste ouverte/flottante**. |
| `locomotion_fluidity` | 7.5 | **8.5** | +1.0 | VETO | Progrès réel avec la planche 3 panneaux `v1_1_evidence_09` (`STARTUP -> ACTIVE -> RECOVERY`, pieds mesurés `Y = 0.086–0.133 m` sans enfoncement sous le sol, pied arrière ancré à 4 cm près). Manque toujours une séquence locomotion `walk_fwd` / `walk_back` / `dash` (`ADR-004` §3.2) et l'étranglement des chevilles + pied arrière écrasé du Grunt cassent l'appui visuel. |
| `combat_keyposes` | 8.5 | **9.5** | +1.0 | VETO | Pose `guard_stand` enfin prouvée en jeu (`04`) et intentions `STARTUP -> ACTIVE -> RECOVERY` lisibles (`09`). Pénalisé par de fortes interpénétrations d'armes/corps (`09` panneau 1 hache dans le ventre de P1, panneau 3 épée plantée verticalement dans le sol + hache traversant l'épaule de P1, `03` et `06`), main gauche orque encore figée doigts écartés. |
| `impact_gamefeel` | 5.5 | **8.0** | +2.5 | VETO | **Gros progrès fonctionnel** : Hit Spark ambre (`03`, `08`, `09`), Block Spark `#5BA4FF` + `GUARD` (`04`) et Slash Trail sont enfin visibles à la frame exacte. **Reste sous `12.0`** : Hit Flash transformant Grashnak + hache en fantôme blanc opaque (`08`, `09` panneau 2), ruban de trail en grand triangle bleu plat recouvrant le visage (`03`, `05`, `09`), sparks en anneau plat + bâtons basiques. |
| **NOTE FINALE (`min(axes)`)** | **5.0 / 20** | **5.5 / 20** | **+0.5** | **VETO CRITIQUE** | **Rejet bloquant — Rebouclage Pôle 1 (`veille-3d-assets-animation`) + ré-import Godot.** |

---

## 7. CONSTATS CHIRURGICAUX STAGE #2

### 7.1 `skinning_rig` (`5.5 / 20` — Facteur Limitant)
1. **Étranglement catastrophique des chevilles en aiguille (Blender Stage #2)** :
   - Sur **l'intégralité des 8 panneaux** de [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png) et [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png), la jonction tibia/botte au-dessus du pied se pince jusqu'à devenir un fil quasi nul.
   - Cause probable : coupure franche des poids `LowerLeg` sous `z = 0.08` reversés brutalement sur `Foot`, combinée au skinning linéaire sans préservation de volume et à une torsion/rotation de l'os `Foot` face à `LowerLeg` dans `solve_leg_ik`.
2. **Non-propagation en jeu (Cache Stage #1)** :
   - `game/.godot/imported/char_*.glb-*.scn` étant resté au `17:13`, les captures `02`, `03`, `04`, `06`, `09` affichent encore les déchirures Stage #1.
3. **Pied arrière écrasé en `CROUCH` & prise d'arme défaillante** :
   - Panneau 2 (`CROUCH`) de `grunt_northerner_combat_poses_sheet.png` : le pied arrière est écrasé à plat avec effondrement du tibia (`solve_leg_ik` / pose `crouch`).
   - Sur `grunt_northerner_combat_poses_sheet.png` (panneau 6 `2H_ACT`) et `grunt_northerner_three_quarter.png`, la main droite ne referme pas ses doigts autour du manche (manche flottant/traversant) ; la main gauche reste figée doigts ouverts.
   - Panneaux 5 et 6 de `swordsman_weldyn_combat_poses_sheet.png` : taches noires de clipping peau/armure sur l'épaulière et le bras en flexion prononcée + franges irrégulières bas de tabard/cape.

### 7.2 `impact_gamefeel` & `combat_keyposes` (`8.0 / 20` et `9.5 / 20`)
1. **Hit Flash destructeur (`v1_1_evidence_08`, `v1_1_evidence_09` panneau 2)** : Grashnak et sa hache deviennent un bloc blanc uniforme sans aucun relief, noyant complètement la pose d'impact et le hit-confirm.
2. **Weapon Trail en triangle plat (`v1_1_evidence_03`, `05`, `09`)** : Le pré-amorçage à 2 échantillons produit un grand triangle bleu translucide à bords droits qui couvre la tête/poitrine de P2 (et brouille partiellement la hitbox rouge sur `05`), au lieu d'une courbe effilée suivant l'arc de coupe.
3. **Interpénétrations sur `09` et `06`** : Sur `09` panneau 1, la hache de Grashnak traverse le ventre de Konradin ; sur `09` panneau 3 (`RECOVERY`), Konradin se penche à 90° en plantant la pointe de son épée verticalement dans le sol pendant que la hache traverse son épaule.

---

## 8. ACTIONS CORRECTIVES IMPÉRATIVES POUR BUILD STAGE #3 (`v1.1-S3`)

1. **Correction Rig/Skinning Chevilles, `CROUCH` & Mains (`rig_and_animate_fighters.py`)** :
   - Supprimer l'étranglement en aiguille des chevilles (vérifier l'alignement d'axe/roll `LowerLeg` vs `Foot` dans `solve_leg_ik` et garantir une rampe de poids progressive sur `z ∈ [0.05, 0.22]` sans discontinuité à `0.08`, avec `use_deform_preserve_volume` / contrôle de torsion).
   - Corriger l'IK du pied arrière du Grunt en `crouch` pour qu'il repose sur l'avant-pied/talon sans écrasement.
   - Fermer la pose des doigts de la main droite sur le manche (`WeaponSlot_R`) et relâcher en garde naturelle la main gauche de Grashnak.
2. **Ré-import Godot Obligatoire** : Lancer `Godot --headless --path game --import` avant toute capture Stage #3 pour que les `.glb` riggés Stage #3 soient réellement évalués en jeu.
3. **Polissage Game Feel & Preuves Locomotion** :
   - Calibrer `hit_flash_intensity` (ex. `albedo_mix <= 0.35`, `emission <= 0.45`) pour garder la silhouette et le modelé lisibles à l'impact.
   - Augmenter la subdivision/interpolation d'arc du Slash Trail (`>= 6` segments courbes affinés, largeur réduite) et enrichir les Hit/Block sparks (cœur brillant + éclats effilés directionnels).
   - Ajuster la pose `5H` `RECOVERY` (éviter l'épée plantée verticalement dans le sol) et ajouter une preuve multi-frames `walk_fwd` / `walk_back` (`ADR-004` §3.2).

---

# 🟢 RÉAUDIT RED TEAM QA ANIMATION, RIGGING & GAME FEEL — BUILD STAGE #3 (`v1.1-S3`)

> **Juge** : `qa-animation-gamefeel` (Pôle 3 — Tribunal Red Team QA, modèle `gemini-4-neon-xhigh`)  
> **Verdict Global (`animation`, Stage #3)** : **PASS — `12.0 / 20`** *(**+6.5 pts** vs Stage #2 `5.5/20`, +7.0 vs Stage #1 `5.0/20` ; seuil Vertical Slice `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critères Limitants** : `skinning_rig` (`12.0 / 20`) & `impact_gamefeel` (`12.0 / 20`)  
> **Statut Sync Cache Godot (`S3-1`)** : **VALIDÉ** — les `.glb` riggés Stage #3 (`17:35:32` / `17:36:01`) ont bien été ré-importés (`17:37:00` / `17:37:07`) avant les 10 captures Vulkan (`17:38`).

## 9. PREUVES STAGE #3 INSPECTÉES (`28/11/2026 17:35–17:38`)

- In-game Vulkan Stage #3 (10/10) : [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png), [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png), [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png), [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png), [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png), [`v1_1_evidence_08_demo_ai_attract_mode.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_08_demo_ai_attract_mode.png), [`v1_1_evidence_09_startup_active_recovery_sequence.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png), [`v1_1_evidence_10_locomotion_walk_cycle.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_10_locomotion_walk_cycle.png)
- Planches poses Blender Stage #3 : [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png)

---

## 10. GRILLE DE NOTATION COMPARATIVE STAGE #1 vs STAGE #2 vs STAGE #3 (`v1.1-S3`)

| Axe d'Évaluation | Stage #1 | Stage #2 | Stage #3 | Écart S2→S3 | Statut | Synthèse Factuelle Stage #3 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `skinning_rig` | 5.0 | 5.5 | **12.0** | +6.5 | **PASS (LIMITANT)** | **Transformation complète** : le correctif `-pole` (0° torsion axiale) + blend cheville continu `_smoothstep(0.04, 0.38)` + `use_deform_preserve_volume = True` élimine **100 % de l'étranglement des chevilles en aiguille** sur les 16 poses Blender et les 10 captures in-game. Pied arrière `CROUCH` sain (panneau 2), 0 déchirure de tabard/cape/pagne en jeu, prise d'épée de Konradin propre. Réserves mineures (`v1.2`/S4) : manche du couperet frôlant/traversant légèrement la main droite de Grashnak en A-pose/`2H_ACT`, léger soulèvement du col de fourrure en torsion `5M_ACT` et brèche d'armure au coude gauche (`06`). |
| `locomotion_fluidity` | 7.5 | 8.5 | **13.0** | +4.5 | **PASS** | **Nouvelle preuve `v1_1_evidence_10_locomotion_walk_cycle.png` validée (`ADR-004` §3.2)** : cycle `WALK_FWD (x=-730 -> -80) -> WALK_BACK (x=-680)` à caméra et recadrage strictement fixes, foulées lisibles, appuis au sol propres avec ombres de contact nettes et **0 foot-sliding / 0 flottement**. Séquence `09` également à cadrage fixe et appuis ancrés. |
| `combat_keyposes` | 8.5 | 9.5 | **13.0** | +3.5 | **PASS** | **Pose `5H RECOVERY` corrigée (`09` panneau 3)** : l'épée reste haute et horizontale bien au-dessus du sol (fini le plantage vertical dans le dallage !), recul en hitstun de Grashnak lisible. Pose `GUARD` (`04`), `COUNTER HIT` (`08`), `STARTUP -> ACTIVE -> RECOVERY` (`09`) et les 16 poses clés Blender sont claires et distinctes. Mineur : chevauchement occasionnel du long manche de hache à très courte portée (`09` P1/P3). |
| `impact_gamefeel` | 5.5 | 8.0 | **12.0** | +4.0 | **PASS (LIMITANT)** | **Vrais gains de lisibilité** : Slash Trail affiné aux 25 % distaux (`03`, `09` P2) n'obstruant plus le visage ni la hitbox rouge en Entraînement (`05`), panneau 3 de `09` nettoyé post-spark, différenciation claire Hit (`03`), Counter-Hit (`08`) et Block `#5BA4FF` + `GUARD` (`04`), 0 fantôme blanc sur `03` et `08`. Réserves de finition (`v1.2`/S4) : le flash frame 1 sur `09` panneau 2 délave encore Grashnak en beige clair (mix 0.30 linéaire + émission plate), le flash `GUARD` (`04`) surexpose le visage de Konradin, et les sparks restent composés d'anneaux/bâtonnets géométriques basiques. |
| **NOTE FINALE (`min(axes)`)** | **5.0 / 20** | **5.5 / 20** | **12.0 / 20** | **+6.5** | **PASS `v1.1`** | **Seuil Vertical Slice `v1.1` (`12.0/20`) atteint sans complaisance — 4/4 axes >= 12.0.** |

---

## 11. VALIDATIONS CLÉS & AXES D'AMÉLIORATION POST-HOMOLOGATION (`S4` / `v1.2`)

### Validations Acquises en Stage #3
1. **Zéro étranglement de cheville** : vérifié visuellement sur les 8 poses de [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), les 8 poses de [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png), et les captures in-game `02`–`10`.
2. **Poses critiques corrigées** : pied arrière sain en `CROUCH` (Grunt panneau 2), épée maintenue au-dessus du sol en `5H` recovery (`09` panneau 3), cadrage fixe sur les triptyques `09` et `10`.
3. **Preuve Locomotion 60 Hz (`10`)** : `WALK_FWD` (2 phases d'appuis opposés) et `WALK_BACK` (recul garde) démontrés à caméra fixe avec ombres ancrées au dallage.
4. **Slash Trail & Hitbox Training (`03`, `05`, `09`)** : le ruban affiné (`TRAIL_RIBBON_INNER_BLEND = 0.75`) dégage entièrement les visages et la hitbox rouge de `v1_1_evidence_05`.

### Recommandations de Polissage (`S4` / `v1.2` — vers standard AA+ `15+/20`)
1. **Calibration fine du Hit/Guard Flash en espace linéaire (`wesnoth_stylized_pbr.gdshader`)** : abaisser la composante plate du Hit Flash (`albedo_mix <= 0.14`, émission plate `<= 0.08`) tout en conservant un liseré Fresnel net, afin que la frame 1 d'impact (`09` panneau 2) ne délave plus les albedos sombres (peau orque, fer forgé, bottes) ; atténuer l'émission intérieure de `guard_flash` sur le visage (`04`).
2. **Enrichissement géométrique des Hit/Block Sparks (`CombatVFXManager.gd`)** : remplacer l'anneau plat, la barre centrale rectangulaire (`09` P2) et les bâtonnets rigides par des éclats losanges effilés directionnels et un cœur HDR gradué.
3. **Prise de hache de Grashnak (`rig_and_animate_fighters.py`)** : ajuster l'offset de `WeaponSlot_R` et la flexion phalangienne de la main droite pour éliminer le léger clipping du manche dans la paume (`grunt_northerner_front.png`, `2H_ACT`).

---

# 🟢 RÉAUDIT RED TEAM QA ANIMATION, RIGGING & GAME FEEL — BUILD STAGE #4 (`v1.1-S4` — HOMOLOGATION)

> **Juge** : `qa-animation-gamefeel` (Pôle 3 — Tribunal Red Team QA, modèle `gemini-4-neon-xhigh`)  
> **Verdict Global (`animation`, Stage #4)** : **PASS — `12.5 / 20`** *(**+0.5 pt** vs Stage #3 `12.0/20`, +7.0 vs Stage #2 `5.5/20`, +7.5 vs Stage #1 `5.0/20` ; seuil Vertical Slice `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critères Limitants** : `skinning_rig` (`12.5 / 20`) & `impact_gamefeel` (`12.5 / 20`) — **4 / 4 axes `>= 12.5 / 20`, 0 régression vs Stage #3**  
> **Statut Sync Cache Godot (`S4-4`)** : **VALIDÉ** — les `.glb` riggés Stage #4 (`char_swordsman_weldyn.glb` `18:09:17`, `char_grunt_northerner.glb` `18:09:52`) ont bien été ré-importés (`18:16:12` / `18:16:19`) avant les 10 captures Vulkan (`18:16:41`–`18:16:46`).

## 12. PREUVES STAGE #4 INSPECTÉES (`28/11/2026 18:09–18:16`)

- In-game Vulkan Stage #4 (10/10, `1920x1080`) : [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png), [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png), [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png), [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png), [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png), [`v1_1_evidence_08_demo_ai_attract_mode.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_08_demo_ai_attract_mode.png), [`v1_1_evidence_09_startup_active_recovery_sequence.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png), [`v1_1_evidence_10_locomotion_walk_cycle.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_10_locomotion_walk_cycle.png)
- Planches poses Blender Stage #4 : [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png)

---

## 13. GRILLE DE NOTATION COMPARATIVE STAGE #1 → STAGE #4 (`v1.1-S4`)

| Axe d'Évaluation | S1 | S2 | S3 | **S4** | Écart S3→S4 | Statut | Synthèse Factuelle Stage #4 (Non-Régression + Gains S4) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `skinning_rig` | 5.0 | 5.5 | 12.0 | **12.5** | +0.5 | **PASS (LIMITANT)** | **Non-régression totale + gains S4-2 validés** : 0 étranglement cheville sur les 16 poses Blender et les 10 captures Vulkan, pied arrière `CROUCH` sain (Grunt P2), **suppression 100 % du clipping d'armure au coude gauche de Grashnak (`06`)**, déformation propre du tabard unifié en V (Konradin P1–P8) et du pagne à rivets + pan cramoisi drapé `Orc_ClanSash` (Grunt P1–P8). Réserves `v1.2` maintenues : léger frôlement du pouce droit de Grashnak sur le manche en A-pose/`2H_ACT` et léger décollement dorsal de la fourrure en torsion extrême (`5M_ACT`). |
| `locomotion_fluidity` | 7.5 | 8.5 | 13.0 | **13.0** | 0.0 | **PASS** | **Non-régression 100 % confirmée sur `v1_1_evidence_10_locomotion_walk_cycle.png`** : cycle `WALK_FWD (x=-730 -> -80) -> WALK_BACK (x=-680)` à caméra strictement fixe, foulées opposées lisibles, ombres de contact collées aux semelles et **0 foot-sliding / 0 flottement**. Appuis également ancrés sur le triptyque `09`. |
| `combat_keyposes` | 8.5 | 9.5 | 13.0 | **13.0** | 0.0 | **PASS** | **Non-régression 100 % confirmée** : 16 poses clés Blender nettes, `GUARD` (`04`), `COUNTER HIT` (`08`), `STARTUP -> ACTIVE -> RECOVERY` (`09`, épée haute hors sol en P3), et gros plan `06` dégagé sans croisement épée/couperet (`±1.20 m`). Mineur `v1.2` : chevauchement occasionnel du long manche de couperet à très courte portée (`09` P1/P3). |
| `impact_gamefeel` | 5.5 | 8.0 | 12.0 | **12.5** | +0.5 | **PASS (LIMITANT)** | **Gains S4-3 vérifiés pixel par pixel** : sur `09` panneau 2 (frame 1 d'impact), le plafonnement linéaire (`albedo_mix <= 0.14`, émission plate `<= 0.08`) **élimine complètement le voile beige** — Grashnak conserve ses volumes sombres sous un liseré Fresnel net ! Sur `04` (`GUARD`, `guard_alpha = 0.16`), le visage de Konradin reste lisible sous le contour bleu acier `#5BA4FF` et le Block Spark. Slash Trail distal discret dégageant visages et hitbox rouge (`03`, `05`, `09`), panneau 3 post-spark propre. Plafonné à `12.5` par la géométrie encore basique (anneaux plats + bâtonnets) des Hit/Block Sparks (`v1.2`). |
| **NOTE FINALE (`min(axes)`)** | **5.0 / 20** | **5.5 / 20** | **12.0 / 20** | **12.5 / 20** | **+0.5** | **PASS `v1.1`** | **Homologation animation & game feel `v1.1` renforcée — 4/4 axes `>= 12.5 / 20`.** |

---

## 14. AXES D'ÉLÉVATION POST-HOMOLOGATION (`v1.2` — VERS STANDARD AA `15+ / 20`)

1. **VFX Hit/Block Sparks (`CombatVFXManager.gd`)** : remplacer les anneaux géométriques plats et bâtonnets rectangulaires (`03`, `04`, `08`, `09` P2) par des éclats losanges effilés directionnels, traînées d'étincelles et distorsion d'impact légère.
2. **Prise d'arme & micro-skinning (`rig_and_animate_fighters.py`)** : peaufiner l'offset de `WeaponSlot_R` et la flexion phalangienne de la main droite de Grashnak (`2H_ACT`) ainsi que le maintien dorsal de `Orc_FurMantle` en torsion `5M_ACT`.
3. **Animation faciale & cloth dynamique (`v1.2`)** : ajouter des micro-expressions d'effort/hitstun et un léger amorti secondaire sur la cape/pan de tabard en jeu.
