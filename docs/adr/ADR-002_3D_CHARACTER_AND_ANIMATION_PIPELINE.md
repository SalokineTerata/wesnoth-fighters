# ADR-002 — Arbitrage Souverain Pipeline 3D Personnages, Bibliothèques d'Assets, IA-to-3D & Motion Capture

- **Référence** : `ADR-002`
- **Ticket PAG** : `PAG-V11-VEILLE-3D-ADR`
- **Auteur** : `veille-3d-assets-animation` (Pôle 1 — Veille & Autorité Technologique Mondiale)
- **Statut** : `ACCEPTED`
- **Version cible** : `v1.1` (`Org-v2.0.0`)
- **Date** : `2026-11-22`
- **Dépendances & Cohérence** : [`ADR-001` (Moteur Godot 4.7.2 Forward+ & LookDev PBR Stylisé Fantasy)](./ADR-001_ENGINE_AND_LOOKDEV.md), [`FGC_AAA_BENCHMARK_V1_1.md`](./FGC_AAA_BENCHMARK_V1_1.md), [`INFRA_PREFLIGHT_V1_1.md`](../INFRA_PREFLIGHT_V1_1.md)

---

## 1. Résumé Exécutif de la Décision

1. **Pipeline Combattants 3D Souverain (`18.20 / 20`)** : Adoption du **Pipeline Hybride Pro en 2 voies complémentaires** sans aucune primitive BMesh (`Invariant 4`) :
   - **Socle Anatomique Déformable CC0 + Kitbashing** : Base humanoïde rig-ready à topologie quad propre et doigts séparés (**MPFB2 / MakeHuman Core CC0** ou **bases CC0 Quaternius/Mixamo**), habillée par **pièces d'armures, heaumes et armes Hero** générées par **IA Image-to-3D Cloud (`Microsoft TRELLIS.2` 4B sous licence MIT via `gradio_client` ZeroGPU)** ou sculptées par subdivision/shrinkwrap/remesh sur maillage CC0.
   - **Finition Industrielle « Mon Tonneau » sous Blender `5.2.2 LTS` Headless (`-b -P`)** : Retopologie (`15 000 – 35 000` tris/combattant), dépliage UV propre (padding $\ge 4$ px à `2048x2048`), **Baking High$\rightarrow$Low en Cycles CPU** (Normal Tangent, AO, Curvature) et surfacing **PBR Stylisé Fantasy** avec textures CC0 **Poly Haven / AmbientCG** packées en texture **ORM** (`R=AO, G=Roughness, B=Metallic`).
2. **Révocation Formelle de `Hunyuan3D-2 / 2.1` (`10.90 / 20` — REJETÉ)** : Éliminé pour **double motif bloquant** révélé par la veille SOTA 2026 :
   - **Risque Juridique (Invariant 7)** : La *Tencent Hunyuan Community License* exclut explicitement l'**Union Européenne (UE)**, le **Royaume-Uni** et la **Corée du Sud** (territoires non autorisés, y compris pour les *outputs*).
   - **Incompatibilité Matérielle** : Le pipeline Shape + PBR demande `21–24 Go VRAM` (`10–12 Go` shape seule), et l'installation locale (PyTorch CUDA + poids `15–25 Go`) saturerait les **`10,99 Go` libres sur `C:\`** tout en surchauffant la RTX 2060 (`77–82 °C` au repos).
3. **Pipeline Rigging & Motion Capture (`18.40 / 20`)** : Stack **Mixamo + Quaternius Universal Animation Library (CC0) + Normalisation Blender `5.2.2` Headless + Retargeting `SkeletonProfileHumanoid` (`Godot 4.7.2`)** :
   - **Zéro blocage CAPTCHA** : Mixamo ne disposant d'aucune API publique (OAuth Adobe + anti-bot reCAPTCHA), les clips Mixamo sont ingérés par dépôt manuel PDG dans `assets_pipeline/raw_sources/mixamo/`, tandis que **Quaternius Universal Animation Library 1 & 2 (`100 % CC0`, 250+ clips mêlée/locomotion)** garantit un socle d'animations combat immédiatement exécutable en CLI dès `v1.1`.
   - **Normalisation obligatoire** : Injection d'un os **`Root`** au sol sous `Hips`, découpe stricte **In-Place** vs **Root Motion**, suppression des frames molles de démarrage (Startup `4–12 frames` aligné `ADR-004`), et `BoneMap` partagé (`SkeletonProfileHumanoid`) automatisé via `EditorScenePostImport` en `--headless --import`.

---

## 2. Contexte, Invariants & Contraintes Matérielles Réelles

L'arbitrage s'inscrit sous les invariants constitutionnels (`Org-v2.0.0`) et les mesures relevées dans [`docs/INFRA_PREFLIGHT_V1_1.md`](../INFRA_PREFLIGHT_V1_1.md) :

| Contrainte mesurée / Invariant | Valeur réelle / Verrou | Conséquence directe sur le pipeline 3D |
| :--- | :--- | :--- |
| **GPU & VRAM** | `NVIDIA GeForce RTX 2060` (`6144 MiB`, `5955 MiB` libres, driver `591.59`) | **Zéro inférence IA-3D lourde en local** (`TRELLIS.2` / `UniRig` déportés sur HuggingFace ZeroGPU via `gradio_client 2.7.2`, `0 Go VRAM`). Budget match 1v1 Godot $\le 2.5\text{ Go}$ VRAM (`ADR-001`). |
| **Thermique GPU** | **`77 °C – 82 °C` au repos (`0 %` charge)** | **Baking Cycles exécuté sur CPU** par défaut en headless (`blender.exe -b`) pour éviter le *thermal throttling* et les crashs WDDM VRAM. |
| **Espace Disque `C:\` vs `D:\`** | `C:\` = **`10,99 Go` libres** (~95 % plein) ; `D:\` = **`352,36 Go` libres** | **Interdiction absolue** d'installer PyTorch CUDA ou caches HF/npm/Blender sur `C:\`. Redirection obligatoire des caches (`HF_HOME`, `BLENDER_USER_*`, `npm_config_cache`, `TEMP`) vers `D:\dev\wesnoth-fighters\.cache\`. |
| **Runtimes prêts sur poste** | `Blender 5.2.2 LTS` (`io_scene_gltf2=True`), `Godot 4.7.2`, `Python 3.12.10` (`gradio_client 2.7.2`, `trimesh 5.2.0`, `rembg 2.0.87`, `pillow 13.0.0`, `numpy 2.4.6`), `Node 26` | Pipeline immédiatement exécutable sans installation système lourde bloquante (`PDG_APPROVAL_REQUIRED`). |
| **Invariant 4 (Hook PreToolUse)** | Bannissement des primitives BMesh (`create_cube`, `create_uvsphere`, `create_cone`, `primitive_*_add`) dans `assets_pipeline/` et `game/` | Tout personnage provient d'un maillage source réel (CC0 / Mixamo / IA TRELLIS.2), jamais généré par géométrie scriptée primitive. |
| **Invariant 6 & `ADR-004`** | Preuve `.png` obligatoire + Facteur Limitant $\ge 12.0/20$ (`qa-visual-art-critic`, `qa-animation-gamefeel`) | Silhouette lisible à `40–50 %` hauteur écran, `15k–35k` tris, PBR `Albedo+Normal+ORM`, zéro *foot sliding*, zéro torsion d'épaule/doigt. |
| **Invariant 7 (SecOps)** | Traçabilité `asset_register` + `asset_audit_forensic` + conformité commerciale UE | Interdiction des modèles à clause territoriale UE (Hunyuan3D) et interdiction de livrer des `.fbx` bruts Mixamo/Fab dans les builds. |

---

## 3. Audit Comparatif des Bibliothèques d'Assets & Licences (Veille 2026)

| Source / Plateforme | Contenu ciblé *Wesnoth Fighters* | Licence exacte (2026) | Accès CLI / Automatisation | Verdict & Usage prescrit `v1.1` |
| :--- | :--- | :--- | :--- | :--- |
| **Poly Haven** (`polyhaven.com`) | Textures PBR métal, cuir, tissu, pierre, bois + HDRIs arène | **CC0 1.0** (Domaine public, 0 attribution requise) | **100 % CLI** via `https://api.polyhaven.com/files/{id}` (`User-Agent` requis, 0 auth) | **ADOPTÉ (Prioritaire)** — Source textures PBR `2K` pour personnages & arène Weldyn. |
| **AmbientCG** (`ambientcg.com`) | 2 000+ matériaux PBR (armures, mailles, dallages, boue) | **CC0 1.0** (Domaine public) | **100 % CLI** via `https://ambientcg.com/api/v2/full_json?id={id}` (0 auth) | **ADOPTÉ (Prioritaire)** — Complément matériaux PBR `2K` PNG/JPG. |
| **MPFB2 / MakeHuman Core** | Base anatomique humanoïde quad propre + morphs corpulence/visage + squelette | **CC0** (Maillage de base & morphs système) *(vérifier packs tiers séparés)* | **CLI Blender 5.2** (`--command extension`, compatible v2.0.12+) | **ADOPTÉ (Base anatomique Voie A)** — Garantit doigts séparés, topologie épaules/genoux propre sans artefact IA. |
| **Quaternius** (`quaternius.com` / `itch.io`) | *Universal Animation Library 1 & 2* (250+ clips combat/locomotion), *Modular Character Outfits - Fantasy*, *Fantasy Props* | **CC0 1.0** | Packs ZIP via Itch.io / miroirs GitHub `.gltf` (ex. `gltf-universal-animation-library`) | **ADOPTÉ (Animations CLI CC0 + Kitbashing props/armes)** — **Refusé comme rendu brut personnage** (risque Veto esthétique). |
| **KayKit** (`KayKit-Game-Assets` GitHub) | *Adventurers* / *Skeletons* (`.gltf`, `.fbx`) + armes médiévales | **CC0 1.0** | **100 % CLI** (`git clone` / release GitHub CC0) | **ADOPTÉ en Kitbashing / Props / Mannequin prototype** — **Refusé en rendu combattant final** (style low-poly cubiste hors étalon *GBVSR/SF6*). |
| **Adobe Mixamo** (`mixamo.com`) | 2 500+ clips Mocap combat/locomotion + Auto-Rigger + personnages base | **ToS Commercial Adobe OK** *(Interdiction stricte de redistribuer les `.fbx`/sources bruts)* | **Pas d'API publique** (OAuth Adobe + reCAPTCHA bloquent le headless) | **ADOPTÉ (Source Mocap AAA #1)** — Dépôt manuel PDG `2 min` dans `assets_pipeline/raw_sources/mixamo/` (0 contournement CAPTCHA). |
| **Sketchfab (Filtre CC0 / CC-BY)** | Pièces fantasy spécifiques (épées, boucliers, casques, créatures) | **Mixte** (Vérification manuelle par UID : privilégier `CC0`, `CC-BY` si crédité) | Recherche sans auth (`api.sketchfab.com/v3/search`) ; **Download API exige OAuth Bearer Token** | **COMPLÉMENTAIRE SOUS AUDIT SECOPS** — Sélection ponctuelle si licence `CC0` vérifiée. |
| **Fab (Epic Unified Store)** | Quixel Megascans / packs Fantasy | **Fab Standard License** (multi-moteurs autorisé, non-redistribution sources brutes) | Client web / portail Fab (pas de CLI anonyme) | **OPTIONNEL ÉPOQUE 1+** — Non critique en `v1.1` (Poly Haven + AmbientCG CC0 suffisent). |

---

## 4. Arbitrage 1 — Pipeline 3D Personnages & Générateurs IA-to-3D

### 4.1 Grille de Pondération Officielle (`veille-3d-assets-animation`)
Conformément au mandat Pôle 1 et à [`veille-sota-benchmark-matrix`](../../.agents/skills/veille-sota-benchmark-matrix/SKILL.md), chaque option est notée `/20` selon les poids suivants :
1. **Fidélité visuelle & silhouette AAA/AA** : **35 %**
2. **Qualité animation & retargeting sans *foot-sliding*** : **25 %**
3. **Compatibilité RTX 2060 6 Go VRAM, disque `C:\` (`10,99 Go`) & automatisation CLI/headless** : **20 %**
4. **Sécurité juridique des licences (UE, CC0/MIT/Apache/Mixamo ToS)** : **10 %**
5. **Vitesse d'itération & maturité écosystème** : **10 %**

### 4.2 Matrice Globale du Pipeline Personnages (`/20`)

| Option évaluée | Visuel & Silhouette (35 %) | Anim & Retargeting (25 %) | RTX 2060 / Disque / CLI (20 %) | Licences UE (10 %) | Vitesse & Écosystème (10 %) | Score Pondéré (`/20`) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1. Pipeline Hybride Pro (`MPFB2/Base CC0` + `TRELLIS.2 Cloud MIT` Armures + `Blender 5.2` Bake CPU + `Mixamo/UAL`)** | **17.5** (`6.125`) | **18.5** (`4.625`) | **19.0** (`3.800`) | **18.5** (`1.850`) | **18.0** (`1.800`) | **`18.20 / 20`** | **RETENU (Souverain)** |
| **2. Bibliothèques Low-Poly CC0 Brutes (`Quaternius / KayKit` sans Baking HD)** | **10.5** (`3.675`) | **17.5** (`4.375`) | **20.0** (`4.000`) | **20.0** (`2.000`) | **19.0** (`1.900`) | **`15.95 / 20`** | **REJETÉ (Rendu final)** — Risque Veto `qa-visual-art-critic` (`< 12/20`) |
| **3. IA Image-to-3D Full-Body Seule (`TRELLIS.2` + `Quadriflow` + `UniRig` Cloud)** | **15.5** (`5.425`) | **11.5** (`2.875`) | **18.0** (`3.600`) | **19.5** (`1.950`) | **15.0** (`1.500`) | **`15.35 / 20`** | **REJETÉ (Combattants)** — Doigts palmés & edge loops brisés |
| **4. Sculpt & Keyframe Manuel Pur (Blender sans IA ni Mocap)** | **18.0** (`6.300`) | **11.0** (`2.750`) | **16.0** (`3.200`) | **20.0** (`2.000`) | **5.0** (`0.500`) | **`14.75 / 20`** | **REJETÉ** — Non viable en studio agentique |
| **5. `Hunyuan3D-2 / 2.1` Local (RTX 2060 6 Go VRAM + Offload `mmgp`)** | **17.0** (`5.950`) | **11.0** (`2.750`) | **4.5** (`0.900`) | **2.0** (`0.200`) | **11.0** (`1.100`) | **`10.90 / 20`** | **ÉLIMINÉ (KO)** — Clause UE + OOM PBR 21 Go + sature `C:\` |
| **6. Primitives BMesh Python (`bmesh.ops.create_cube/sphere/cone`)** | **1.0** (`0.350`) | **4.0** (`1.000`) | **20.0** (`4.000`) | **20.0** (`2.000`) | **18.0** (`1.800`) | **`0.00 / 20`** *(9.15 brut)* | **BANNI D'OFFICE** — Invariant 4 & Hook PreToolUse |

### 4.3 Sous-Matrice des Générateurs IA Image-to-3D (Armures, Heaumes, Armes & Props)

L'IA Image-to-3D n'est **pas** utilisée pour générer un corps entier prêt à animer d'un bloc (écueil documenté : fusion des doigts, aisselles non-manifold, perte de symétrie), mais pour générer des **pièces d'équipement haute fidélité** (casques, plastrons, spalières, boucliers, haches, épées) ensuite retopologisées et bakées sous Blender `5.2.2 LTS`.

| Modèle IA-to-3D (2026) | Visuel / PBR (35 %) | Topologie / Retopo (25 %) | RTX 2060 / CLI / Cloud (20 %) | Licence UE (10 %) | Maturité (10 %) | Score Pondéré (`/20`) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`Microsoft TRELLIS.2` (4B O-Voxel) via `gradio_client` (HF ZeroGPU)** | **18.5** (`6.475`) | **13.5** (`3.375`) | **19.0** (`3.800`) | **20.0** (`2.000`) | **16.0** (`1.600`) | **`17.25 / 20`** | **RETENU (Générateur IA #1)** — Gère surfaces ouvertes, lames & PBR sous **MIT** à `0 Go VRAM` locale |
| **`TripoSG` (`VAST-AI`, 2025) / `TripoSR` (`Stability`)** | **14.0** (`4.900`) | **12.0** (`3.000`) | **16.0** (`3.200`) | **20.0** (`2.000`) | **15.0** (`1.500`) | **`14.60 / 20`** | **FALLBACK SECOURS** — Licence **MIT** ; `TripoSR` tient en ~6 Go VRAM si cloud indisponible |
| **`Step1X-3D` (`StepFun`, 2025)** | **17.0** (`5.950`) | **12.0** (`3.000`) | **11.0** (`2.200`) | **20.0** (`2.000`) | **14.0** (`1.400`) | **`14.55 / 20`** | **NON RETENU** — Exige `~24 Go VRAM` localement |
| **`Tencent Hunyuan3D-2 / 2.1` (Local / Officiel)** | **18.0** (`6.300`) | **12.0** (`3.000`) | **5.0** (`1.000`) | **2.0** (`0.200`) | **13.0** (`1.300`) | **`11.80 / 20`** | **REJETÉ** — Exclut UE/UK/Corée + exige `21–24 Go VRAM` PBR |

> [!CAUTION]
> **Règle Juridique Pôle 1 (`Invariant 7`)** : L'utilisation des poids officiels `Hunyuan3D-2 / 2.1` est **formellement interdite** dans le studio tant que la *Tencent Hunyuan Community License* exclut l'Union Européenne. Cette décision supplante la mention historique de `Hunyuan3D` dans `.agents/skills/pipeline-3d-character-sota/SKILL.md`, qui fera l'objet d'une mise à jour DRA à froid en fin de cycle (`Invariant 11`).

---

## 5. Arbitrage 2 — Rigging, Auto-Skinning & Motion Capture Combat 60 Hz

| Solution Rigging & Animation | Déformation / Peau (35 %) | Qualité Mocap FGC & 0 *Foot-Sliding* (25 %) | Compatibilité CLI / Headless / Godot 4.7 (20 %) | Licences (10 %) | Écosystème (10 %) | Score Pondéré (`/20`) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1. Stack Hybride : `Mixamo` + `Quaternius UAL 1&2 (CC0)` + Normalisation `Blender 5.2 -b` (`Root` Bone) + `SkeletonProfileHumanoid`** | **18.0** (`6.300`) | **19.0** (`4.750`) | **18.0** (`3.600`) | **18.5** (`1.850`) | **19.0** (`1.900`) | **`18.40 / 20`** | **RETENU (Souverain)** |
| **2. `UniRig` (`VAST-AI-Research`, MIT) / `Make-It-Animatable` (Cloud HF)** | **16.0** (`5.600`) | **13.0** (`3.250`) | **14.5** (`2.900`) | **20.0** (`2.000`) | **13.5** (`1.350`) | **`15.10 / 20`** | **COMPLÉMENTAIRE ÉPOQUE 1+** — Créatures non humanoïdes via `gradio_client` (pas de lib mocap) |
| **3. `Mixamo` Brut Direct dans Godot (sans passage Blender)** | **15.0** (`5.250`) | **10.0** (`2.500`) | **16.5** (`3.300`) | **18.0** (`1.800`) | **16.0** (`1.600`) | **`14.45 / 20`** | **REJETÉ** — Pas d'os `Root`, *arm twist* A/T-Pose, *foot sliding*, startup mou |
| **4. Keyframing Procédural GDScript / Interpolation Code** | **10.0** (`3.500`) | **7.0** (`1.750`) | **20.0** (`4.000`) | **20.0** (`2.000`) | **10.0** (`1.000`) | **`12.25 / 20`** | **REJETÉ** — Veto `qa-animation-gamefeel` garanti (`< 12.0/20`) |

### Spécification Critique : Pourquoi le Passage Blender 5.2 Headless est Obligatoire
1. **Défaut structurel Mixamo** : Mixamo ne crée pas d'os `Root` au sol ; le mouvement horizontal est stocké sur `mixamorig:Hips`. Sans correction, Godot `4.7.2` supprime ou décale les pistes de position lors du retargeting `SkeletonProfileHumanoid`, générant du *foot sliding* ou un personnage figé en T-Pose.
2. **Correction imposée par script `blender.exe -b -P`** :
   - Ajouter un os parent **`Root`** à `(0, 0, 0)` au sol au-dessus de `Hips`.
   - **Clips *In-Place*** (*Idle, Walk Forward/Backward, Crouch, Light/Medium Attacks, Block, Hitstun*) : annuler la dérive horizontale `(X, Z)` sur `Root`/`Hips` en conservant l'animation verticale `Hips.Y` pour l'ancrage des pieds au sol.
   - **Clips *Root Motion*** (*Dash, Forward Heavy, Special Lunge*) : transférer la translation `(X, Z)` des hanches vers `Root` pour synchroniser déplacement logique et animation.
   - **Calibrage FGC 60 Hz (`ADR-004`)** : Couper les frames d'inertie en début de clip pour garantir un **Startup nerveux** (`4–7f` Light, `8–12f` Medium, `13–22f` Heavy) puis exporter en `.glb` (`Apply All Transforms`, `Deform Bones Only`).

---

## 6. Plan d'Exécution Concret & Immédiat en `v1.1` (2 Combattants)

Ce plan permet aux agents du **Pôle 2** de livrer dès `v1.1` les 2 premiers combattants du ticket `PAG-V11-LORE-CONCEPT-01` (**Épéiste Loyaliste de Weldyn** vs **Guerrier Orque du Nord**) avec **0 Go d'installation PyTorch**, **0 saturation de `C:\`** et **< 2.5 Go VRAM** en match 1v1 :

### Étape 1 — Concept Arts 2D & Détourage (`dev-art-director-concept`)
- Produire les planches **T-Pose symétrique** tête aux pieds sur fond neutre dans `assets_pipeline/concepts/` :
  - `weldyn_swordsman_tpose.png` (`1.80 m` cible, tabard bleu/or de Weldyn, cotte de mailles, plastron acier, épée longue + targe/bouclier léger).
  - `northern_orc_tpose.png` (`2.05 m` cible, musculature massive asymétrique en épaulette de fer forgé/os, peau olive sombre, défenses proéminentes, hache/hachoir dentelé).
- Isoler les masques alpha pour l'IA-to-3D via `rembg 2.0.87` + `pillow 13.0.0` (déjà installés).

### Étape 2 — Acquisition Socles Anatomiques & Équipement Hero (`dev-character-artist`)
- **Corps humanoïde déformable (Topologie quad propre, doigts articulables)** :
  - **Source CLI prioritaire** : Base anatomique **MPFB2 (CC0)** générée ou fournie en T-Pose (`1.80 m` Loyaliste athlétique ; morphs massifs + sculpture morphologique Blender pour l'Orque à `2.05 m`) **ou** base humanoïde CC0 rigguée (ex. *Mixamo Character* / *Quaternius Universal Base* haute subdivision propre).
- **Armures, Heaumes, Casques & Armes Hero (Voie B Cloud `0 Go VRAM`)** :
  - Générer les pièces d'équipement iconiques depuis les concepts 2D détourés via **`Microsoft TRELLIS.2` (`gradio_client 2.7.2`, Space HF `microsoft/TRELLIS.2`, licence MIT)** vers `assets_pipeline/sculpted_highpoly/` (sur `D:\`).
  - *Fallback résilient* : Si la file ZeroGPU HuggingFace Space est saturée, utiliser des pièces de kitbashing CC0 (**Quaternius Fantasy Props / Modular Outfits** ou **Sketchfab CC0**) affinées par modificateurs Blender (`Subdivision`, `Shrinkwrap`, `Solidify`, `Displace` — **strictement 0 primitive BMesh**).

### Étape 3 — Retopologie, UV, Baking CPU & Surfacing PBR (`Blender 5.2.2 LTS -b -P`)
1. **Contraintes API Blender `5.2.2 LTS` vérifiées** :
   - Utiliser exclusivement l'API structurée Blender 5.x (`modifier.properties.inputs["..."].value` pour Geometry Nodes si utilisés, jamais l'ancien accès dict `modifier["..."]`).
   - Imposer `scene.render.engine = 'CYCLES'` et `cycles_prefs.compute_device_type = 'NONE'` (**Cycles CPU**) pour le baking afin de maintenir la RTX 2060 hors charge thermique (`82 °C`).
2. **Budgets Géométrie & Repères Canoniques** :
   - **Polycount** : **`15 000 – 35 000` triangles** par combattant (vérifié via `trimesh 5.2.0`).
   - **Repère Export (`Blender Z-up` $\rightarrow$ `glTF/Godot Y-up`)** : Origine au sol `(0, 0, 0)` exactement entre les pieds (`Y_godot = 0.0`), orientation face à `+Z`, échelle `1.0`, transformations appliquées (`Ctrl+A`).
   - **Armes en nœud séparé** : Épée/bouclier et hache orque exportés comme maillages propres attachables sur `BoneAttachment3D` (`Hand_R` / `Hand_L`) ou skinnés sur os dédiés `Weapon_R` / `Weapon_L`.
3. **Baking High$\rightarrow$Low & Pack ORM (`2048x2048`)** :
   - Télécharger via CLI les textures PBR CC0 (**Poly Haven** `api.polyhaven.com` / **AmbientCG** `ambientcg.com/api/v2`) pour acier brossé, cuir usé, cotte de mailles, laine/lin.
   - Baker en `2048x2048` (`margin = 4 px`, `Normal Tangent POS_X/POS_Y/POS_Z`, `AO`) puis packer en Python (`Pillow` + `NumPy`) une carte **ORM** unique (`R=AO`, `G=Roughness`, `B=Metallic`) pour division par 3 de la bande passante texture (`ADR-001`).

### Étape 4 — Rigging, Acquisition Clips Combat & Nettoyage (`dev-rigging-animation`)
- **Double Source d'Animations (0 blocage livraison)** :
  1. **Socle immédiat 100 % CLI CC0** : **Quaternius *Universal Animation Library 1 & 2*** (mêlée épée/hache, garde, hit, knockdown, locomotion) dans `assets_pipeline/raw_sources/ual_cc0/`.
  2. **Upgrades Mocap AAA Mixamo** : Dépôt manuel PDG (`2 min`) de 12–16 clips Mixamo clés (*Idle, Walk F/B, Dash, Jump, Crouch, Light Slash, Medium Thrust, Heavy Cleave, Kick, Block, Hit React, Knockdown, Stand Up, Victory*) en `FBX Binary`, `Without Skin`, `In Place` dans `assets_pipeline/raw_sources/mixamo/`.
- **Traitement Blender `5.2.2` Headless** :
  - Normalisation squelette (`Root` + `mixamorig:*` ou squelette canonique T-Pose), transfert de poids `Data Transfer` sur les pièces d'armure rigides/semi-rigides, suppression du *foot sliding*, découpe de frames Startup pour respect strict `ADR-004`.
  - Export final vers `assets_pipeline/game_ready_glb/weldyn_swordsman.glb`, `assets_pipeline/game_ready_glb/northern_orc.glb` et `assets_pipeline/game_ready_glb/combat_anims.glb`.

### Étape 5 — Intégration & Retargeting `Godot 4.7.2` (`dev-rigging-animation` / `dev-build-integrator`)
- Créer un `BoneMap` unique partagé (`game/assets/rigs/humanoid_bonemap.tres`) avec profil **`SkeletonProfileHumanoid`** et vérifier manuellement les *twist bones* et pouces pour éviter l'inversion des bras.
- Implémenter un script **`EditorScenePostImport`** (`game/scripts/tools/humanoid_post_import.gd`) assignant automatiquement le `BoneMap` et configurant les animations en **`AnimationLibrary` (`.res`)** lors des passes CI `godot_console.exe --headless --import`.
- Activer la compression texture native Godot **`VRAM Compressed (BPTC)`** sur les cartes `Albedo`, `Normal` et `ORM` (sans nécessiter `toktx` externe).

### Étape 6 — Contrôle Forensique, SecOps & Soumission QA (`Invariant 6 & 7`)
- Enregistrer chaque `.glb`, texture CC0 et pack d'animation via `asset_register` (source URL, licence exacte, polycount).
- Valider systématiquement par `asset_audit_forensic` (`magic == b'glTF'`, licence vérifiée, `0` primitive AST dans `assets_pipeline/`).
- Générer des planches de preuves `.png` en jeu (T-Pose/neutre, close-up armure/visage, frames Startup/Active/Recovery, zéro *foot sliding*) dans `studio/qa/evidence/` avant soumission aux juges `qa-visual-art-critic` et `qa-animation-gamefeel`.

---

## 7. Gouvernance Infra, Stockage `D:\`, Thermique & Risques (`Invariant 7 & 11`)

| Risque identifié | Sévérité | Mitigation obligatoire | Responsable |
| :--- | :---: | :--- | :--- |
| **Saturation `C:\` (`10,99 Go` libres)** | **CRITIQUE** | Exécuter tout script pipeline avec redirection explicite des caches vers `D:\dev\wesnoth-fighters\.cache\` (`HF_HOME`, `BLENDER_USER_CONFIG`, `BLENDER_USER_EXTENSIONS`, `npm_config_cache`, `TEMP`, `TMP`). | `ops-infra-provisioning`, `dev-character-artist` |
| **Température GPU (`77–82 °C` au repos)** | **ÉLEVÉE** | Baking Blender 5.2 configuré sur **Cycles CPU** (`NONE`) ; inférence IA-3D sur **HF ZeroGPU Cloud** (`0 %` GPU locale). | `dev-character-artist`, `ops-infra-provisioning` |
| **Goulot / File d'attente Space HF `TRELLIS.2`** | **MOYENNE** | Support optionnel d'un `HF_TOKEN` par variable d'environnement (jamais dans le code) + fallback immédiat kitbashing CC0 / sculpt par modificateurs Blender. | `dev-character-artist` |
| **Incompatibilité Mixamo automation (reCAPTCHA)** | **MOYENNE** | Zéro scraping/contournement CAPTCHA ; fallback immédiat **Quaternius UAL 1 & 2 CC0** + protocole dépôt manuel PDG en 2 min si pack Mixamo requis. | `dev-rigging-animation` |
| **Gouvernance installations (`PDG_APPROVAL_REQUIRED`)** | **FAIBLE** | Le socle cœur (`gradio_client`, `trimesh`, `rembg`, `Blender 5.2.2`, `Godot 4.7.2`) est **déjà installé**. Seule l'installation éventuelle de l'extension **`MPFB2`** ou de **`@gltf-transform/cli`** doit passer par `ops-infra-provisioning` (et résider sur `D:\`). Plan de repli 0-install fonctionnel via bases CC0 `.glb`/`.blend` si non approuvé. | `ops-infra-provisioning` |
| **Divergence textuelle dans `.agents/skills/`** | **INFO** | Le skill `pipeline-3d-character-sota/SKILL.md` mentionne encore `Hunyuan3D-2/3`. Conformément à l'**Invariant 11**, ce ADR fait foi immédiatement et une proposition **DRA** de mise à jour du skill sera soumise à froid en fin de cycle. | `veille-3d-assets-animation` $\rightarrow$ `studio-dra-architect` |

---

### 7.1 Sources & Références Vérifiées (`search_web` 2026)

1. **Microsoft TRELLIS & TRELLIS.2** — `github.com/microsoft/TRELLIS.2`, `huggingface.co/microsoft/TRELLIS.2-4B` (Licence **MIT**, architecture O-Voxel 4B, `24 Go` VRAM local vs API `gradio_client` ZeroGPU `0 Go` VRAM).
2. **Tencent Hunyuan3D-2 / 2.1** — `github.com/Tencent-Hunyuan/Hunyuan3D-2`, `huggingface.co/tencent/Hunyuan3D-2.1` (Exigences VRAM `10–12 Go` shape / `21–24 Go` PBR, *Tencent Hunyuan Community License Agreement* excluant UE, UK et Corée du Sud).
3. **TripoSR / TripoSG / Step1X-3D / UniRig / Make-It-Animatable** — `stabilityai/TripoSR` (`MIT`, `~6 Go` VRAM), `VAST-AI/TripoSG` (`MIT`), `stepfun-ai/Step1X-3D` (`Apache-2.0`), `VAST-AI-Research/UniRig` (`MIT`, SIGGRAPH 2025), `jasongzy/Make-It-Animatable` (CVPR 2025).
4. **Bibliothèques CC0 & Commerciales** — **Poly Haven** (`api.polyhaven.com`, CC0), **AmbientCG** (`ambientcg.com/api/v2`, CC0), **Quaternius** (`quaternius.itch.io/universal-animation-library`, CC0), **KayKit** (`github.com/KayKit-Game-Assets`, CC0), **MPFB2** (`makehumancommunity.org`, v2.0.12+ compatible Blender 5.x, base CC0), **Adobe Mixamo ToS** & **Sketchfab Data API v3**.
5. **Blender `5.2 LTS` & Godot `4.7` Pipeline** — Blender 5.0–5.2 Python API (`cycles`, `modifier.properties.inputs`, Texture Cache, `io_scene_gltf2`), Godot `SkeletonProfileHumanoid`, `BoneMap`, `EditorScenePostImport`, `--headless --import`, compression `VRAM Compressed (BPTC)`.

---

## 8. Addendum Correctif Obligatoire post-Veto QA Build Stage 1 (v1.1-S2)

Suite au double Veto QA Red Team de `v1.1` Build Stage 1 (`PAG-VETO-V11-S1-VISUAL` : `4.5 / 20`, facteur limitant `mesh_topology_fidelity = 4.5/20` et `textures_materials_pbr = 5.0/20` ; `PAG-VETO-V11-S1-ANIMATION` : `5.0 / 20`, facteur limitant `skinning_rig = 5.0/20` et `impact_gamefeel = 5.5/20`) et en application de l'**Invariant 5 (Coresponsabilité Solidaire du Pôle Veille)**, le Pôle 1 (`veille-3d-assets-animation`) prescrit les **5 correctifs techniques normatifs et obligatoires** suivants pour le Pôle 2 avant toute resoumission QA (`v1.1-S2`) :

### 8.1 Correctif 1 — Baking PBR `BaseColor` Métallique (`build_fighters_blender.py`)
- **Cause racine constatée** : Sous Cycles, une passe `bpy.ops.object.bake(type="DIFFUSE")` (`use_pass_color=True`) évalue uniquement la réflectance diffuse du `Principled BSDF`, pondérée par `(1.0 - Metallic)`. Tout matériau métallique (`Metallic = 0.85–0.95` : plastron, casque, lame, spallières, hache orque) cuit donc en noir (`#000000`, clampé à `#1E1E1E` par `postprocess_and_pack_orm`).
- **Prescription impérative** : Dans [`build_fighters_blender.py`](../../assets_pipeline/scripts/build_fighters_blender.py) (`bake_maps_cycles_cpu`), lors de l'exécution de `run_pass("DIFFUSE", "Diffuse")`, **forcer temporairement `bsdf.inputs["Metallic"].default_value = 0.0`** sur tous les matériaux High-Poly (`hp_body`, `hp_weapon`) avant l'appel à `bpy.ops.object.bake(type="DIFFUSE")`, puis **restaurer la valeur `Metallic` d'origine** immédiatement après la passe.
- **Critère d'acceptation** : La texture `BaseColor.png` finale restitue fidèlement l'albédo de réflectance F0 de l'acier satiné (`#A8B2BD`), de la lame (`#C4CCD6`), de l'or royal (`#D4AF37`) et du fer forgé orque (`#43474D` / `#2B2D30`) au lieu de noir `#1E1E1E`.

### 8.2 Correctif 2 — Géométrie High-Poly, Silhouette Propre & Densité UV (`build_fighters_blender.py`)
1. **Élimination du clipping Cuirasse / Tabard de Sir Konradin** :
   - Sur `swordsman_weldyn`, étager strictement les coques thoraciques : réduire `cuirass` à `offset=0.009, solidify=0.008` et porter `tabard_chest` à `offset=0.028, solidify=0.008` (`> cuirass`) afin que le plastron d'acier ne perce jamais le tabard bleu royal (`#1E3F7A`) et que le blason doré du **Sceptre de Feu** (`sceptre_of_fire_crest.png`) soit **100 % visible et intact**.
2. **Chevelure sous casque demi-ouvert de Sir Konradin** :
   - Ajouter une calotte de cheveux courts bruns sous le casque demi-ouvert (`Armor_HalfHelm`) — ou conserver et sculpter proprement le haut/nuque de `mh_hair` en supprimant uniquement la frange devant les yeux et le front — afin que Konradin ne présente plus un crâne chauve ni d'interstice vide sur les tempes.
3. **Correction du manteau de fourrure (`Orc_FurMantle`) et des défenses (`Orc_Tusks`) de Grashnak** :
   - Limiter `fur_mantle` aux épaules, au col et au haut du dos (`z >= 1.48`) avec une déformation basses-fréquences douce sans auto-intersection, éliminant le trou noir sur le pectoral droit et les lambeaux sous le menton.
   - Affiner `Orc_Tusks` en **deux canines inférieures coniques nettes** pointant vers le haut à partir de la mâchoire inférieure, sans bavure blanche étalée sur les joues ou le nez.
4. **Fermeture et lissage de la boîte d'orteils (`toe-box`) des bottes** :
   - Sur `Leather_Boots` (Konradin) et `Orc_Boots` (Grashnak), épaissir et lisser l'avant du pied (`toe-box` convexe pleine + relaxation/projection frontale sur `y < -0.10, z < 0.09`) pour **masquer à 100 % les sillons des 5 orteils nus** du maillage MakeHuman sous-jacent.
5. **Dépliage UV haute continuité (Fin des micro-confettis `smart_project 66°`)** :
   - Remplacer `bpy.ops.uv.smart_project(angle_limit=math.radians(66.0))` (qui pulvérise l'atlas en milliers de micro-îlots causant des bavures d'interpolation au baking) par un dépliage à coutures / projection boîte ou angle large (`angle_limit=math.radians(85.0)`, `island_margin=0.003`, `pack_islands(margin=0.003)`) maximisant la continuité et la densité de texels sur le visage, le plastron/tabard et les armes.

### 8.3 Correctif 3 — Skinning Sans Déchirure : Diffusion Laplacienne & Partitionnement Vêtements/Corps (`rig_and_animate_fighters.py`)
- **Cause racine constatée** : Le partitionnement spatial par seuils francs (`if p.x > 0.025` basculant entre `LeftUpperLeg` et `RightUpperLeg`) déchire les triangles centraux du tabard (`Cloth_TabardApron`), de la cape (`Cloth_ShortCape`) et du pagne (`Orc_Loincloth`) dès la moindre flexion de jambe, et crée des étranglements en sablier aux chevilles, poignets et cou.
- **Prescriptions impératives dans [`rig_and_animate_fighters.py`](../../assets_pipeline/scripts/rig_and_animate_fighters.py) (`build_armature_and_skin`)** :
  1. **Continuité du plan sagittal & isolation de la cape arrière** :
     - Supprimer toute coupure franche `if p.x > 0.025` sur les jupes, tabards, capes et pagnes : utiliser une zone de mélange continue autour de `x = 0` combinant `Hips`, `LeftUpperLeg` et `RightUpperLeg`.
     - La cape arrière (`p.y > 0.07, p.z > 0.65`) doit être pondérée **exclusivement sur la chaîne vertébrale** (`UpperChest`, `Chest`, `Spine`, `Hips`) et **jamais** écartelée entre `LeftUpperLeg` et `RightUpperLeg`.
  2. **Diffusion Laplacienne des poids sur le graphe topologique (`body_obj.data.edges`)** :
     - Après le calcul initial des poids analytiques par distance aux segments osseux, appliquer **6 itérations de lissage laplacien sur le graphe d'arêtes (`body_obj.data.edges`)** : à chaque itération, chaque sommet $v$ met à jour son vecteur de poids selon $W^{(k+1)}(v) = (1 - \lambda) W^{(k)}(v) + \lambda \frac{1}{|N(v)|} \sum_{u \in N(v)} W^{(k)}(u)$ avec **`lambda = 0.45`**, suivi d'une troncature et **re-normalisation stricte sur le top-4 des influences** ($\sum_{i=1}^{4} w_i = 1.0$).
     - Cette régularisation topologique garantit mathématiquement que deux sommets adjacents d'un même triangle partagent des poids continus : **0 éclat triangulaire** sur tabard/cape/pagne et **0 pincement en sablier** aux chevilles, poignets, épaules et cou.

### 8.4 Correctif 4 — Calibration Shader Rim Light, Éclairage Sol & Cadrage Weldyn dans Godot
1. **Shader Rim Light (`MainArenaController.gd` / `wesnoth_stylized_pbr.gdshader`)** :
   - Réduire `rim_intensity` de `0.72` à **`0.28`** et augmenter `rim_power` à **`3.6`** (avec teinte Fresnel subtile conforme à `ART_DIRECTION_BIBLE_V1_1.md` §4.1) afin d'éliminer l'effet néon rouge/jaune saturé qui envahissait les surfaces planes des armes et des armures.
2. **Atténuation des SpotLights & Ouverture du Ciel Crépusculaire (`ArenaVisualDirector.gd`)** :
   - Adoucir l'atténuation angulaire des `SpotLight3D` du rig 3-points (`spot_angle_attenuation = 1.2`, énergies et cônes calibrés) pour supprimer les deux disques blancs brûlés sur le dallage sous les pieds des combattants.
   - Ajuster la hauteur et la position de la courtine/arche centrale et des bannières royales de Weldyn (`stage_weldyn_courtyard`) pour dégager une percée franche de ciel crépusculaire et rendre les bannières bleu/or visibles dans le champ de la caméra de combat.

### 8.5 Correctif 5 — Preuves Visuelles QA Build Stage 2 (`capture_qa_evidence.gd` & `CombatVFXManager.gd`)
1. **Scénario `03` (`v1_1_evidence_03_attack_hit_spark_hud_drain.png`)** :
   - Ajuster la distance initiale et le timing d'impact (gel/maintien des particules VFX pendant `hitstop_frames` ou avancement déterministe 60 Hz dans `CombatVFXManager.gd`) afin que le **Hit Spark ambre/or** et le **Slash Trail** soient **nettement visibles à l'écran** au moment de la capture de l'impact, sans interpénétration profonde des torses.
2. **Scénario `04` (`v1_1_evidence_04_guard_block_spark.png`)** :
   - Corriger la position initiale des combattants à portée effective (`pos_x = -420 / +420` en unités logiques) pour que le recul de garde (`BTN_LEFT`) de P1 maintienne Konradin dans la portée active du coup de P2, déclenchant un véritable événement **`BLOCK`**, la pose **`guard_stand`**, le **Block Spark bleu acier (`#5BA4FF`)** et le callout HUD **`GUARD`**.
3. **Scénario `09` (`v1_1_evidence_09_startup_active_recovery_sequence.png`)** :
   - Générer une planche/séquence multi-frames in-game documentant explicitement les 3 phases **`Startup -> Active -> Recovery`** ainsi que l'ancrage des pieds au sol (`0 foot-sliding`), conformément aux exigences `ADR-004` §3.2 et du juge `qa-animation-gamefeel`.

---

## 9. Addendum Correctif Obligatoire post-Veto QA Build Stage 2 (v1.1-S3)

Suite au double Veto Red Team QA du **Build Stage #2** (`v1.1`, `build_stage = 2` — Note globale sans dilution **`5.50 / 20`** vs `4.50 / 20` au Stage #1, seuil `ADR-004` $\ge 12.0/20$ ; filtre technique **`0.0 / 20`** pour défaut de ré-import Godot ; tickets bloquants **`PAG-VETO-V11-S2-VISUAL`** `5.5/20` sur `mesh_topology_fidelity` et **`PAG-VETO-V11-S2-ANIMATION`** `5.5/20` sur `skinning_rig`), et en application stricte de l'**Invariant 5 (Coresponsabilité Solidaire du Pôle Veille)**, `veille-3d-assets-animation` a croisé les preuves visuelles Stage #2 ([`QA_VISUAL_V1_1.md`](../../studio/qa/reports/QA_VISUAL_V1_1.md), [`QA_ANIMATION_V1_1.md`](../../studio/qa/reports/QA_ANIMATION_V1_1.md)) avec un audit forensique du code source (`build_fighters_blender.py`, `rig_and_animate_fighters.py`, `wesnoth_stylized_pbr.gdshader`, `MainArenaController.gd`, `CombatVFXManager.gd`, `capture_qa_evidence.gd`) et une mesure directe des repères d'os sous Blender `5.2.2 LTS`.

Le Pôle 1 promulgue les **4 correctifs déterministes obligatoires** suivants pour le **Build Stage #3 (`v1.1-S3`)**.

### 9.1 Correctif S3-1 — Synchronisation Cache Godot Obligatoire (Filtre Technique `20/20`)
- **Cause racine prouvée (Stage #2)** : Les `.glb` Stage #2 ont bien été écrits dans `game/assets/` (`stage_weldyn_courtyard.glb` à `17:53:01`, `char_swordsman_weldyn.glb` à `18:13:56`, `char_grunt_northerner.glb` à `18:14:30`), mais le cache Godot n'a jamais été régénéré : `.godot/imported/*.scn` (`17:08:04`–`17:13:13`) et les textures extraites `game/assets/**/*_BaseColor.png` (`17:07:23`–`17:08:03`) sont restés figés au Stage #1. En conséquence, toutes les captures Vulkan Stage #2 affichaient encore les personnages noirs déchirés et le mur brun plein Stage #1.
- **Protocole impératif (`dev-build-integrator` & tout script de livraison `.glb`)** :
  1. Toute copie ou mise à jour d'un fichier `.glb` dans `game/assets/` (`characters/` ou `stages/`) **DOIT** être immédiatement suivie de la commande officielle :
     ```powershell
     godot_console.exe --headless --path "D:\dev\wesnoth-fighters\game" --import
     ```
  2. **Porte de vérification d'horodatage obligatoire avant toute capture QA** : vérifier par script déterministe que, pour chaque `.glb` de `game/assets/characters/` et `game/assets/stages/` :
     - le fichier `.godot/imported/<nom>.glb-*.scn` correspondant a un `LastWriteTime >= LastWriteTime(<nom>.glb)` ;
     - les textures extraites associées (`char_*_BaseColor.png`, `char_*_Normal.png`, `char_*_ORM.png`, `stage_*_*.png`) ont également un `LastWriteTime >= LastWriteTime(<nom>.glb)`. En cas d'horodatage obsolète persistant, purger uniquement les entrées `.godot/imported/<nom>.glb-*` ciblées et relancer `--import`.
  3. **Contrôle post-import PBR Forward+** : une fois les textures métalliques Stage #3 réellement importées, vérifier sur capture Vulkan que les surfaces `Metallic >= 0.85` (acier `#A8B2BD`, or `#D4AF37`, fer `#43474D`) reflètent l'environnement crépusculaire sans s'assombrir (calibrer une `ReflectionProbe` locale ou ajuster `metallic_scale` dans `[0.75, 0.88]` si nécessaire dans `MainArenaController.gd` / `ArenaVisualDirector.gd`).

### 9.2 Correctif S3-2 — Élimination des Bords Crénelés `extract_shell` & Fidélité Silhouette (`build_fighters_blender.py`)
- **Causes racines observées sur les rendus Blender Stage #2 (`swordsman_weldyn_front.png`, `grunt_northerner_front.png`)** :
  - `extract_shell()` (L280–411) sélectionne les faces par prédicat sur leur centre médian (`face_pred(c.x, c.y, c.z)`), ce qui découpe des bords en dents de scie (escalier diagonal) sur `Cloth_TabardChest`, `Cloth_TabardApron`, `Cloth_TabardGoldHem`, `Armor_Pauldron_*`, `Orc_Loincloth`, `Orc_ClanSash` et `Orc_FurMantle`, créant des franges crénelées et des interstices noirs.
  - Les jambes de Grashnak restent filiformes face à son torse massif ; `Orc_FurMantle` présente un trou noir au centre du cou et un rendu plastique blanc lisse (`make_pbr_mat` L124–125 comprime la luminance de `faux_fur_geometric` dans `[0.86, 1.12]`) ; sa hache reste la bipenne symétrique KayKit `axe_2handed.fbx` ; les mains des deux combattants sont figées paumes ouvertes/doigts écartés (aucune fermeture autour du manche) ; l'épée de Konradin en A-pose (`rot_deg=(18, -35, 8)`) coupe sa cuisse droite et ses sourcils par sélection brute de polygones (L657) forment deux rectangles grossiers.
- **Prescriptions déterministes dans [`build_fighters_blender.py`](../../assets_pipeline/scripts/build_fighters_blender.py)** :
  1. **Redressement & lissage obligatoire des bords de coques (`boundary edges`) après `extract_shell`** :
     - Ajouter une passe déterministe (ex. paramètre `hem_z_bounds=(z_min, z_max)` / `hem_x_bounds` + lissage tangentiel des boucles `e.is_boundary` avant `SOLIDIFY` / `SUBSURF`) qui **projette et aligne les sommets de bordure (`v.is_boundary`) sur des lignes d'ourlet lisses** (horizontales/verticales ou courbes paramétriques continues) et effectue 3–5 itérations de lissage 1D le long des arêtes de bordure.
     - Appliquer cette passe impérativement sur `Cloth_TabardChest`, `Cloth_TabardApron`, `Cloth_TabardGoldHem` (ourlet bas continu sans encoche cassée), `Cloth_ShortCape`, `Orc_Loincloth`, `Orc_ClanSash`, `Orc_FurMantle` et les bordures d'épaulières : **zéro triangle en dents de scie et zéro trou dans le pagne, le tabard ou la cape**.
     - Augmenter légèrement le dégagement radial (`offset`) des couches externes (`Cloth_TabardChest` `>= 0.028`, `Cloth_TabardApron` `>= 0.018`, `Armor_Pauldron_L/R` `>= 0.020`, `Orc_Loincloth` `>= 0.022`, `Orc_Bracers` `>= 0.016`) afin d'empêcher toute interpénétration noire du maillage inférieur lors des flexions de combat.
  2. **Proportions d'Orque Lourd, Col de Fourrure & Couperet Asymétrique de Grashnak (`build_grunt_highpoly`)** :
     - **Épaississement anatomique des jambes/mollets** : avant l'extraction des bottes/grèves/pagne, appliquer une expansion radiale douce autour de l'axe de chaque jambe (`x_leg ≈ ±0.16..0.21`, `z ∈ [0.10, 0.92]`) sur `body`, `tights` et `skirt` : **`×1.32` sur les cuisses (`z = 0.50..0.88`)** et **`×1.28` sur les mollets (`z = 0.14..0.46`)**, raccordée en `smoothstep` aux hanches et aux chevilles pour ancrer une carrure crédible de *Heavy Brawler*.
     - **Col de fourrure `Orc_FurMantle`** : étendre le prédicat frontal au cou (`|x| < 0.09`, `z ∈ [1.54, 1.71]`) et redresser la bordure inférieure pour **fermer à 100 % le trou noir au cou** ; renforcer la sculpture en mèches retombantes (`tuft` directionnel vertical `0.010–0.014 m`) et élargir le contraste de luminance dans `make_pbr_mat` pour `Fur_SnowWolf` (`To Min = 0.58, To Max = 1.10`, teinte base `#C8C2B6`) afin d'exploiter pleinement `faux_fur_geometric` et supprimer l'aspect plastique blanc uniforme.
     - **Couperet Orque asymétrique à simple tranchant (`cleaver_notch_deform`, L1001–1015)** : transformer `axe_2handed.fbx` en véritable couperet conforme à `CONCEPT_2D_GRUNT_NORTHERNER_APOSE.png` — **rabattre/aplatir l'aile arrière de la tête (`x` côté dos)** en un **dos épais émoussé non-bipenne** (`|x_back| <= 0.038 m`), et **élargir/courber l'unique lame avant massive** (`+35 %` d'envergure avant, ventre de fendoir incliné + 3 entailles de combat franches sur le seul tranchant avant).
  3. **Visage Konradin, Orientation Arme A-Pose & Mains Fermées de Combat (Konradin + Grashnak)** :
     - **Sourcils Konradin (L657)** : remplacer la bande rectangulaire brute par une arcade sourcilière affinée et plus étroite (`1.698 <= c.z <= 1.707`, courbe douce) sans blocs carrés.
     - **A-Pose sans clipping cuisse** : orienter l'épée de Konradin (`rot_deg` L817) et le couperet de Grashnak (`rot_deg` L1012) légèrement vers l'extérieur (ex. `rot_y` positif `+14°` au lieu de `-35°`) pour que la lame ne traverse jamais la cuisse en A-pose.
     - **Fermeture anatomique des mains** : replier les sommets des 4 doigts + pouce de la **main droite** autour du manche au niveau de `grip_pos` (prise ferme sans manche flottant) et fléchir légèrement les doigts de la **main gauche** en garde semi-fermée naturelle (fin de la main gauche orque figée en griffe tendue).

### 9.3 Correctif S3-3 — Suppression de l'Étranglement des Chevilles, du Pied Arrière `CROUCH` & de la Prise d'Arme (`rig_and_animate_fighters.py`)
- **Double Cause Racine Démontrée sous Blender `5.2.2 LTS` (Devoir de Contradiction)** :
  1. **Cause Racine Primaire — Torsion Axiale Parasite de `180°` dans `solve_leg_ik` (L717 & L724)** : La mesure directe des matrices de repos (`arm_data.bones[b].matrix_local`) prouve que `LeftUpperLeg`, `RightUpperLeg`, `LeftLowerLeg` et `RightLowerLeg` (`roll = 0°`, pointant vers `-Z`) possèdent en pose de repos un axe local **`+Z` pointant vers l'ARRIÈRE (`+Y = [0.105, +0.992, -0.069]`)** et un axe **`+X = [+0.990, -0.098, +0.105]`**, aligné avec `Hips` et `Foot` (`LeftFoot.X = [+0.971, ...]`). Or `solve_leg_ik()` appelle `_rot_from_y_and_hint(thigh_dir, pole)` (L717) et `_rot_from_y_and_hint(shin_dir, pole)` (L724) avec `pole` dirigé vers l'**AVANT (`-Y`)**, ce qui retourne `+Z` vers `-Y` et `+X` vers `-1` : soit une **torsion longitudinale de `180°` appliquée sur les cuisses et tibias à chaque frame**, tandis que `Hips` et `Foot` restent à `0°` ! Le mélange linéaire LBS à la jonction `LowerLeg` (`180°`) / `Foot` (`0°`) annule le rayon transverse ($\frac{1}{2} R(180^\circ) + \frac{1}{2} R(0^\circ) = 0$), provoquant l'**étranglement en aiguille sur les 8 poses des 2 combattants** et le retournement visible des grèves vers l'arrière du mollet !
     - Le même biais existe dans `solve_arm_ik` (L787 & L794) : passer `z_hint = Vector((0, 0, 1))` impose `~96°` de torsion à `LowerArm` (dont le `+Z` de repos vaut `[\mp 0.785, +0.610, -0.108]`) face à `Hand`, causant les pincements/trous aux épaules et poignets en `5H_ACT`/`2H_ACT`.
  2. **Cause Racine Secondaire — Discontinuité de poids `z < 0.08` (L480–487)** : La purge brutale `if g_pos[g].z < 0.08: w.pop(LowerLeg) -> Foot` introduit une rupture de continuité sur la tige de botte juste sous la cheville (`ankle_z = 0.105`).
- **Prescriptions déterministes dans [`rig_and_animate_fighters.py`](../../assets_pipeline/scripts/rig_and_animate_fighters.py)** :
  1. **Correction `solve_leg_ik` & `solve_arm_ik` (`0°` de torsion parasite)** :
     - Dans `solve_leg_ik` (L717 & L724), remplacer `+pole` par **`-pole`** :
       ```python
       r_upper = self._rot_from_y_and_hint(thigh_dir, -pole)
       r_lower = self._rot_from_y_and_hint(shin_dir, -pole)
       ```
       Vérifier qu'en pose neutre, le produit scalaire entre les axes `+X` de `LowerLeg` et `Foot` reste `> 0.90` (écart de twist `< 25°`, fin absolue du *candy-wrapper collapse* aux chevilles et hanches).
     - Dans `solve_arm_ik` (L787 & L794), remplacer le `z_hint = Vector((0, 0, 1))` fixe par un calcul *minimum-twist* dérivé du repère de repos de l'os (ex. `rest_dir.rotation_difference(target_dir).to_matrix() @ self.rest_arm_rot[bname]` ou projection du vecteur `self.rest_arm_rot[bname].col[2]` orthogonalisé) pour maintenir un flux continu `Shoulder -> UpperArm -> LowerArm -> Hand`.
  2. **Suppression de la coupure `z < 0.08` & cône continu `LowerLeg`/`Foot` (`assign_analytical_skin_weights`)** :
     - **Supprimer intégralement le bloc L480–487** (`z < 0.08 -> LowerLeg = 0`).
     - Élargir le cône d'influence et le blend continu `_smoothstep(0.04, 0.38, p.z)` entre `LowerLeg` et `Foot` sur **toute la botte (`z ∈ [0.04, 0.38]`)** (L325, L345–349) avant la passe de diffusion laplacienne finale, afin que la tige de botte conserve 100 % de son volume sur toutes les rotations de cheville.
     - Activer `mod_body.use_deform_preserve_volume = True` sur le modificateur `ARMATURE` Blender (L558) tout en garantissant des axes sans torsion pour le skinning LBS glTF dans Godot.
  3. **Correction Pose `crouch` Grashnak (L1001–1019)** :
     - Remonter `hips_off.z` de `-0.36` à **`-0.25`** (hauteur de bassin adaptée à `1.98 m` maintenant le genou arrière nettement au-dessus du sol, `z_knee >= 0.26 m`), rapprocher le pied arrière `foot_R = Vector((-0.28, 0.20, az + 0.030))` avec `pitch_R = 8.0` (ou appui talon/avant-pied naturel sans écrasement du tibia dans le sol).
  4. **Correction Pose `5H` Recovery Sir Konradin (`act_5H` / `fol_5H`, L1266–1288)** :
     - Modérer la flexion avant cumulée du buste (`hips_rot=(16.0, 0.0, 18.0)`, `spine=(12.0, 0.0, 6.0)`, `chest=(14.0, 0.0, 14.0)`, `upper_chest=(10.0, 0.0, 10.0)` au lieu de `76°` cumulés).
     - Dans `fol_5H`, relever la hauteur des mains (`hand_R = Vector((0.08, -0.68, 0.94 if is_orc else 0.88))`, `hand_L = Vector((0.16, -0.64, 0.92 if is_orc else 0.86))`) et relever l'angle poignet/épée **`hand_rot_R = (-78.0, 28.0, 22.0)`** (au lieu de `(-30.0, 18.0, 15.0)` qui plantait la pointe `0.97 m` sous la garde à `z = -0.22 m`). Critère mathématique vérifiable : pointe de lame strictement **`Y >= 0.35 m`** (zéro traversée du dallage `Y = 0` en `ACTIVE` et `RECOVERY`).

### 9.4 Correctif S3-4 — Game Feel In-Game & Captures `06` / `09` (`wesnoth_stylized_pbr.gdshader`, `MainArenaController.gd`, `CombatVFXManager.gd`, `capture_qa_evidence.gd`)
1. **Hit Flash calibré (`hit_flash_alpha <= 0.32`) — Fin de l'effet « fantôme blanc opaque »** :
   - Dans [`wesnoth_stylized_pbr.gdshader`](../../game/shaders/wesnoth_stylized_pbr.gdshader) (L71–74), plafonner strictement le mélange albédo à **`<= 0.32`** et limiter l'émission au liséré Fresnel afin de préserver les volumes, armures et visages du défenseur à l'impact :
     ```glsl
     if (hit_flash_intensity > 0.001) {
         float flash_alpha = clamp(hit_flash_intensity * 0.30, 0.0, 0.32);
         base_albedo = mix(base_albedo, hit_flash_color.rgb, flash_alpha);
         emission_accum += hit_flash_color.rgb * flash_alpha * (0.35 + 0.90 * fresnel);
     }
     ```
   - Vérifier également dans [`MainArenaController.gd`](../../game/scripts/main/MainArenaController.gd) (L712–715, L949–970) que `_p1_hit_flash` / `_p2_hit_flash` restent bornés dans `[0.0, 1.0]` avec décroissance rapide (`delta * 10.0`).
2. **Ruban de Slash Trail affiné (25 % distaux de la lame, alpha `0.55`, arc courbé)** :
   - Dans [`CombatVFXManager.gd`](../../game/scripts/visual/CombatVFXManager.gd) (L26–29, L139, L369–389) et [`MainArenaController.gd`](../../game/scripts/main/MainArenaController.gd) (L48–51) :
     - Porter `TRAIL_RIBBON_INNER_BLEND` de `0.55` à **`0.75`** afin que la largeur du ruban soit strictement limitée aux **25 % distaux de la lame** (ne masque jamais les visages ni les torses).
     - Abaisser l'alpha du trail de `0.85` à **`0.55`** (`FIGHTER_TRAIL_COLORS` et `DEFAULT_*_TRAIL`) et ramener les composantes RGB HDR sous `1.05` pour éviter la saturation laiteuse sous ACES.
     - Dans `_rebuild_trail_mesh`, subdiviser la trajectoire en **`>= 6` segments interpolés (arc quadratique / Catmull-Rom)** avec effilage de largeur (`0 %` en queue $\rightarrow$ `100 %` au fil de lame) pour supprimer définitivement l'artefact de grand triangle bleu plat.
3. **Scénario `06` (`v1_1_evidence_06_closeup_3d_fighters_pbr.png`) — Espacement `-1.10 m / +1.10 m` sans collision d'armes** :
   - **Rectification d'unités vérifiée (`FighterAnimator3D.gd` L16 & L133)** : la conversion moteur est `FIXED_TO_METERS = 0.001` (`1000` unités logiques $= 1.00\text{ m}$). L'ancien écart Stage #2 `pos_x = -680 / +680` (`-0.68 m / +0.68 m`) provoquait l'enchevêtrement frontal des armes de `1.18 m` *(et un écart de `-260 / +260` fusionnerait les deux combattants à `0.52 m`)*.
   - **Prescription exacte dans [`capture_qa_evidence.gd`](../../game/tests/capture_qa_evidence.gd) (L168–178)** : placer les deux combattants à **`-1.10 m / +1.10 m`**, soit **`pos_x = -1100 / +1100`** (séparation nette de `2.20 m`, zéro collision d'épée/couperet), et recalibrer la caméra de gros plan (`fov = 26.0`, `global_position = Vector3(0.0, 1.38, 4.35)`, `look_at(Vector3(0.0, 1.24, 0.0), Vector3.UP)`) pour exposer nettement les visages, le blason du Sceptre de Feu, la fourrure, le couperet et les matériaux PBR 2K.
4. **Scénario `09` (`v1_1_evidence_09_startup_active_recovery_sequence.png`) & Preuve Locomotion (`ADR-004` §3.2)** :
   - **Cadrage strictement fixe sur les 3 panneaux `STARTUP -> ACTIVE -> RECOVERY`** : figer la caméra (`cam.set_process(false)` après `snap_to_targets()` initial avant lancement du `5H`) et réutiliser un **centre de recadrage horizontal unique (`fixed_crop_cx`)** pour les 3 panneaux afin d'éliminer tout décalage de décor entre les vignettes et prouver objectivement l'ancrage des pieds au sol.
   - **Panneau 3 (`RECOVERY`) propre après fin du Hit Spark** : avancer suffisamment de frames de recovery / temps VFX (`elapsed >= spark.duration`, ex. `>= 16` frames de rendu ou `vfx._update_sparks(0.30)`) pour garantir l'extinction totale du Hit Spark et du Hit Flash en panneau 3, avec l'épée clairement au-dessus du dallage (`Y >= 0.35 m`).
   - **Complément `locomotion_fluidity` (`ADR-004` §3.2)** : ajouter dans `capture_qa_evidence.gd` une planche multi-frames `v1_1_evidence_10_locomotion_walk_cycle.png` (3–4 instants de `walk_fwd` / `walk_back` à caméra fixe avec relevé console des coordonnées pieds) pour permettre au juge `qa-animation-gamefeel` de valider `locomotion_fluidity >= 12.0/20`.

### 9.5 Critères de Sortie Obligatoires pour Homologation Build Stage #3 (`v1.1-S3`)
| Verrou Stage #3 | Critère Mesurable | Responsable |
| :--- | :--- | :--- |
| **Cache Godot Sync (`S3-1`)** | `godot_console.exe --headless --path game --import` exécuté ; `mtime(.godot/imported/*.scn)` et `char_*_BaseColor.png` $\ge$ `mtime(*.glb)` | `dev-build-integrator` |
| **Topologie & Silhouette (`S3-2`)** | 0 bord en dents de scie sur tabard/cape/pagne ; 0 trou cou fourrure ; jambes Orque épaissies (`×1.32`/`×1.28`) ; couperet asymétrique simple tranchant ; mains fermées sur manche | `dev-character-artist` |
| **Rigging & Poses (`S3-3`)** | 0° de twist cheville (`-pole` dans `solve_leg_ik`) + blend continu `z ∈ [0.04, 0.38]` (0 étranglement aiguille sur les 8 poses) ; pied arrière Grunt sain en `crouch` ; pointe épée `5H` recovery `Y >= 0.35 m` | `dev-rigging-animation` |
| **Game Feel & Preuves (`S3-4`)** | `hit_flash_alpha <= 0.32` (0 fantôme blanc) ; Slash Trail `25 %` distal & `alpha = 0.55` courbé ; `06` à `pos_x = -1100/+1100` (`±1.10 m`) ; `09` cadrage fixe + panneau 3 sans spark ; preuve `walk_fwd`/`walk_back` | `dev-techart-shaders-vfx`, `dev-build-integrator` |

---

## 10. Addendum Correctif Final Stage 4 (v1.1-S4 — Homologation Visuelle >= 12/20)

Au **Build Stage #3 (`v1.1`)**, **4 domaines QA sur 5 sont homologués PASS** (`technical = 20/20`, `gameplay = 14.0/20`, `audio_ux = 12.5/20`, `animation = 12.0/20`). Seul le domaine **`visual` (`9.5 / 20`, +4.0 pts vs Stage #2)** reste en Veto ciblé (**`PAG-VETO-V11-S3-VISUAL`**), à seulement **`+2.5 pts`** du seuil Vertical Slice `ADR-004` (`>= 12.0 / 20`), avec pour critère limitant `wesnoth_lore_fidelity = 9.5/20` (suivi de `mesh_topology_fidelity = 10.0/20` et `visual_polish_coherence = 10.5/20`).

En application de l'**Invariant 5 (Coresponsabilité Solidaire du Pôle Veille)** et après audit forensique croisé du rapport [`QA_VISUAL_V1_1.md`](../../studio/qa/reports/QA_VISUAL_V1_1.md) (§9–§12), des captures Vulkan (`02`, `04`, `06`, `09`), des rendus Blender (`*_front.png`) et du code source (`build_stage_weldyn_courtyard.py`, `prepare_weldyn_pbr_textures.py`, `build_fighters_blender.py`, `wesnoth_stage_pbr.gdshader`, `wesnoth_stylized_pbr.gdshader`, `MainArenaController.gd`, `capture_qa_evidence.gd`), `veille-3d-assets-animation` promulgue les **4 correctifs chirurgicaux obligatoires** pour le **Build Stage #4 (`v1.1-S4`)**.

### 10.1 Correctif S4-1 — Bannières Royales de Weldyn Visibles & Flammes Organiques des Braseros (`build_stage_weldyn_courtyard.py`, `prepare_weldyn_pbr_textures.py`, `wesnoth_stage_pbr.gdshader`, `MainArenaController.gd`)
1. **Rendre les 4 Bannières Royales de Weldyn 100 % visibles face caméra (Priorité P0 — `wesnoth_lore_fidelity`)** :
   - **Double cause racine prouvée dans le code** :
     * Dans [`build_stage_weldyn_courtyard.py`](../../assets_pipeline/scripts/build_stage_weldyn_courtyard.py) (L556), le quad `[grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]]` engendre par règle de la main droite une normale Blender `+Y` (`(+X) × (-Z)`), qui devient **`-Z` `(0.0, 0.025, -0.999)`** en glTF Y-up (dos à la caméra !). De plus, `create_mesh_object` (L110) appelle `recalc_face_normals` sur une nappe ouverte non fermée.
     * Dans [`MainArenaController.gd`](../../game/scripts/main/MainArenaController.gd) (L442–466), `_apply_stage_shader()` remplace `Mat_Weldyn_Royal_Banner` (`doubleSided: true`) par [`wesnoth_stage_pbr.gdshader`](../../game/shaders/wesnoth_stage_pbr.gdshader) (L2) qui impose **`cull_back`** — éliminant 100 % des 4 bannières !
   - **Prescriptions impératives (défense en profondeur sur 2 couches)** :
     * **Côté Blender (`build_stage_weldyn_courtyard.py`, L532–567)** : inverser l'ordre d'enroulement de `Plan1_Royal_Banners` en `[grid[r][c], grid[r + 1][c], grid[r + 1][c + 1], grid[r][c + 1]]` (avec UVs appariés pour conserver l'emblème du Sceptre de Feu à l'endroit, `U=0` gauche $\rightarrow$ `U=1` droite, `V=1` haut $\rightarrow$ `V=0` bas), vérifier explicitement que la normale moyenne pointe vers **`-Y` Blender (`+Z` glTF)**, **ET/OU** solidifier la nappe en double-face réelle (`SOLIDIFY`, `thickness = 0.014 m`, `offset = 0.0`, `use_rim = True`) sans inverser les normales avant export.
     * **Côté Godot (`wesnoth_stage_pbr.gdshader` L2 & `MainArenaController.gd` L448–465)** : activer **`cull_disabled`** dans `wesnoth_stage_pbr.gdshader` (ou via variante shader double-face dédiée lorsque `bm.cull_mode == BaseMaterial3D.CULL_DISABLED` / mesh `Plan1_Royal_Banners`) afin qu'aucune bannière ne puisse jamais être cullée ; modérer légèrement `bg_desaturation` (`<= 0.30`) et `atmospheric_blend` (`<= 0.20`) sur les bannières pour que le bleu royal `#1E3F7A` et le Sceptre de Feu doré `#D4AF37` soient nettement lisibles derrière les combattants tout en respectant le *Value Blocking* `ADR-004`.
2. **Remplacer les flammes pyramides facettées par des langues de flammes organiques (`Plan1_Brazier_Flames`)** :
   - **Cause racine prouvée** : `build_stage_weldyn_courtyard.py` (L487–500) construit des cônes verticaux rigides à 4 anneaux et 8 segments (`add_lathe_profile`), texturés par un lit de braises radial uniforme (`prepare_weldyn_pbr_textures.py` L316–338) surexposé à `emission_strength = 3.2` (L660), produisant sous ACES des pyramides jaune pâle origami.
   - **Prescriptions impératives** :
     * Remplacer les cônes droits de `Plan1_Brazier_Flames` (L487–500) par un bouquet de **7 à 9 langues de flammes courbes asymétriques** construites sur 7–8 anneaux verticaux (`12–14` segments), avec **courbure sinusoïdale en S** (décalage latéral `dx/dy` progressif selon la hauteur + légère torsion angulaire + effilage organique en pointe), passées en **`SUBSURF` (niveau 1)** + **`smooth = True`** (`use_smooth = True`, zéro arête facettée).
     * Mapper la coordonnée `UV.y` (`V ∈ [0.0, 1.0]`) de la base à la pointe de chaque langue sur un **dégradé émissif chaud `#FF6A00` (base ambre-orangée) $\rightarrow$ `#FF9A1F` (corps) $\rightarrow$ `#FFD86B` (pointe dorée lumineuse)** (dans `prepare_weldyn_pbr_textures.py` `build_brazier_embers()` ou via dégradé vertical dédié sur `brazier_embers_BaseColor.png`), et calibrer `emission_strength` dans `[1.65, 2.00]` (au lieu de `3.2`) afin que le tonemapping ACES préserve la richesse du dégradé sans écrasement blanc-jaune.

### 10.2 Correctif S4-2 — Polissage Final Grashnak & Sir Konradin (`build_fighters_blender.py`)
1. **Grashnak Brise-Crâne (`build_grunt_highpoly`, L955–1173)** :
   - **Fermeture du clipping au coude gauche (`Orc_Pauldron_L` L1064–1068 & `Orc_Bracers` L1078–1082)** :
     * En pose de combat (`06`), le chevauchement irrégulier entre `Orc_Pauldron_L` (`x ∈ [0.21, 0.48], z >= 1.38`) et `Orc_Bracers` (`abs(x) ∈ [0.36, 0.60], offset = 0.018`) ouvre une brèche anguleuse au pli du coude gauche.
     * **Prescription** : augmenter l'offset et l'épaisseur de `Orc_Bracers` (`offset = 0.025`, `solidify = 0.012`) et de `Orc_Pauldron_L` (`offset = 0.032`, `solidify = 0.016`), tout en dégageant proprement l'articulation du coude (`Orc_Pauldron_L` arrêté nettement sur le biceps supérieur `x <= 0.43, z >= 1.41` et `Orc_Bracers` couvrant proprement l'avant-bras avec bord arrondi sans fente) afin d'éliminer à 100 % le clipping/entaille noire visible sur `06`.
   - **Refonte du manteau de fourrure `Orc_FurMantle` (L978–981, L1041–1054)** :
     * **Cause racine** : coupe horizontale droite à `z = 1.54` avec `offset = 0.024` uniforme (générant une plaque rectangulaire flottante et une fente noire pectorale), micro-relief de `5 mm` écrasé par `smooth_iters = 2`, et albédo `#C8C2B6` + `edge_wear = #DCDAD3` quasi blanc plat.
     * **Prescription** :
       - Passer à une **géométrie en touffes de fourrure sculptées** (`subdivide = 2` appliqué **avant** la déformation directionnelle des mèches retombantes d'amplitude `0.012–0.022 m` + ourlet inférieur dentelé/organique en mèches `z_hem(x)` non rectiligne, `smooth_iters <= 1`).
       - **Éliminer la fente noire pectorale et les 2 micro-trous du cou** : rabattre progressivement l'`offset` du bord inférieur frontal (`y < -0.02` près de `z_hem`) jusqu'à `0.004 m` pour plaquer la fourrure contre les pectoraux sans interstice d'ombre, et ajuster le col supérieur contre la nuque/gorge.
       - **Texture fourrure gris-loup `#B5AFA4 -> #5E584F`** : recalibrer `Fur_SnowWolf` sur une teinte gris-loup nuancée (`#9B958A` base, pointes `#B5AFA4`, creux sous-poil `#5E584F`, `tex_contrast_range = (0.40, 1.15)` + stries directionnelles verticales de poils et `bump_strength = 0.55`).
   - **Détails & lanières du pagne (`Orc_Loincloth`, `Orc_ClanSash`, L1085–1104)** :
     * Supprimer l'aspect « ovale rouge collé sur cuir lisse » : ajouter des **lanières/bandes de cuir croisées ou bordures renforcées** (`offset = 0.027`) + **rivets métalliques** (`make_studded_rivets_from_shell` sur `Orc_Belt` et le pourtour de `Orc_Loincloth`), et remplacer la pastille ovale `Orc_ClanSash` par un véritable **pan d'étoffe cramoisi drapé** descendant légèrement sous l'ourlet (`z ∈ [0.68, 1.08]`) avec plis verticaux marqués.
   - **Affinage du couperet asymétrique (`cleaver_notch_deform`, L1131–1154)** :
     * **Cause racine** : le seuillage `v.co.z < -0.50` laissait intact l'éperon dorsal supérieur de `axe_2handed.fbx` et l'épaisseur `v.co.y` restait massive.
     * **Prescription** : étendre la zone de déformation dès **`v.co.z < -0.38`**, aplatir intégralement le dos en échine émoussée droite (**zéro éperon dorsal** : `v.co.x < -0.024 -> -0.024`), amincir la section de la lame vers le tranchant avant (`v.co.y *= 0.55` pour `v.co.x > 0.08`) et sculpter un profil de couperet asymétrique plus élancé avec 3 entailles nettes sur le seul tranchant avant.
2. **Sir Konradin d'Elensefar (`build_swordsman_highpoly`, L718–952)** :
   - **Suppression définitive de la bavure brune en bas des grèves argentées (`Leather_Boots` L901–908 vs `Armor_Greaves` L896–900 & `body` L765)** :
     * **Cause racine prouvée** : `Leather_Boots` montait jusqu'à `z = 0.42` avec un rayon externe `offset 0.015 + solidify 0.012 = 0.027 m`, traversant `Armor_Greaves` (`0.14 <= z <= 0.57`, rayon `0.014 + 0.008 = 0.022 m`) sur toute la zone `z ∈ [0.14, 0.42]` (aggravé par `body` en cuir jusqu'à `c.z <= 0.38` et `cage_extrusion = 0.045` au baking Cycles !).
     * **Prescription** : établir une **transition `z` propre et étanche** entre botte brune et grève acier :
       - Arrêter `Leather_Boots` proprement à la cheville (**`0.0 <= z <= 0.205`**) et limiter le matériau cuir sur `body` à **`c.z <= 0.195`** (`L765`).
       - Démarrer `Armor_Greaves` à **`0.190 <= z <= 0.570`** avec **`offset = 0.020, solidify = 0.009`** (strictement à l'extérieur du haut de botte à la jonction `z = 0.19..0.205`, zéro matière brune au-dessus de `z = 0.205`).
       - Réduire `scene.render.bake.cage_extrusion` de `0.045` à **`0.024`** (`bake_maps_cycles_cpu`, L1273) afin d'empêcher tout débordement de rayon Cycles entre matériaux adjacents.
   - **Unification du bas du tabard en pointe royale en V (`Cloth_TabardApron` L835–846)** :
     * **Cause racine prouvée** : l'exclusion `and not (z < 0.86 and abs(x) < 0.028 and y < 0.0)` (L837 & L844) découpait le bas du tabard en short bilobé à 2 pastilles dorées.
     * **Prescription** : supprimer cette fente centrale sur `Cloth_TabardApron` et `Cloth_TabardGoldHem` ; découper le pan avant (`y < 0.0`) selon un **contour en pointe V continu** (`z >= 0.64 + 0.72 * abs(x)` jusqu'au sommet central `(x=0, z=0.64)`), souligné par un galon doré continu en chevron V (`0.64 + 0.72 * abs(x) <= z <= 0.675 + 0.72 * abs(x)`).
   - **Netteté & contraste du visage (L744–780, `Armor_HalfHelm` L798–802)** :
     * Réchauffer `Skin_Human` (`#C6906F`, micro-variation de teint/ombre sous les arcades et les joues au lieu d'un `#CFA184` cireux plat), ajouter un **contour fin de paupière supérieure/cils** (`#4E3224`) encadrant l'orbite et une teinte de lèvres naturelle (`#A46856`), agrandir/contraster l'iris bleu-acier sombre (`#1B304A`) + pupille foncée (`#12161D`) sur `mh_l_eye`/`mh_r_eye` (`min_ey + 0.0062`), et affiner légèrement le déport latéral des coques d'oreilles de `Armor_HalfHelm` (`offset = 0.010` pour `|x| > 0.065, z < 1.72`).

### 10.3 Correctif S4-3 — Cadrage `06` & Flashs Linéaires Maîtrisés (`capture_qa_evidence.gd`, `wesnoth_stylized_pbr.gdshader`, `MainArenaController.gd`)
1. **Scénario `06` (`v1_1_evidence_06_closeup_3d_fighters_pbr.png`) — Zéro croisement d'armes** :
   - Dans [`capture_qa_evidence.gd`](../../game/tests/capture_qa_evidence.gd) (L173–182), porter l'espacement de `pos_x = -950 / +950` à **`pos_x = -1200 / +1200`** (`±1.20 m`, séparation de `2.40 m` garantissant **0 croisement** entre l'épée de Konradin et le couperet de Grashnak) et reculer légèrement la caméra gros plan à **`cam.global_position = Vector3(0.0, 1.36, 4.55)`** (`fov = 26.0`, `look_at(Vector3(0.0, 1.24, 0.0), Vector3.UP)`) pour offrir une lecture plein cadre des visages, blason, fourrure, couperet et bannières royales en fond.
2. **Plafonnement linéaire strict du Hit Flash (`09` P2) et du Guard Flash (`04`)** :
   - **Cause racine prouvée (`wesnoth_stylized_pbr.gdshader` L56–60 & L80–84)** : en espace linéaire, un `mix` albédo à `0.30` vers un blanc/bleu lumineux + une émission plate de `0.105` (Hit) à `0.28` (Guard) rehausse de plus de `+100 %` en sRGB les matériaux sombres (bottes, peau olive, visage), créant le voile beige (`09` P2) et le lavage bleu lumineux du visage (`04`).
   - **Prescription normative dans [`wesnoth_stylized_pbr.gdshader`](../../game/shaders/wesnoth_stylized_pbr.gdshader)** : imposer **`albedo_mix <= 0.14`** et **émission plate `<= 0.08`** sur **Hit Flash** ET **Guard Flash**, en confiant l'essentiel de la lisibilité au **contour Fresnel rasant** et aux VFX (Hit/Block Sparks) :
     ```glsl
     // Guard / Block state tint & shield rim sheen (albedo_mix <= 0.14, flat_emission <= 0.08 — 0 lavage visage).
     float guard_weight = clamp(guard_tint.a + guard_flash_intensity, 0.0, 1.0);
     if (guard_weight > 0.001) {
         float guard_albedo_mix = clamp(guard_weight * 0.14, 0.0, 0.14);
         base_albedo = mix(base_albedo, guard_tint.rgb, guard_albedo_mix);
         emission_accum += guard_tint.rgb * guard_weight * (0.07 + 0.85 * fresnel);
     }
     ...
     // Crisp hit-confirm flash calibrated in linear space (albedo_mix <= 0.14, flat_emission <= 0.08).
     if (hit_flash_intensity > 0.001) {
         float flash_alpha = clamp(hit_flash_intensity * 0.14, 0.0, 0.14);
         base_albedo = mix(base_albedo, hit_flash_color.rgb, flash_alpha);
         emission_accum += hit_flash_color.rgb * (clamp(hit_flash_intensity * 0.07, 0.0, 0.08) + flash_alpha * 1.15 * fresnel);
     }
     ```
   - Dans [`MainArenaController.gd`](../../game/scripts/main/MainArenaController.gd) (L965), ramener `guard_alpha` en garde soutenue de `0.25` à **`0.16`** (garantissant un flash de garde net sans voiler le visage de Konradin sur `04`).

### 10.4 Correctif S4-4 — Chaîne d'Export Complète & Sync Cache Godot Obligatoire
Après application des correctifs S4-1 à S4-3, le Pôle 2 (`dev-environment-prop-artist`, `dev-character-artist`, `dev-rigging-animation`, `dev-techart-shaders-vfx`, `dev-build-integrator`) **DOIT** exécuter dans l'ordre exact :
1. Régénération stage : `prepare_weldyn_pbr_textures.py` (si dégradé flammes mis à jour) $\rightarrow$ `build_stage_weldyn_courtyard.py` $\rightarrow$ copie `stage_weldyn_courtyard.glb` dans `game/assets/stages/`.
2. Régénération combattants + re-rigging : `build_fighters_blender.py --fighter both` $\rightarrow$ **`rig_and_animate_fighters.py`** $\rightarrow$ copie `char_swordsman_weldyn.glb` & `char_grunt_northerner.glb` dans `game/assets/characters/`.
3. **Synchronisation obligatoire du cache Godot avant toute capture QA** :
   ```powershell
   godot_console.exe --headless --path "D:\dev\wesnoth-fighters\game" --import
   ```
   avec contrôle d'horodatage `mtime(.godot/imported/*.scn)` et `mtime(textures extraites)` $\ge$ `mtime(*.glb)`, puis recapture des 10 preuves Vulkan `1920x1080` (`capture_qa_evidence.gd`).

### 10.5 Critères de Sortie Obligatoires pour Homologation Finale (`v1.1-S4` $\ge 12.0/20$)
| Verrou Stage #4 | Critère Mesurable sur Preuves Vulkan (`02`–`10`) & Blender | Responsable |
| :--- | :--- | :--- |
| **Bannières & Braseros (`S4-1`)** | **4 / 4 Bannières Royales bleu/or visibles** sur `02`–`10` (normales `+Z` / double-face + `cull_disabled`) ; flammes courbes lissées à dégradé émissif `#FF6A00 -> #FFD86B` (0 pyramide facettée) | `dev-environment-prop-artist`, `dev-techart-shaders-vfx` |
| **Polissage Combattants (`S4-2`)** | Grashnak : 0 clipping coude gauche (`06`), fourrure sculptée gris-loup `#B5AFA4 -> #5E584F` sans plaque blanche ni fente noire pectorale, pagne détaillé à lanières/rivets, couperet asymétrique sans éperon dorsal ; Konradin : 0 bavure brune sur grèves argentées (`z <= 0.205` vs `>= 0.190`), tabard unifié en pointe V sans fente brute, visage/iris contrastés | `dev-character-artist`, `dev-rigging-animation` |
| **Cadrage `06` & Flashs (`S4-3`)** | `06` à `pos_x = -1200/+1200` (`±1.20 m`, 0 croisement épée/couperet) ; `albedo_mix <= 0.14` et émission plate `<= 0.08` sur Hit Flash (`09` P2) et Guard Flash (`04`, visage net) | `dev-techart-shaders-vfx`, `dev-build-integrator` |
| **Sync Cache Godot (`S4-4`)** | `godot_console.exe --headless --path game --import` exécuté post-export ; tous `.godot/imported/*.scn` postérieurs aux `.glb` Stage #4 | `dev-build-integrator` |



