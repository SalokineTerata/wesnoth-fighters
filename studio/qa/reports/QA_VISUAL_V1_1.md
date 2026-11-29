# 🔴 RAPPORT RED TEAM QA VISUELLE & ARTISTIQUE — `v1.1` (BUILD STAGE 1)

> **Juge** : `qa-visual-art-critic` (Pôle 3 — Assurance Qualité Adversariale, audit multimodal exécuté par sous-agent `self` sous modèle `pro`)  
> **Verdict Global (`visual`)** : **VETO CRITIQUE — `4.5 / 20`** *(Seuil requis `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critère Limitant** : `mesh_topology_fidelity` (`4.5 / 20`)  
> **Référentiels Normatifs** : [`ART_DIRECTION_BIBLE_V1_1.md`](file:///D:/dev/wesnoth-fighters/docs/art/ART_DIRECTION_BIBLE_V1_1.md), [`FGC_AAA_BENCHMARK_V1_1.md`](file:///D:/dev/wesnoth-fighters/docs/adr/FGC_AAA_BENCHMARK_V1_1.md) (`ADR-004`), `ADR-001`, `ADR-002`

---

## 1. PREUVES VISUELLES RÉELLES INSPECTÉES (PIXEL PAR PIXEL)

### Captures In-Game Vulkan (`studio/qa/evidence/`)
- [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png) (Stance neutre, cadrage arène 2.5D, HUD)
- [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png) (Impact Counter-Hit, drain barre de vie)
- [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png) (Capture censée montrer la garde et le Block Spark)
- [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png) (Overlay Entraînement + hitboxes 3D)
- [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png) (Gros plan 3D combattants & matériaux PBR)

### Renders Blender, Textures & Concepts 2D de Référence
- [`swordsman_weldyn_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_front.png), [`swordsman_weldyn_three_quarter.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_three_quarter.png), [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_combat_poses_sheet.png)
- [`grunt_northerner_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_front.png), [`grunt_northerner_three_quarter.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_three_quarter.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_combat_poses_sheet.png)
- [`swordsman_weldyn_BaseColor.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/game_ready_glb/textures/swordsman_weldyn_BaseColor.png), [`swordsman_weldyn_ORM.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/game_ready_glb/textures/swordsman_weldyn_ORM.png), [`grunt_northerner_BaseColor.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/game_ready_glb/textures/grunt_northerner_BaseColor.png), [`grunt_northerner_ORM.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/game_ready_glb/textures/grunt_northerner_ORM.png)
- [`CONCEPT_2D_SWORDSMAN_WELDYN_APOSE.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/concepts/CONCEPT_2D_SWORDSMAN_WELDYN_APOSE.png), [`CONCEPT_2D_GRUNT_NORTHERNER_APOSE.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/concepts/CONCEPT_2D_GRUNT_NORTHERNER_APOSE.png), [`CONCEPT_2D_STAGE_WELDYN_COURTYARD.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/concepts/CONCEPT_2D_STAGE_WELDYN_COURTYARD.png)

---

## 2. GRILLE DE NOTATION ADVERSARIALE (LOI DU FACTEUR LIMITANT)

| Axe d'Évaluation | Note / 20 | Statut | Synthèse Factuelle |
| :--- | :---: | :---: | :--- |
| `silhouette_proportions` | **8.0** | VETO | Cadrage 45 % respecté, mais jambes grêles sur l'orque, bottes révélant des orteils nus moulés, chevalier chauve sans visage crédible, hache bipenne arrondie hors concept. |
| `mesh_topology_fidelity` | **4.5** | **KO CRITIQUE** | **Facteur limitant** : tabard et cape déchirés en éclats triangulaires pointus, pagne éventré, clipping massif plastron/tabard/bras/fourrure, trous sur l'armure, défenses écrasées en pâte blanche. |
| `textures_materials_pbr` | **5.0** | **KO CRITIQUE** | Tous les métaux (`Metallic >= 0.85`) ont cuit en albédo noir (`#1E1E1E`) + Rim Light néon rouge/or saturé : hache rouge/noire uniforme, épée noire/jaune, fourrure en bloc blanc lisse, UV confettis. |
| `lighting_shading_contrast` | **8.5** | VETO | ACES actif, mais halos circulaires blancs très durs des SpotLights au sol, Rim Fresnel fluo orange/jaune qui brûle les bords, arrière-plan Weldyn réduit à un mur brun plat masquant ciel et bannières. |
| `wesnoth_lore_fidelity` | **7.5** | VETO | Concept Arts 2D de grande qualité non honorés en 3D : emblème du Sceptre de Feu oblitéré par le plastron noir, hache-couperet orque transformée en hache bipenne, absence de bannières à l'écran. |
| `visual_polish_coherence` | **5.0** | **KO CRITIQUE** | Rendu commercialement inacceptable face à *Granblue Fantasy Versus: Rising* / *Soulcalibur VI* : aspect bricolé/cassé immédiatement visible dès la première seconde en combat. |
| **NOTE FINALE (`min(axes)`)** | **4.5 / 20** | **VETO CRITIQUE** | **Rejet bloquant — Rebouclage obligatoire Pôle 1 (`veille-3d-assets-animation`).** |

---

## 3. DIAGNOSTIC CHIRURGICAL & PREUVES OBSERVÉES

### 3.1 Sir Konradin d'Elensefar (`swordsman_weldyn`)
1. **Tabard et cape déchirés en combat (`v1_1_evidence_06`, `02`, `03`, `04`)** :
   - Le bas du tabard (`Cloth_TabardApron`) et la cape (`Cloth_ShortCape`) forment des **pointes triangulaires acérées et déchirées** qui traversent les cuisses et jaillissent vers l'avant.
   - Cause racine : découpage brut par prédicat de centre de faces (`extract_shell` dans [`build_fighters_blender.py`](file:///D:/dev/wesnoth-fighters/assets_pipeline/scripts/build_fighters_blender.py#L280-L371)) produisant des bords en escalier, suivi d'un modificateur `SOLIDIFY` + `DECIMATE` (`create_lowpoly_pair`), puis d'un skinning analytique par distance sommet par sommet ([`rig_and_animate_fighters.py`](file:///D:/dev/wesnoth-fighters/assets_pipeline/scripts/rig_and_animate_fighters.py#L271-L346)) qui bascule brutalement les poids entre `Hips`, `LeftUpperLeg` et `RightUpperLeg`.
2. **Clipping du plastron à travers le tabard et disparition du blason (`swordsman_weldyn_front.png`, `v1_1_evidence_06`)** :
   - Sur `swordsman_weldyn_front.png` et `three_quarter.png`, le plastron perce carrément le centre du tabard bleu en une grande tache ovale noire brillante qui **oblitère totalement l'emblème royal du Sceptre de Feu**, avec des coutures crénelées en zigzag tout autour.
3. **Armure des bras, casque et visage (`v1_1_evidence_06`, `swordsman_weldyn_front.png`)** :
   - Dans `v1_1_evidence_06`, le bras droit perce le haut de l'avant-bras/spallière en exposant un creux noir déchiqueté.
   - Le script supprime `mh_hair` ([`build_fighters_blender.py`](file:///D:/dev/wesnoth-fighters/assets_pipeline/scripts/build_fighters_blender.py#L612)) sans modéliser de coiffure : Konradin est chauve avec une coque cabossée percée sur la tempe, un visage cireux uniforme sans ombrage ni iris distincts.
4. **Bottes à orteils nus moulés (`swordsman_weldyn_front.png`, `v1_1_evidence_02`)** :
   - `Leather_Boots` a été extrait directement du maillage `body` (`extract_shell` avec `offset=0.015`, `smooth_iters=6`) : on distingue encore nettement les **cinq orteils nus** moulés au bout des pieds en vue frontale !

### 3.2 Grashnak Brise-Crâne (`grunt_northerner`)
1. **Manteau de fourrure en bloc blanc uniforme & déchirures au cou (`v1_1_evidence_06`, `grunt_northerner_front.png`, `three_quarter.png`)** :
   - Au lieu des mèches sculptées de loup des neiges du Concept Art 2D, `Orc_FurMantle` est une masse lisse blanche (`#D9D6CF` quasi plat) percée d'un trou noir sur le pectoral droit (`grunt_northerner_front.png`) et déchirée en lambeaux sous le menton et le cou en jeu (`v1_1_evidence_06`).
2. **Hache-couperet et armure en noir & rouge néon (`v1_1_evidence_06`, `02`, `03`, `04`)** :
   - Sur les captures in-game, la hache apparaît **entièrement noire au centre et rouge/orange vif lumineux sur tous ses bords** (même phénomène sur ses grèves et son énorme spallière gauche). La géométrie `axe_2handed.fbx` subdivisée ressemble à un gros gourdin/hache bipenne arrondie et non au couperet asymétrique entaillé du Concept Art.
3. **Visage, défenses et yeux artefactés (`v1_1_evidence_06`, `grunt_northerner_front.png`)** :
   - Les défenses (`Orc_Tusks`) forment deux taches/masses blanches collées contre les joues et le nez ; les yeux ressortent en petits anneaux rouge-orange irréguliers.
4. **Avant-bras droit cisaillé, pagne éventré & jambes grêles (`v1_1_evidence_06`, `02`)** :
   - En gros plan `v1_1_evidence_06`, le brassard noir cerné de rouge tranche à travers l'avant-bras vert en créant un trou sombre.
   - Le pagne (`Orc_Loincloth`) se déchire en languettes polygonales autour des hanches, découvrant des cuisses beaucoup trop fines par rapport à la carrure trapue du Concept Art, avec là encore des **orteils moulés visibles** au bout des bottes (`grunt_northerner_front.png`).

### 3.3 Cause Racine Critique du Pipeline Textures / Shaders (Vérifiée dans le Code)
1. **Écrasement de tous les métaux à `#1E1E1E` noir au Baking Cycles** :
   - Dans [`build_fighters_blender.py`](file:///D:/dev/wesnoth-fighters/assets_pipeline/scripts/build_fighters_blender.py#L1091-L1095), le script cuit la `BaseColor` via `run_pass("DIFFUSE", "Diffuse")`. Sous Cycles, un `Principled BSDF` avec `Metallic = 0.85–0.95` possède une composante diffuse quasi nulle (`(1 - Metallic) * BaseColor`), puis `postprocess_and_pack_orm` clamp le résultat à `30/255 = #1E1E1E` (`swordsman_weldyn_BaseColor.png` moyenne `[37.6, 37.6, 40.0]`, `grunt_northerner_BaseColor.png` moyenne `[47.2, 45.8, 40.1]`).
   - Résultat : l'acier `#A8B2BD`, l'or `#D4AF37`, la lame `#C4CCD6` et le fer `#43474D` ont **disparu** et sont devenus noirs !
2. **Rim Light shader sur-saturé en Émission (`EMISSION`)** :
   - [`MainArenaController.gd`](file:///D:/dev/wesnoth-fighters/game/scripts/main/MainArenaController.gd#L41-L44) injecte `FIGHTER_RIM_COLORS` très saturés (`#F2C94C` or et `#FF6B2B` orange-rouge) à `rim_intensity = 0.72` en `EMISSION` dans [`wesnoth_stylized_pbr.gdshader`](file:///D:/dev/wesnoth-fighters/game/shaders/wesnoth_stylized_pbr.gdshader#L50), transformant des armures et armes cuites en noir en objets noirs cernés de néon rouge/jaune — en violation directe de la Bible DA §4.1 (`#DCEBFF` subtil).
3. **Contournement de `ADR-002` (Zéro TRELLIS.2 / Retopologie Quad)** :
   - `build_fighters_blender.py` n'a pas exploité les maillages high-poly `TRELLIS.2` ni une retopologie quad propre : tout l'équipement a été extrait du maillage nu MakeHuman (`extract_shell` + `Solidify` + `DECIMATE`), puis pulvérisé en milliers de micro-îlots UV par `uv.smart_project`.

### 3.4 Arène `stage_weldyn_courtyard` & Éclairage
- Sur `v1_1_evidence_02`, `03`, `04`, l'arrière-plan est dominé par un grand mur brun-beige terne qui bouche le ciel crépusculaire (`CONCEPT_2D_STAGE_WELDYN_COURTYARD.png`) et laisse les bannières royales hors champ.
- Les `SpotLight3D` du rig 3-points ([`ArenaVisualDirector.gd`](file:///D:/dev/wesnoth-fighters/game/scripts/visual/ArenaVisualDirector.gd#L189-L224)) créent deux gros disques lumineux blancs trop contrastés sur le sol sous les combattants, perturbant l'équilibre des valeurs.
- Sur `v1_1_evidence_06`, la grille de la herse en arrière-plan découpe un fond noir/vide artificiel.

---

## 4. PRESCRIPTIONS OBLIGATOIRES POUR LE REBOUCLAGE PÔLE 1 & PÔLE 2

1. **Application stricte de `ADR-002` (`veille-3d-assets-animation`)** : Abandonner l'extraction de coques `extract_shell` + `Solidify` + `DECIMATE` sur MakeHuman `tights`/`skirt` pour l'armure/fourrure/pagne/bottes ; utiliser des maillages propres (sourcing CC0/Mixamo/Kitbashing ou TRELLIS.2 retopologisé en quads continus avec UV propres à coutures anatomiques, sans micro-confettis `smart_project`).
2. **Correction du pipeline de Baking PBR** : Capter la vraie `BaseColor` via shader d'émission temporaire (comme pour le canal `Metallic`), jamais via une passe Cycles `DIFFUSE` sur matériaux métalliques ; restituer les vraies valeurs `#A8B2BD` (acier), `#D4AF37` (or), `#43474D` (fer orque) et `#1E3F7A` (tabard avec blason intact).
3. **Correction du Shader Rim Light & Éclairage Sol** : Revenir à un `rim_color` neutre froid `#DCEBFF` (Bible DA §4.1) à intensité maîtrisée (`~0.25–0.35`) au lieu de `#FF6B2B`/`#F2C94C` à `0.72` ; limiter les SpotLights de rig pour ne pas brûler le dallage en disques blancs.
4. **Refonte cadrage Arène Weldyn** : Ouvrir la silhouette du fond (baisser la hauteur de courtine centrale / révéler le ciel crépusculaire et les bannières bleu/or dans le champ caméra 24°).

---

# 🔴 RÉAUDIT RED TEAM QA VISUELLE & ARTISTIQUE — BUILD STAGE #2 (`v1.1-S2`)

> **Juge** : `qa-visual-art-critic` (Pôle 3 — Tribunal Red Team QA, modèle `gemini-4-neon-xhigh`)  
> **Verdict Global (`visual`, Stage #2)** : **VETO CRITIQUE — `5.5 / 20`** *(+1.0 vs Stage #1 `4.5/20`, seuil `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critère Limitant** : `mesh_topology_fidelity` (`5.5 / 20`)  
> **Ticket Coresponsabilité Veille (Auto-MCP)** : `PAG-VETO-V11-S2-VISUAL`  
> **Alerte P0 Intégration (Devoir de Contradiction)** : **Cache Godot `.godot/imported/` figé au Stage #1 (`17:07–17:13`) !** Aucun des 3 `.glb` Stage #2 (`stage_weldyn_courtyard.glb` `17:53:01`, `char_swordsman_weldyn.glb` `18:13:56`, `char_grunt_northerner.glb` `18:14:30`) n'a été ré-importé dans Godot avant la capture des 9 preuves Vulkan (`18:25`).

## 5. PREUVES VISUELLES STAGE #2 INSPECTÉES PIXEL PAR PIXEL

### Captures In-Game Vulkan Stage #2 (`1920x1080`, `22/11/2026 18:25`)
- [`v1_1_evidence_01_title_and_xbox_select.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_01_title_and_xbox_select.png)
- [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png)
- [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png)
- [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png)
- [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png)
- [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png)
- [`v1_1_evidence_07_controls_xbox_remap.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_07_controls_xbox_remap.png)
- [`v1_1_evidence_08_demo_ai_attract_mode.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_08_demo_ai_attract_mode.png)
- [`v1_1_evidence_09_startup_active_recovery_sequence.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png)

### Renders & Textures Stage #2 Blender vs Textures Cachées Godot Stage #1
- Blender Stage #2 : [`swordsman_weldyn_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_front.png), [`swordsman_weldyn_three_quarter.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_three_quarter.png), [`grunt_northerner_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_front.png), [`grunt_northerner_three_quarter.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_three_quarter.png)
- Planches poses Blender Stage #2 : [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png)
- Textures comparées : [`swordsman_weldyn_BaseColor.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/game_ready_glb/textures/swordsman_weldyn_BaseColor.png) / [`grunt_northerner_BaseColor.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/game_ready_glb/textures/grunt_northerner_BaseColor.png) *(Stage #2 corrigées)* vs [`char_swordsman_weldyn_swordsman_weldyn_BaseColor.png`](file:///D:/dev/wesnoth-fighters/game/assets/characters/char_swordsman_weldyn_swordsman_weldyn_BaseColor.png) / [`char_grunt_northerner_grunt_northerner_BaseColor.png`](file:///D:/dev/wesnoth-fighters/game/assets/characters/char_grunt_northerner_grunt_northerner_BaseColor.png) *(obsolètes Stage #1 `17:07`)*.

---

## 6. GRILLE DE NOTATION COMPARATIVE STAGE #1 vs STAGE #2 (`v1.1-S2`)

| Axe d'Évaluation | Stage #1 | Stage #2 | Écart | Statut | Diagnostic Factuel Stage #2 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `silhouette_proportions` | 8.0 | **7.5** | -0.5 | VETO | Bottes fermées et chevelure/bandeau doré corrigés dans Blender Stage #2, mais in-game toujours en Stage #1 (chevalier chauve, bloc fourrure poitrine) ; même en Blender Stage #2, jambes orques filiformes, hache bipenne arrondie hors concept et **étranglement des chevilles en aiguille** sur les 2 combattants. |
| `mesh_topology_fidelity` | 4.5 | **5.5** | +1.0 | **KO CRITIQUE** | **Facteur limitant** : clipping plastron/blason et trou pectoral fourrure résolus dans Blender Stage #2, mais **jamais importés en jeu** ; et même en Blender Stage #2 persistent des franges crénelées `extract_shell` sur tabard/cape/pagne, un col de fourrure plat en plastique blanc percé au cou, un visage chevalier grossier (sourcils rectangulaires) et des pincements sévères aux chevilles/épaules. |
| `textures_materials_pbr` | 5.0 | **6.0** | +1.0 | **KO CRITIQUE** | Le baking Cycles Stage #2 (`assets_pipeline/`) a bien restauré l'acier `#A8B2BD`, l'or `#D4AF37`, le blason et le fer `#43474D` ; **CEPENDANT**, en jeu (`02`, `03`, `04`, `06`, `09`) toutes les armures/armes sont encore **noires** car `game/.godot/imported/` sert toujours les textures Stage #1 (`17:07`). Atlas UV encore chargé de micro-îlots périphériques ; fourrure sans texture de poils. |
| `lighting_shading_contrast` | 8.5 | **9.5** | +1.0 | VETO | **Vrais progrès in-game** : disparition totale du Rim néon rouge/jaune (remplacé par `#DCEEFF` discret `rim_intensity=0.28`, `rim_power=3.8`) et disparition des disques blancs brûlés des SpotLights au sol. **Bloqueurs** : Hit Flash (`08`, `09`) transformant Grashnak + sa hache en fantôme blanc opaque saturé, Guard Flash bleu trop uniforme (`04`), mur brun Stage #1 bouchant encore le ciel crépusculaire. |
| `wesnoth_lore_fidelity` | 7.5 | **7.5** | 0.0 | VETO | Blason Sceptre de Feu et peintures de guerre orques restaurés dans Blender Stage #2, mais **invisibles in-game** (cache Stage #1) ; **0 bannière royale, 0 brasero et 0 ciel crépusculaire** visibles sur `02`–`09` ; hache-couperet orque toujours absente (hache bipenne symétrique). |
| `visual_polish_coherence` | 5.0 | **6.0** | +1.0 | **KO CRITIQUE** | Amélioration de l'éclairage sol/rim et apparition des sparks, mais rendu in-game toujours commercialement inacceptable : modèles/arène Stage #1 noirs et déchirés, gros plan `06` en collision d'armes devant un vide noir, slash trail en triangle bleu plat (`03`), hit flash fantôme blanc (`08`/`09`). |
| **NOTE FINALE (`min(axes)`)** | **4.5 / 20** | **5.5 / 20** | **+1.0** | **VETO CRITIQUE** | **Rejet bloquant — Cache Godot P0 + défauts Blender Stage #2 persistants.** |

---

## 7. DIAGNOSTIC FORENSIQUE STAGE #2 (RECTIFICATION DES CAUSES RACINES)

### 7.1 Cause Racine P0 Démontrée sur Preuves : Cache Godot `.godot/imported/` Non Régénéré
Contrairement à l'hypothèse initiale accusant une formule `(1.0 - metallic * 0.85)` dans [`wesnoth_stylized_pbr.gdshader`](file:///D:/dev/wesnoth-fighters/game/shaders/wesnoth_stylized_pbr.gdshader#L34-L84) *(formule absente du shader, vérifié lignes 1–84)* :
1. Les `.glb` Stage #2 ont bien été écrits dans `game/assets/` à **`17:53:01`** (`stage_weldyn_courtyard.glb`), **`18:13:56`** (`char_swordsman_weldyn.glb`) et **`18:14:30`** (`char_grunt_northerner.glb`).
2. **Mais l'intégrateur n'a jamais exécuté `Godot --headless --path game --import` avant la capture Vulkan (`18:25`)**. En conséquence, tous les `.import`, `.scn` et `.ctex` dans `game/.godot/imported/` ainsi que les `char_*_BaseColor.png` extraits sont restés figés au **Stage #1 (`17:07:27` – `17:13:13`)**.
3. **Effet visuel vérifié sur `02`, `03`, `04`, `06`, `08`, `09`** :
   - **Armures et armes noires** : Godot charge les vieilles textures Stage #1 (`17:07`) cuites en `#1E1E1E`, et non les nouvelles textures acier/or/fer de `assets_pipeline/game_ready_glb/textures/`.
   - **Personnages Stage #1 en jeu** : Konradin est toujours chauve sans couronne dorée ni blason ; Grashnak porte toujours l'énorme bloc blanc de fourrure percé sur le torse.
   - **Arène Stage #1 en jeu** : Aucune bannière royale (`x = ±2.65 m`), aucun brasero et aucune percée de ciel crépusculaire ne sont visibles ; le grand mur brun plein Stage #1 (`17:08`) obstrue toujours 100 % du fond.

### 7.2 Défauts Visuels Restants sur les Vrais Assets Stage #2 (Blender) & Shaders/VFX Godot
Même après un `--import` Godot, les défauts suivants empêcheraient encore d'atteindre `12.0 / 20` :
1. **Topologie & Silhouette Stage #2 (`build_fighters_blender.py` + `rig_and_animate_fighters.py`)** :
   - **Chevilles étranglées en aiguille** sur les 8 poses des deux combattants (`swordsman_weldyn_combat_poses_sheet.png`, `grunt_northerner_combat_poses_sheet.png`).
   - **Franges crénelées `extract_shell`** encore visibles au bas du tabard/cape de Konradin et trous/lambeaux dans le pagne de Grashnak dès l'idle.
   - **Fourrure de Grashnak** (`grunt_northerner_front.png`) : col lisse blanc plat façon plastique avec un point/trou noir au centre du cou ; jambes toujours beaucoup trop grêles pour un Heavy Brawler ; hache toujours bipenne symétrique et non couperet asymétrique entaillé.
   - **Visage de Konradin** (`swordsman_weldyn_front.png`) : sourcils en blocs rectangulaires épais, traits peu sculptés, épée traversant la cuisse droite en A-pose.
2. **Calibration Shaders & VFX Godot (Vérification Post-Import)** :
   - **Hit Flash (`wesnoth_stylized_pbr.gdshader` L71–74)** : `mix(base_albedo, hit_flash_color, 0.72)` + `emission += 1.15` sature complètement Grashnak et sa hache en silhouette blanche opaque (`08`, `09` panneau 2). Plafonner le flash (`albedo_mix <= 0.35`, `emission <= 0.45`, biais Fresnel) pour préserver les volumes.
   - **PBR Métallique sous Ciel Crépusculaire** : Une fois les GLB Stage #2 importés, vérifier le rendu des métaux (`metallic >= 0.85`) sous le ciel sombre `#2D394B/#6D5B57` (`ambient_light_energy = 0.35`) : ajouter une `ReflectionProbe` ou calibrer `metallic_scale` (`0.70–0.80`) + `roughness` si l'acier ressort trop sombre dans Forward+.
   - **Cadrage Gros Plan `06`** : Espacer les combattants (ex. `pos_x = ±900`, cam closer sur buste/visage) pour éviter l'enchevêtrement des armes au centre et montrer clairement visages, blason et matériaux PBR.

---

## 8. PRESCRIPTIONS IMPÉRATIVES POUR BUILD STAGE #3 (`v1.1-S3`)

1. **Verrou Intégration Godot (Obligatoire dans le workflow `dev-build-integrator`)** : Exécuter systématiquement `Godot --headless --path game --import` après chaque copie de `.glb` dans `game/assets/` et vérifier par horodatage que `.godot/imported/*.scn` est postérieur aux `.glb` sources.
2. **Refonte Topologie Vêtements, Chevilles & Silhouette Orc (Pôle 1 `ADR-002` + Pôle 2)** :
   - Corriger l'étranglement des chevilles en aiguille (skinning/rigging) et les trous/franges de tabard, cape et pagne (remplacer les coques `extract_shell` découpées à bords en escalier par des panneaux propres à bords droits/ourlets continus).
   - Épaissir la musculature des cuisses/mollets de Grashnak, sculpter/texturer des mèches sur le col de fourrure (supprimer le trou central) et remplacer la hache bipenne par un couperet orque conforme au Concept Art.
   - Affiner le visage/sourcils de Sir Konradin et corriger la prise d'arme en A-pose.
3. **Polissage Shader/VFX & Cadrage `06`** : Adoucir `hit_flash_intensity` (plus de fantôme blanc opaque), remplacer le ruban bleu en triangle plat par un arc effilé courbé, enrichir les Hit/Block sparks et corriger le cadrage de `v1_1_evidence_06`.

---

# 🟠 RÉAUDIT RED TEAM QA VISUELLE & ARTISTIQUE — BUILD STAGE #3 (`v1.1-S3`)

> **Juge** : `qa-visual-art-critic` (Pôle 3 — Tribunal Red Team QA, modèle `gemini-4-neon-xhigh`)  
> **Verdict Global (`visual`, Stage #3)** : **VETO — `9.5 / 20`** *(**+4.0 pts** vs Stage #2 `5.5/20`, +5.0 vs Stage #1 `4.5/20` ; seuil `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critère Limitant** : `wesnoth_lore_fidelity` (`9.5 / 20`) — suivi de `mesh_topology_fidelity` (`10.0 / 20`) et `visual_polish_coherence` (`10.5 / 20`)  
> **Ticket Coresponsabilité Veille (Auto-MCP)** : `PAG-VETO-V11-S3-VISUAL`  
> **Progrès Majeur Validé (`S3-1`)** : La synchronisation du cache Godot (`--import`) est **100 % effective** (`28/11/2026 17:36:45–17:37:07` postérieurs aux `.glb`). Les vrais personnages Stage #3 (armure acier/or/blason de Konradin, fin des bords crénelés, bottes fermées, chevilles saines) et le décor ouvert de Weldyn (balustrade, braseros, herse, ciel crépusculaire) sont **enfin visibles in-game** !  
> **Découverte Forensique P0 (Devoir de Contradiction)** : **0 / 4 bannières royales de Weldyn ne sont visibles en jeu (`02`–`10`)** : seuls les 4 mâts en T métalliques nus apparaissent à l'écran ! Cause racine prouvée dans le `.glb` et le shader : `Plan1_Royal_Banners` possède des normales orientées vers `-Z` `(0.0, 0.025, -0.999)` (opposées à la caméra) en s'appuyant sur `doubleSided: true`, mais [`MainArenaController.gd`](file:///D:/dev/wesnoth-fighters/game/scripts/main/MainArenaController.gd#L442-L465) écrase ce matériau avec [`wesnoth_stage_pbr.gdshader`](file:///D:/dev/wesnoth-fighters/game/shaders/wesnoth_stage_pbr.gdshader#L2) qui impose **`cull_back`** — rendant les 4 bannières **100 % invisibles par backface culling** !

## 9. PREUVES VISUELLES STAGE #3 INSPECTÉES PIXEL PAR PIXEL (`28/11/2026 17:38`)

### Captures In-Game Vulkan Stage #3 (`1920x1080`, 10/10 inspectées)
- [`v1_1_evidence_01_title_and_xbox_select.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_01_title_and_xbox_select.png)
- [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png)
- [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png)
- [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png)
- [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png)
- [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png)
- [`v1_1_evidence_07_controls_xbox_remap.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_07_controls_xbox_remap.png)
- [`v1_1_evidence_08_demo_ai_attract_mode.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_08_demo_ai_attract_mode.png)
- [`v1_1_evidence_09_startup_active_recovery_sequence.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png)
- [`v1_1_evidence_10_locomotion_walk_cycle.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_10_locomotion_walk_cycle.png)

### Renders & Planches Blender Stage #3 (`28/11/2026 17:33–17:38`)
- Turnarounds & Face : [`swordsman_weldyn_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_front.png), [`swordsman_weldyn_turnaround_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_turnaround_sheet.png), [`grunt_northerner_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_front.png), [`grunt_northerner_turnaround_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_turnaround_sheet.png)
- Planches poses riggées : [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png)

---

## 10. GRILLE DE NOTATION COMPARATIVE STAGE #1 vs STAGE #2 vs STAGE #3 (`v1.1-S3`)

| Axe d'Évaluation | Stage #1 | Stage #2 | Stage #3 | Écart S2→S3 | Statut | Synthèse Factuelle Stage #3 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `silhouette_proportions` | 8.0 | 7.5 | **11.5** | +4.0 | VETO | **Gros progrès** : cadrage 45 % optimal (`02`), silhouettes Chevalier vs Orque bien différenciées, bottes fermées, 0 étranglement de chevilles, jambes orques épaissies. Retenu juste sous `12.0` par : bavoir plat de fourrure (pas de carrure de manteau de loup), hache encore massive/arrondie à éperon dorsal, casque bulbeux de Konradin et léger croisement d'armes au centre sur `06`. |
| `mesh_topology_fidelity` | 4.5 | 5.5 | **10.0** | +4.5 | VETO | **Sortie du KO Critique** : bords crénelés `extract_shell` sur tabard/cape/pagne, déchirures triangulaires et clipping plastron/blason **éliminés**. **Bloqueurs restants** : brèche/clipping d'armure ouverte au coude/biceps gauche de Grashnak très visible en `06` ; `Orc_FurMantle` en plaque rectangulaire blanche lisse avec fente noire sous le bord (`grunt_northerner_front.png`) + micro-trous noirs au cou ; bas de tabard chevalier fendu en short bilobé à 2 pastilles or ; flammes des braseros en pyramides géométriques facettées ; bannières cullées. |
| `textures_materials_pbr` | 5.0 | 6.0 | **11.5** | +5.5 | VETO | **Saut majeur en jeu** : acier argenté (`#A8B2BD`), couronne/blason dorés, bleu royal, fer forgé spéculaire et pierre calcaire Weldyn enfin rendus en jeu (`02`, `06`) ! Retenu juste sous `12.0` par : **bavures brunes de cuisson sur le bas des grèves argentées de Konradin** (`02`, `03`, `08`, `09`), fourrure en plâtre lisse sans grain de poils, pagne brun uniforme avec ovale rouge plat et peau cireuse du visage de Konradin. |
| `lighting_shading_contrast` | 8.5 | 9.5 | **11.5** | +2.0 | VETO | **Très bon Value Blocking** entre la cour crépusculaire désaturée et les deux combattants (`02`), ACES/ombres/rim `#DCEEFF` propres. Retenu juste sous `12.0` par : **voile blanc-crème encore trop marqué sur Grashnak à la frame 1 d'impact** (`09` panneau 2, dû au `mix` 0.30 en espace linéaire + émission plate `0.35 * 0.30`), teinte bleue uniforme de `GUARD` qui surexpose le visage de Konradin (`04`), et cônes de flammes non dégradés. |
| `wesnoth_lore_fidelity` | 7.5 | 7.5 | **9.5** | +2.0 | **VETO (LIMITANT)** | **Facteur limitant** : ciel crépusculaire, herse, créneaux, braseros, blason Sceptre de Feu et peintures orques enfin présents, **MAIS 0 / 4 bannières royales de Weldyn ne s'affichent en jeu (`02`–`10`)** : les 4 mâts en T noirs restent totalement nus et vides (bug `cull_back`). Couperet orque et manteau de fourrure encore éloignés du Concept Art 2D. |
| `visual_polish_coherence` | 5.0 | 6.0 | **10.5** | +4.5 | VETO | Ensemble désormais cohérent et lisible à distance de jeu (`02`), mais 5 défauts immédiatement visibles bloquent encore le seuil Vertical Slice `12.0/20` : 4 mâts de bannières vides, flammes pyramides origami, gros plan `06` de Grashnak (bavoir blanc + trou d'armure coude + armes qui se croisent), bavure bottes/grèves de Konradin et flash pâle frame 1 (`09` P2). |
| **NOTE FINALE (`min(axes)`)** | **4.5 / 20** | **5.5 / 20** | **9.5 / 20** | **+4.0** | **VETO** | **Progression très nette (+4.0 pts), dernier domaine bloquant (Tech `20/20`, Gameplay `14.0`, Audio/UX `12.5`, Animation `12.0` tous PASS).** |

---

## 11. DIAGNOSTIC CHIRURGICAL STAGE #3 (PREUVES VÉRIFIÉES)

1. **Bug P0 des 4 Bannières Royales Invisibles (`02`–`10`)** :
   - Vérifié dans `game/assets/stages/stage_weldyn_courtyard.glb` : le mesh `Plan1_Royal_Banners` (`468` sommets, `2 304` indices, `Y ∈ [1.15, 3.25]`, `Z ∈ [-6.29, -6.15]`, matériau `Mat_Weldyn_Royal_Banner` avec `doubleSided: true`) est bien présent, **mais ses normales pointent à `(0.0, 0.025, -0.999)`** (vers le fond de la citadelle, dos à la caméra !).
   - Dans [`MainArenaController.gd`](file:///D:/dev/wesnoth-fighters/game/scripts/main/MainArenaController.gd#L442-L465), `_apply_stage_shader()` remplace systématiquement ce matériau par [`wesnoth_stage_pbr.gdshader`](file:///D:/dev/wesnoth-fighters/game/shaders/wesnoth_stage_pbr.gdshader#L2) qui déclare **`cull_back`**. Godot élimine donc 100 % des triangles des 4 bannières !
2. **Gros Plan `06` & Fidélité Grashnak (`grunt_northerner_front.png`, `06`)** :
   - **Armure coude gauche (`06`)** : rupture/entaille sombre béante entre l'épaulière et le brassard gauches laissant voir un découpage anguleux de la coque d'armure.
   - **Fourrure (`Orc_FurMantle`)** : panneau rectangulaire lisse beige-blanc posé à plat sur le haut des pectoraux avec un interstice noir sous le bord inférieur (`grunt_northerner_front.png`) et sans aucun relief de mèches de loup.
   - **Pagne & Visage** : pagne marron lisse avec une tache rouge ovale plaquée sans sangles ni rivets ; yeux en petits points rouge-orange saillants ; 2 micro-triangles noirs sous la mâchoire (`grunt_northerner_front.png`).
   - **Arme & Cadrage `06`** : la tête de l'arme reste massive avec un éperon arrière saillant et croise encore la pointe de l'épée de Konradin au centre de `06` (`pos_x = ±950` insuffisant).
3. **Finitions Sir Konradin (`swordsman_weldyn_front.png`, `02`, `06`, `08`, `09`)** :
   - Bavures brunes remontant sur le bas des grèves métalliques argentées (chevauchement UV/cage de cuisson entre `Leather_Boots` et les grèves).
   - Bas de tabard fendu en deux lobes arrondis avec deux pastilles dorées au lieu d'un pan central pointu en V fidèle au Concept Art.
   - Visage pâle/cireux manquant de contraste sur les paupières/iris et casque à coques d'oreilles un peu bulbeuses.
4. **Flammes des Braseros (`02`–`06`) & Flashs Linéaires (`04`, `09` P2)** :
   - Les flammes (`Plan1_Brazier_Flames`) apparaissent comme des grappes de pyramides/cônes rigides jaune pâle à arêtes vives.
   - Sur `09` panneau 2, `hit_flash_alpha = 0.30` en espace linéaire + émission plate `0.35 * flash_alpha` continue de délaver Grashnak (jusqu'aux bottes brunes) en beige clair sur la frame 1 ; sur `04`, `guard_flash_intensity` lave le visage de Konradin en bleu lumineux.

---

## 12. PRESCRIPTIONS CHIRURGICALES POUR BUILD STAGE #4 (`v1.1-S4` — CIBLE `>= 12.0 / 20` HOMOLOGATION)

Seuls **4 correctifs ciblés** séparent désormais le studio de l'homologation complète de `v1.1` :
1. **Rendre visibles les 4 Bannières Royales de Weldyn (Priorité P0)** : inverser le sens des faces de `Plan1_Royal_Banners` dans [`build_stage_weldyn_courtyard.py`](file:///D:/dev/wesnoth-fighters/assets_pipeline/scripts/build_stage_weldyn_courtyard.py#L556) (normales vers `+Z` caméra) **ET** utiliser `cull_disabled` (ou préserver `cull_mode` double face) dans `MainArenaController.gd` / `wesnoth_stage_pbr.gdshader` pour les surfaces `double_sided`, puis ré-exécuter `--import`.
2. **Remplacer les flammes pyramides des braseros** : affiner les géométries de flammes avec courbure organique + dégradé émissif rouge-orange base $\rightarrow$ or pointe (ou billboards/particules GPUParticles3D doux).
3. **Polissage Grashnak & Konradin (`build_fighters_blender.py`)** :
   - Grashnak : fermer la brèche d'armure du coude gauche, sculpter/texturer des touffes de fourrure recouvrant les épaules/trapèzes sans fente noire pectorale, enrichir le pagne (ceinturon/plaques/clous) et affiner le couperet asymétrique sans éperon massif ; corriger les 2 micro-trous du cou.
   - Konradin : supprimer la bavure brune sur le bas des grèves argentées, unifier le pan avant du tabard en pointe royale V, et rehausser le contraste des yeux/visage.
4. **Cadrage `06` & Flashs linéaires (`capture_qa_evidence.gd` + `wesnoth_stylized_pbr.gdshader`)** :
   - Espacer `06` à `pos_x = -1200 / +1200` (0 croisement d'armes au centre).
   - Réduire la composante plate du Hit Flash (`albedo_mix <= 0.14`, émission plate `<= 0.08`, conserver le contour Fresnel) et plafonner `guard_flash` sur le visage (`04`).

---

# 🟢 RÉAUDIT RED TEAM QA VISUELLE & ARTISTIQUE — BUILD STAGE #4 (`v1.1-S4` — HOMOLOGATION)

> **Juge** : `qa-visual-art-critic` (Pôle 3 — Tribunal Red Team QA, modèle `gemini-4-neon-xhigh`)  
> **Verdict Global (`visual`, Stage #4)** : **PASS — `12.0 / 20`** *(**+2.5 pts** vs Stage #3 `9.5/20`, +6.5 vs Stage #2 `5.5/20`, +7.5 vs Stage #1 `4.5/20` ; seuil Vertical Slice `ADR-004` : `>= 12.0 / 20`, Loi du Facteur Limitant `min(axes)`)*  
> **Critères Limitants** : `mesh_topology_fidelity` (`12.0 / 20`) & `visual_polish_coherence` (`12.0 / 20`) — **6 / 6 axes `>= 12.0 / 20`**  
> **Statut Sync Cache Godot (`S4-4`)** : **VALIDÉ** — les 3 `.glb` Stage #4 (`stage_weldyn_courtyard.glb` `18:01:17`, `char_swordsman_weldyn.glb` `18:09:17`, `char_grunt_northerner.glb` `18:09:52`) ont tous été ré-importés dans `game/.godot/imported/*.scn` (`18:16:05`–`18:16:19`) et `.ctex` (`18:15:50`–`18:16:19`) **avant** la capture des 10 preuves Vulkan (`18:16:41`–`18:16:46`).

## 13. PREUVES VISUELLES STAGE #4 INSPECTÉES PIXEL PAR PIXEL (`28/11/2026 18:06–18:16`)

### Captures In-Game Vulkan Stage #4 (`1920x1080`, 10/10 inspectées)
- [`v1_1_evidence_01_title_and_xbox_select.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_01_title_and_xbox_select.png)
- [`v1_1_evidence_02_neutral_stance_arena.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_02_neutral_stance_arena.png)
- [`v1_1_evidence_03_attack_hit_spark_hud_drain.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_03_attack_hit_spark_hud_drain.png)
- [`v1_1_evidence_04_guard_block_spark.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_04_guard_block_spark.png)
- [`v1_1_evidence_05_training_framedata_xbox_overlay.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_05_training_framedata_xbox_overlay.png)
- [`v1_1_evidence_06_closeup_3d_fighters_pbr.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_06_closeup_3d_fighters_pbr.png)
- [`v1_1_evidence_07_controls_xbox_remap.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_07_controls_xbox_remap.png)
- [`v1_1_evidence_08_demo_ai_attract_mode.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_08_demo_ai_attract_mode.png)
- [`v1_1_evidence_09_startup_active_recovery_sequence.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_09_startup_active_recovery_sequence.png)
- [`v1_1_evidence_10_locomotion_walk_cycle.png`](file:///D:/dev/wesnoth-fighters/studio/qa/evidence/v1_1_evidence_10_locomotion_walk_cycle.png)

### Renders & Planches Blender Stage #4 (`28/11/2026 18:06–18:10`)
- Vues frontales high-poly : [`swordsman_weldyn_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/swordsman_weldyn_front.png), [`grunt_northerner_front.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/sculpted_highpoly/renders/grunt_northerner_front.png)
- Planches poses riggées : [`swordsman_weldyn_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/swordsman_weldyn_combat_poses_sheet.png), [`grunt_northerner_combat_poses_sheet.png`](file:///D:/dev/wesnoth-fighters/assets_pipeline/rigged_characters/renders/grunt_northerner_combat_poses_sheet.png)

---

## 14. GRILLE DE NOTATION COMPARATIVE STAGE #1 → STAGE #4 (`v1.1-S4`)

| Axe d'Évaluation | S1 | S2 | S3 | **S4** | Écart S3→S4 | Statut | Synthèse Factuelle Stage #4 (Zéro Complaisance) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `silhouette_proportions` | 8.0 | 7.5 | 11.5 | **12.5** | +1.0 | **PASS** | Cadrage 45 % optimal (`02`), **0 croisement épée/couperet en `06`** (`±1.20 m`), **couperet orque asymétrique** à échine dorsale plate (0 éperon), tabard de Konradin en pointe V continue, coques d'oreilles affinées, manteau de fourrure à ourlet organique en touffes. Réserve `v1.2` : tête orque encore un peu lisse/menue vs carrure. |
| `mesh_topology_fidelity` | 4.5 | 5.5 | 10.0 | **12.0** | +2.0 | **PASS (LIMITANT)** | **Brèche/clipping coude gauche Grashnak 100 % éliminé (`06`)**, **4/4 bannières royales visibles** (normales `+Z` + `cull_disabled`), **0 pyramide facettée sur les flammes** (langues courbes S lissées), tabard unifié en V, pagne multi-couches à rivets + pan drapé plissé `Orc_ClanSash`, fourrure sculptée sans fente pectorale en jeu (`06`). Réserves `v1.2` : micro-trou vertical central sur `Orc_FurMantle` visible en vue frontale Blender (`grunt_northerner_front.png`, imperceptible en combat), léger crénelage interne du galon or (`swordsman_weldyn_front.png`) et frôlement du pouce sur le manche en A-pose. |
| `textures_materials_pbr` | 5.0 | 6.0 | 11.5 | **12.5** | +1.0 | **PASS** | **0 bavure brune sur les grèves argentées de Konradin** (`02`, `03`, `06`, `08`, `09`, `swordsman_weldyn_front.png` : coupure métal/cuir nette aux chevilles), `Orc_FurMantle` recalibré en fourrure gris-loup striée (`#9B958A -> #5E584F`), ceinturon/rivets/sash cramoisi bien différenciés, teint humain réchauffé + yeux/sourcils/lèvres lisibles sur Konradin (`06`, front), héraldique Sceptre de Feu très nette sur les 4 bannières. Réserve `v1.2` : micro-détail facial et patine du dallage à pousser vers le standard AA. |
| `lighting_shading_contrast` | 8.5 | 9.5 | 11.5 | **13.0** | +1.5 | **PASS** | **Hit Flash frame 1 (`09` P2) totalement maîtrisé** (`albedo_mix <= 0.14`, émission plate `<= 0.08`) : Grashnak garde l'intégralité de ses volumes sombres (peau olive, fer forgé, bottes brunes) sans aucun voile beige ! **Guard Flash (`04`) assaini** (`guard_alpha = 0.16`) : le visage de Konradin reste lisible sous le contour Fresnel `#5BA4FF` (légère teinte froide résiduelle acceptable). Value Blocking remarquable entre combattants et cour crépusculaire (`02`, `06`). |
| `wesnoth_lore_fidelity` | 7.5 | 7.5 | 9.5 | **13.0** | +3.5 | **PASS** | **Résolution complète du bloqueur P0 Stage #3** : les **4 / 4 Bannières Royales Bleu/Or de Weldyn au Sceptre de Feu** trônent fièrement en arrière-plan sur `02`–`10` (et encadrent le duel en `06`). Cour de Weldyn (créneaux, herse, balustrade, braseros organiques, bannières, ciel crépusculaire), Épéiste de Weldyn (tabard V + Sceptre + couronne) et Guerrier Orque (couperet asymétrique entaillé + fourrure loup + peintures de guerre + pan cramoisi) pleinement fidèles à la Bible DA. |
| `visual_polish_coherence` | 5.0 | 6.0 | 10.5 | **12.0** | +1.5 | **PASS (LIMITANT)** | Les 5 défauts immédiatement choquants du Stage #3 sont résolus ; le rendu in-game (`02`, `06`) est désormais propre, cohérent, lisible et commercialement présentable pour un Vertical Slice `v1.1`. Plafonné honnêtement à `12.0` (et non `14+`) par des Hit/Block Sparks encore composés d'anneaux plats/bâtonnets simples (`03`, `04`, `08`, `09` P2), un rendu facial encore sobre en très gros plan et les finitions Blender mineures listées pour `v1.2`. |
| **NOTE FINALE (`min(axes)`)** | **4.5 / 20** | **5.5 / 20** | **9.5 / 20** | **12.0 / 20** | **+2.5** | **PASS `v1.1`** | **Homologation visuelle `v1.1` validée sans complaisance — 6/6 axes `>= 12.0 / 20`.** |

---

## 15. VÉRIFICATION POINT PAR POINT DES 4 VERROUS `ADR-002 §10`

| Verrou `ADR-002 §10` | Constat Factuel sur Preuves Stage #4 | Statut |
| :--- | :--- | :---: |
| **S4-1 — Bannières & Braseros** | **4 / 4 bannières royales Bleu/Or** avec Sceptre de Feu à l'endroit visibles et nettes sur `02`–`10` (et visibles derrière l'overlay `01`) ; flammes en bouquets organiques courbés en S sans aucune pyramide facettée. | **VALIDÉ** |
| **S4-2 — Polissage Combattants** | **Grashnak** : 0 clipping coude gauche (`06`), fourrure sculptée gris-loup sans plaque blanche ni fente noire pectorale en jeu (`06`), pagne à rivets + pan cramoisi drapé plissé, couperet asymétrique sans éperon dorsal ; **Konradin** : 0 bavure brune sur grèves argentées (`02`–`09`), tabard unifié en pointe V sans fente centrale, visage plus chaud et yeux/sourcils lisibles (`06`, front). | **VALIDÉ** |
| **S4-3 — Cadrage `06` & Flashs** | `06` espacé à `±1.20 m` avec **0 croisement épée/couperet** et mise en valeur complète des PBR + bannières ; `wesnoth_stylized_pbr.gdshader` vérifié (`albedo_mix <= 0.14`, émission plate `<= 0.08`) confirmé visuellement sur `09` P2 (0 voile beige) et `04` (visage lisible). | **VALIDÉ** |
| **S4-4 — Sync Cache Godot** | `stage_weldyn_courtyard.glb` (`18:01:17`) `<=` `.scn` (`18:16:05`), `char_swordsman_weldyn.glb` (`18:09:17`) `<=` `.scn` (`18:16:12`), `char_grunt_northerner.glb` (`18:09:52`) `<=` `.scn` (`18:16:19`), 10/10 captures Vulkan `1920x1080` postérieures (`18:16:41`–`18:16:46`). | **VALIDÉ** |

---

## 16. BACKLOG DE POLISSAGE VISUEL POUR `v1.2` (VERS STANDARD AA `15+ / 20`)

1. **VFX Sparks & Flammes (`CombatVFXManager.gd`, `prepare_weldyn_pbr_textures.py`)** : remplacer les anneaux plats/bâtonnets des Hit/Block Sparks par des éclats losanges effilés + cœur HDR dynamique ; approfondir le cœur rouge-orangé `#FF5500` des flammes de braseros et ajouter un léger scintillement animé.
2. **Micro-finitions Maillages Combattants (`build_fighters_blender.py`)** : boucher le micro-interstice vertical central de `Orc_FurMantle` visible en vue frontale A-pose (`grunt_northerner_front.png`), lisser la bordure supérieure du galon `Cloth_TabardGoldHem` (`swordsman_weldyn_front.png`) et augmenter le relief normal-map des visages / défenses orques.
3. **Direction Atmosphérique `v1.2`** : enrichir les variations de patine sur le dallage calcaire et les piliers de Weldyn + particules légères de braises/poussière en arrière-plan.
