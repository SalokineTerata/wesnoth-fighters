# ADR-001 — Arbitrage Souverain Moteur de Jeu, Direction Visuelle LookDev & Architecture FGC 60 Hz

- **Référence** : `ADR-001`
- **Ticket PAG** : `PAG-V11-VEILLE-ENGINE-ADR`
- **Auteur** : `veille-game-engines-tech` (Pôle 1 — Veille & Autorité Technologique Mondiale)
- **Statut** : `ACCEPTED`
- **Version cible** : `v1.1` (`Org-v2.0.0`)
- **Date** : `2026-11-22`
- **Sources internes** : [`docs/INFRA_PREFLIGHT_V1_1.md`](../INFRA_PREFLIGHT_V1_1.md), [`docs/references/legacy_cahier_des_charges_poc.md`](../references/legacy_cahier_des_charges_poc.md)

---

## 1. Résumé Exécutif de la Décision

1. **Moteur de Jeu Souverain** : **Godot Engine `4.7.2+` (Renderer `Forward+` / Backend `Vulkan` prioritaire sur Windows)** avec code cœur en **GDScript typé strict** (évolutif vers C++ `GDExtension` pour le rollback netcode réseau en Époque 1+). Score pondéré : **`18.30 / 20`** devant Unity 6 URP (`15.70 / 20`), Bevy Rust (`14.18 / 20`) et Unreal Engine 5 (`13.43 / 20`, éliminé sur contrainte matérielle).
2. **Direction Visuelle (LookDev)** : **PBR Stylisé Fantasy** (matériaux physiques `Albedo` + `Normal` + `ORM` packée, palette saturée fidèle à *The Battle for Wesnoth*, éclairage 3-points avec **Rim Lighting** Fresnel dédiée, tonemapping **ACES Filmic** et **Glow pré-tonemapping** subtil). Score pondéré : **`18.68 / 20`** contre **`13.85 / 20`** pour le Cel-Shading pur style ArcSys (*Guilty Gear Strive*).
3. **Architecture FGC 60 Hz** : Simulation déterministe à **tickrate fixe `60 Hz`** reposant sur des **entiers fixes** (`1 unité arcade = 1000 sous-unités`) et boîtes AABB custom dans `game/scripts/combat/`, **strictement découplée** du moteur physique Jolt/`CharacterBody3D` et du rendu `Node3D`, avec frame data JSON externalisée et sérialisation d'état complète prête pour le rollback GGPO.

---

## 2. Contexte & Contraintes Matérielles Réelles (`INFRA_PREFLIGHT_V1_1.md`)

Toute décision d'architecture qui ignore la station de travail réelle du studio est rejetée d'office. Les relevés `nvidia-smi` et `Get-PSDrive` du `2026-11-22` imposent des bornes strictes :

| Ressource | Mesure réelle relevée | Risque identifié | Contrainte imposée à l'ADR |
| :--- | :--- | :--- | :--- |
| **GPU** | `NVIDIA GeForce RTX 2060` (`6144 MiB` total, `5955 MiB` libres, driver `591.59`) | Saturation VRAM > `5.5 Go` (paging WDDM / stutter) | Plafond strict **`<= 2.5 Go` VRAM** en match 1v1 (`1080p`), pas de SDFGI/RayTracing |
| **Thermique GPU** | **`82 °C` au repos (`0 %` utilisation)** | *Thermal throttling* immédiat sous charge shader/GI/éditeur continue | Exécution automatisée **100 % headless** (`godot_console.exe --headless`, `blender.exe -b`), budgets GPU légers |
| **Disque `C:\`** | **`10,99 Go` libres** / `218,82 Go` (~`95 %` plein) | Saturation critique système OS / AppData / caches | **Interdiction** de tout SDK/moteur/cache > `500 Mo` sur `C:\` ; workspace et caches lourds sur `D:\` (`352,36 Go` libres) |
| **Runtimes prêts** | `Godot 4.7.2.stable` (headless OK), `Blender 5.2.2 LTS`, `Python 3.12.10`, `FFmpeg 8.1.1` | Export templates Godot absents (`~500 Mo` pack complet) | Zéro installation système lourde requise pour `v1.1` ; template Windows seul sur `D:\` si export binaire exigé |

---

## 3. Arbitrage 1 — Moteur de Jeu 3D Temps Réel

### 3.1 État de l'art 2026 vérifié (`search_web`)
- **Godot `4.6` / `4.7` (juin 2026)** : Le renderer `Forward+` utilise le *clustered shading* moderne sous `Vulkan` (bien que `Direct3D 12` soit devenu le défaut Windows en `4.6` pour contourner des bugs pilotes AMD, **Vulkan reste explicitement sélectionnable** et offre sur NVIDIA Turing un overhead CPU plus bas et une allocation mémoire native `RenderingDevice`). Godot `4.6` a intégré **Glow pré-tonemapping**, SSR Hi-Z réécrit, réflexion octaédrique, **Jolt Physics** par défaut et un solveur IK refondu ; `4.7` ajoute `AreaLight3D`, HDR natif, améliorations d'éditeur d'animation et de layout UI. Le retargeting `SkeletonProfileHumanoid` + `BoneMap` + `RetargetModifier3D` est natif. Côté tests CLI, `godot_console.exe --headless` fonctionne avec **GUT v9.7+** et **GdUnit4 v7.0** (ce dernier supportant désormais les tests `SceneRunner` UI en headless sans serveur d'affichage).
- **Unreal Engine `5.5`–`5.8`** : Référence AAA (*Tekken 8*, *Dragon Ball Sparking! ZERO*). Empreinte disque **`60 Go` à `120+ Go`**. **Lumen + Nanite + Virtual Shadow Maps (VSM)** saturent fréquemment une carte **`6 Go` VRAM** à `1080p`, causant du *texture thrashing* et des chutes de framerate incompatibles avec un jeu de combat 60 Hz verrouillé. Le modèle économique impose `5 %` de royalties brutes au-delà de `$1M USD` (`3,5 %` sur EGS). Le code C++/Blueprints binaires (`.uasset`) ralentit fortement les boucles d'agents IA et la compilation sur un GPU à `82 °C`.
- **Unity 6 (`6.0`–`6.3 LTS`)** : Le *Runtime Fee* a été annulé ; la version *Personal* est gratuite jusqu'à `$200k USD` (splash screen optionnel), mais les licences Pro/Enterprise restent propriétaires (hausse récente de `5 %`, retrait de Havok Physics gratuit en `6.3 LTS`). Le pipeline **URP** (*Render Graph*, *GPU Resident Drawer*) tient dans `6 Go` VRAM (`~2.5–3.8 Go`), mais l'éditeur + modules pèsent **`5` à `15+ Go`** (critique face aux `10,99 Go` de `C:\`), la sérialisation YAML des scènes reste lourde pour des agents headless et exige l'installation d'un écosystème complet (`PDG_APPROVAL_REQUIRED`).
- **Bevy (`0.15`–`0.18` Rust ECS)** : Empreinte VRAM microscopique (`< 1 Go`), double licence `MIT / Apache-2.0`, architecture ECS idéale sur le papier pour les états déterministes. Toutefois, en 2026, Bevy **ne dispose ni d'éditeur de scènes visuel mature** (`bevy_feathers` reste expérimental), **ni de retargeting humanoid/Mixamo natif** (nécessite `bevy_animation_graph` communautaire ou mappage manuel RON), et multiplie le temps de dev par `3` à `5` pour réimplémenter caméras, UI, shaders, particules et inspecteurs (comme constaté dans l'archive `legacy/rust-poc-2d`).

### 3.2 Matrice Multicritère Pondérée (`/20` — Grille `veille-sota-benchmark-matrix`)

| Critère | Poids | Godot `4.7.2+` (`Forward+/Vulkan`) | Unity `6 LTS` (`URP`) | Bevy `0.17–0.18` (`Rust ECS`) | Unreal Engine `5.5–5.7` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Fidélité visuelle & animation AA/AAA** | **35 %** | **17.0** (`5.95`) | **18.0** (`6.30`) | **11.5** (`4.03`) | **19.5** (`6.83`) |
| **2. Compatibilité RTX 2060 6 Go VRAM & Headless CLI** | **25 %** | **19.5** (`4.88`) | **12.5** (`3.13`) | **18.0** (`4.50`) | **4.0** (`1.00`) *(KO)* |
| **3. Rapidité de production en studio agentique** | **15 %** | **18.5** (`2.78`) | **16.0** (`2.40`) | **9.0** (`1.35`) | **11.0** (`1.65`) |
| **4. Licences propres & zéro risque juridique** | **15 %** | **20.0** (`3.00`) | **13.5** (`2.03`) | **20.0** (`3.00`) | **14.0** (`2.10`) |
| **5. Maturité écosystème & pérennité** | **10 %** | **17.0** (`1.70`) | **18.5** (`1.85`) | **13.0** (`1.30`) | **18.5** (`1.85`) |
| **SCORE TOTAL PONDÉRÉ (`/20`)** | **100 %** | **`18.30 / 20`** | **`15.70 / 20`** | **`14.18 / 20`** | **`13.43 / 20`** |

> [!IMPORTANT]
> **Verdict Souverain Moteur** : **Godot `4.7.2+` (`Forward+` / `Vulkan`)** l'emporte avec **`18.30 / 20`**. Unreal Engine 5 est éliminé sur critère matériel bloquant (`4.0/20` en VRAM 6 Go, poids disque `60–120+ Go` vs `10,99 Go` sur `C:\`, surcharge thermique `82 °C`). Bevy est rejeté pour absence de retargeting Mixamo natif et d'outillage éditeur. Unity 6 est second mais pénalisé par son poids disque, son installation non provisionnée et sa licence propriétaire.

---

## 4. Arbitrage 2 — Direction Visuelle LookDev (PBR Stylisé Fantasy vs Cel-Shading Pur)

### 4.1 Mise au point technique sur les références FGC 2026
L'analyse technique des références AAA révèle une distinction souvent mal comprise qu'il convient de corriger factuellement :
- **Pipeline NPR / Cel-Shading Arc System Works (*Guilty Gear Strive*, *Granblue Fantasy Versus: Rising*)** : Ces deux titres (y compris *GBVSR*, bien que sa palette soit plus douce et fantasy) reposent sur un **hacking géométrique intensif côté asset** : édition **manuelle vertex-par-vertex des normales** pour sculpter les ombres anime, détournement du canal **Tangent** du maillage pour stocker une seconde couche de normales dédiée aux contours *Inverted Hull*, UVs carrés personnalisés et animation saccadée (*stepped framing* 15–30 FPS). **Appliquer un shader Cel-Shading pur sur des maillages issus de Mixamo, Sketchfab CC0 ou Hunyuan3D/TRELLIS sans cette retouche manuelle des normales produit immédiatement des ombres triangulaires cassées et des visages illisibles.**
- **Pipeline PBR Stylisé / Semi-Réaliste (*Street Fighter 6* RE Engine, *Tekken 8*, *Soulcalibur VI*)** : Repose sur des matériaux PBR complets (`Albedo`, `Normal`, `Roughness`, `Metallic`, `AO`) avec proportions héroïques, micro-détails d'armure/cuir/tissu, **Rim Lighting** directionnelle ou Fresnel pour détacher le combattant de l'arène, tonemapping cinématographique **ACES** et effets VFX très contrastés, à **60 FPS fluides**.

### 4.2 Matrice LookDev Pondérée (`/20`)

| Critère | Poids | PBR Stylisé Fantasy (`ORM + Rim + 3-Points + ACES`) | Cel-Shading Pur NPR (`Style ArcSys`) | Photoréalisme Brut (`PBR + GI lourde`) |
| :--- | :---: | :---: | :---: | :---: |
| **1. Fidélité visuelle sur pipeline Mixamo / IA-to-3D** | **35 %** | **18.0** (`6.30`) | **11.0** (`3.85`) | **14.0** (`4.90`) |
| **2. Compatibilité RTX 2060 6 Go VRAM & Headless** | **25 %** | **19.0** (`4.75`) | **18.5** (`4.63`) | **9.0** (`2.25`) |
| **3. Rapidité de production en studio agentique** | **15 %** | **18.5** (`2.78`) | **6.5** (`0.98`) | **12.0** (`1.80`) |
| **4. Licences & portabilité assets CC0/PolyHaven** | **15 %** | **20.0** (`3.00`) | **20.0** (`3.00`) | **19.0** (`2.85`) |
| **5. Cohérence DA *The Battle for Wesnoth* & lisibilité FGC** | **10 %** | **18.5** (`1.85`) | **14.0** (`1.40`) | **16.0** (`1.60`) |
| **SCORE TOTAL PONDÉRÉ (`/20`)** | **100 %** | **`18.68 / 20`** | **`13.85 / 20`** | **`13.40 / 20`** |

> [!IMPORTANT]
> **Verdict Souverain LookDev** : **PBR Stylisé Fantasy** (`18.68 / 20`). Il valorise nativement les textures PBR issues du baking Blender High$\rightarrow$Low (`Albedo`, `Normal`, `ORM`), préserve la richesse des matières médiévales *Wesnoth* (acier gravé, cuir bouilli, capes, runes arcaniques) et garantit une lisibilité FGC exemplaire via Rim Lighting et ACES Filmic, sans le coût prohibitif d'édition manuelle de vertex normals.

---

## 5. Spécifications Techniques Prescriptives (Pôles 2 & 3)

### 5.1 Configuration Godot `4.7.2` & Budgets GPU/VRAM (RTX 2060)
- **Paramètres `game/project.godot` imposés** :
  - `rendering/renderer/rendering_method="forward_plus"`
  - `rendering/rendering_device/driver.windows="vulkan"` *(force Vulkan natif au lieu de D3D12 sur RTX 2060 pour optimiser le frame-pacing et minimiser l'overhead CPU ; fallback `--rendering-driver d3d12` conservé en secours).*
  - `physics/common/physics_ticks_per_second=60`
  - `application/run/max_fps=60` *(verrouillé en match pour déterminisme et contrôle thermique).*
- **Budgets stricts d'arène `1v1` (`1080p`, 60 FPS constants)** :
  - **VRAM totale consommée** : **`<= 2.5 Go`** (sur `5.95 Go` libres).
  - **Textures personnages** : max `2048x2048` par combattant, compression `VRAM Compressed (BPTC)`, canaux packés en texture **ORM** unique (`R=AO`, `G=Roughness`, `B=Metallic`).
  - **Textures arène/props** : `1024x1024` à `2048x2048` (sources Poly Haven / AmbientCG CC0).
  - **Éclairage & GI** : **Interdiction de `SDFGI` et `VoxelGI` dynamiques** (surcharge shader + risque thermique `82 °C`). Utiliser un rig **3-Points** (`Key Light` directionnelle avec ombres `PCF Soft 2048x2048`, `Fill Light` douce sans noirs bouchés, `Rim Light` dédiée + terme Fresnel dans le `.gdshader` combattants), complété par `LightmapGI` statique précalculé et `ReflectionProbe` octaédrique.
  - **Post-Processing** : Tonemapping **ACES Filmic** (`exposure = 0.95–1.05`), **Glow pré-tonemapping** modéré réservé exclusivement aux sources émissives (magie, étincelles, flash Counter-Hit — jamais de halo plastique sur la peau).
- **VFX & Lisibilité Combat** :
  - Code couleur obligatoire : **Hit normal** (or/blanc), **Block/Garde** (bleu/bouclier), **Counter-Hit** (rouge écarlate + flash `2f`), **Super** (fond assombri + zoom caméra).
  - **Object Pooling obligatoire** pour projectiles et `GPUParticles3D` (zéro allocation dynamique en cours de round).

### 5.2 Architecture FGC Déterministe `60 Hz` & Retargeting
- **Langage cœur (`v1.1`)** : **GDScript typé strict** (zéro dépendance .NET/C# à installer sur le poste). Les modules de simulation critiques sont isolés pour permettre un portage ultérieur transparent en **C++ `GDExtension`** si le rollback netcode multi-joueurs l'exige.
- **Découplage Logique / Rendu & Anti-Flottants** :
  - **Interdiction d'utiliser Jolt Physics ou `CharacterBody3D.move_and_slide()`** pour le calcul des collisions de combat (`pushbox`, `hitbox`, `hurtbox`, gravité, friction).
  - Toute la simulation vit dans `game/scripts/combat/` en **arithmétique à entiers fixes** (`1 unité arcade = 1000 sous-unités`, bornes et gravité universelle inspirées du cahier des charges PoC), avancée par pas exact de `1 frame = 16.666 ms` (`_physics_process` à `60 Hz`). Le nœud visuel `Node3D` ne fait qu'interpoler/synchroniser sa transformation depuis l'état logique.
- **Frame Data & Règles Compétitives** :
  - Frame data 100 % data-driven dans `game/data/fighters/<id>.json`.
  - **Input Buffer 16 frames** (`236`, `214`, `623`, `[4]6`, `LP+LK`).
  - Exclusion formelle des choppes en `HIT_STUN` / `BLOCK_STUN`, *Tech Break* `8 frames` sur input dédié, sas d'invulnérabilité aux choppes de `5 frames` au *Wakeup* et en sortie de garde.
  - Sérialisation complète (`CombatState.serialize()` / `deserialize()`) dès `v1.1` pour tests de déterminisme CLI et préparation au **Rollback Netcode (GGPO)** (`godot-rollback-netcode`).
- **Pipeline Rigging & Retargeting Blender $\rightarrow$ Godot** :
  - Export `.glb` depuis `Blender 5.2.2 LTS` (`T-Pose` propre, `Apply All Transforms`, `Deform Bones Only`, nettoyage root motion en script headless).
  - Import Godot via **`SkeletonProfileHumanoid`** + **`BoneMap`** + **`RetargetModifier3D`** et pilotage par **`AnimationTree`**.
- **Tests Automatisés Headless (`--headless`)** :
  - Exécution CI via `godot_console.exe --headless` avec **GUT v9.7+** (ou runner GDScript pur dans `game/addons/`, avec option **GdUnit4 v7.0** si tests UI SceneRunner requis sans display server).

---

## 6. Risques, Mitigations & Gouvernance Infra (`Invariant 7`)

| Risque identifié | Impact | Mitigation imposée | Responsable |
| :--- | :--- | :--- | :--- |
| **GPU à `82 °C` au repos** | *Thermal throttling* durant baking ou shaders | Exécution headless stricte (`--headless` / `-b`), `max_fps=60`, pas de SDFGI, surveillance `nvidia-smi` avant captures QA | `ops-infra-provisioning`, `dev-build-integrator` |
| **Saturation `C:\` (`10,99 Go` libres)** | Échec écriture caches/exports | Tout projet, cache Blender/Python et futur template Godot redirigé vers `D:\` (`352,36 Go` libres) | `ops-infra-provisioning`, `dev-build-integrator` |
| **Export templates Godot `4.7.2` absents** | Impossibilité d'exporter un `.exe` autonome | Non bloquant en `v1.1` (exécution via `godot_console.exe` / `godot.exe`). Si export autonome exigé : demander à `ops-infra-provisioning` d'installer uniquement le template Windows (`~60-90 Mo`) stocké sur `D:\` via jonction `APPDATA` | `ops-infra-provisioning` |
| **Dérive de déterminisme flottant** | Désynchronisation rollback futur | Simulation combat **100 % entiers fixes** + RNG déterministe dédié ; tests CLI de relecture identique | `dev-gameplay-combat`, `qa-tech-perf-engine` |
| **Torsions de membres au retargeting Mixamo** | Veto `qa-animation-gamefeel` | Normalisation `T-Pose`, `Apply All Transforms`, profil `SkeletonProfileHumanoid` + validation Blender headless avant import | `dev-rigging-animation`, `veille-3d-assets-animation` |

> [!NOTE]
> **Statut Infra (`Invariant 7`)** : Godot `4.7.2.stable` et Blender `5.2.2 LTS` étant déjà qualifiés en `PHASE_0_PREFLIGHT`, **ADR-001 n'exige aucune installation logicielle système lourde** soumise à `PDG_APPROVAL_REQUIRED`. Les addons GDScript purs (`GUT` / `godot-rollback-netcode`) s'intègrent directement dans `game/addons/` sur `D:\`.

---

## 7. Références Vérifiées (`search_web` 2026)

1. Godot Engine 4.6 & 4.7 Release Notes (`godotengine.org`) — Hi-Z SSR, Pre-tonemapping Glow, Jolt Physics default, revamped IK, `AreaLight3D`, `SkeletonProfileHumanoid` & `RetargetModifier3D`, D3D12 vs Vulkan Windows `RenderingDevice`.
2. GUT (`v9.7+`) & GdUnit4 (`v7.0`) Headless CI Documentation (`github.com` / `readthedocs.io`) — Compatibilité Godot 4.7 et tests headless sans serveur d'affichage.
3. Godot Rollback Netcode Architecture (`dsnopek/godot-rollback-netcode`, `godotengine.org`) — Fixed 60 Hz timestep, sérialisation d'état, RNG déterministe.
4. LookDev FGC Industry Analysis — Arc System Works NPR Pipeline (*Guilty Gear Strive* / *Granblue Fantasy Versus: Rising* vertex normal editing & tangent outline trick) vs Stylized PBR (*Street Fighter 6* RE Engine, *Tekken 8* UE5).
5. Unity 6 Licensing & URP / Unreal Engine 5.5–5.8 Footprint & Royalties (`unity.com`, `unrealengine.com`) / Bevy `0.15–0.18` AnimationGraph (`bevy.org`).
