# 🎨 BIBLE DE DIRECTION ARTISTIQUE — WESNOTH FIGHTERS `v1.1`

> **Statut** : Référentiel Souverain de Production Visuelle (`PHASE_2_SPEC_AND_CONCEPT`)  
> **Auteur** : `dev-art-director-concept` (Pôle 2 — Production de Jeu)  
> **Ticket PAG** : `PAG-V11-LORE-CONCEPT-01`  
> **Sources Normatives** : `ADR-001` (Moteur & LookDev), `ADR-002` (Pipeline 3D & Animations), `ADR-004` (Étalon FGC AAA), [`docs/lore/LORE_BIBLE_V1_1.md`](../lore/LORE_BIBLE_V1_1.md)

---

## 1. VISION ARTISTIQUE & PILIERS ESTHÉTIQUES

**Wesnoth Fighters `v1.1`** marie la gravité martiale de *The Battle for Wesnoth* (acier trempé, héraldique médiévale-fantastique, brutalité clanique des Terres du Nord) à la **lisibilité chirurgicale des jeux de combat 2.5D AAA** (*Granblue Fantasy Versus: Rising*, *Street Fighter 6*, *Soulcalibur VI*, *Guilty Gear Strive*).

### 1.1 Règle d'Or — « Zéro Impro en 3D »
Aucun personnage, aucune arme et aucun élément d'arène n'entre en modélisation ou texturing sans validation stricte par rapport aux **planches Concept Art 2D Turnaround** et aux **seuils PBR / Value Blocking** de la présente Bible :
- `assets_pipeline/concepts/CONCEPT_2D_SWORDSMAN_WELDYN_APOSE.png`
- `assets_pipeline/concepts/CONCEPT_2D_GRUNT_NORTHERNER_APOSE.png`
- `assets_pipeline/concepts/CONCEPT_2D_STAGE_WELDYN_COURTYARD.png`

### 1.2 Architecture Visuelle Conforme aux ADR
| Décision | Référentiel Technique Imposé | Contrainte Artistique Directe |
| :--- | :--- | :--- |
| **ADR-001** | Godot 4.7.2 Forward+ (Vulkan) — **PBR Stylisé Fantasy** (`18.68/20`) | Pas de cel-shading plat ni de photoréalisme bruyant ; matières nobles lues par l'éclairage 3-points, le *Rim Fresnel* et le tonemapping `ACES Filmic`. |
| **ADR-001** | Textures ORM packées (`R=AO`, `G=Roughness`, `B=Metallic`), `<= 2048x2048`, BPTC | Micro-détails maîtrisés, zéro bruit haute fréquence dans l'albédo ; l'AO sculptée dans `R` renforce la séparation des pièces d'armure. |
| **ADR-001** | Budget VRAM scène `<= 2.5 Go` (RTX 2060 6 Go) — **Zéro `SDFGI`/`VoxelGI`** | Éclairage maîtrisé (Directionnel + Spot/Omni ciblés + ReflectionProbe/Lightmap statiques légères). |
| **ADR-002** | Pipeline Hybride Pro (`18.20/20`) — **Zéro primitive BMesh** | Base anatomique quad CC0 + armures/armes TRELLIS.2 MIT / Kitbashing CC0 + retopologie `15 000 – 35 000` tris/combattant, UV `margin >= 4 px`, baking High->Low Cycles CPU. |
| **ADR-002** | Rigging & Mocap (`18.40/20`) — Quaternius UAL + Mixamo + `SkeletonProfileHumanoid` | Épaules dégagées pour éviter l'écrasement au skinning ; capes courtes et pagnes ne masquant jamais l'animation des jambes. |
| **ADR-004** | Caméra 2.5D FOV étroit quasi-orthographique — Combattant à `40–50 %` hauteur écran | Silhouettes lues en vue latérale 2.5D ; *Value Blocking* strict entre le plan `Z=0` et le fond crépusculaire de Weldyn. |

---

## 2. RÈGLES UNIVERSELLES DE PROPORTIONS, TEXTURES & CALIBRATION PBR

### 2.1 Proportions Héroïques & Lisibilité de Combat (FGC)
1. **Proportions canoniques** :
   - Archétype humain chevaleresque : **`7.8` têtes** (canon héroïque `7.5–8` têtes), taille fine marquée par le ceinturon, épaules structurées pour une lecture nette de l'orientation du torse (garde ouverte vs garde fermée).
   - Archétype orque massif : carrure trapue et voûtée vers l'avant (hauteur apparente en posture de combat légèrement inférieure à l'épéiste, mais **largeur d'épaules ~1.35x supérieure**), centre de gravité bas, avant-bras épais pour amplifier la lecture des coups lourds.
2. **Test de Silhouette Noire (*Silhouette Test*)** :
   - Sur un rendu unicolore noir sur fond blanc à la distance caméra FGC (`45 %` hauteur écran), chaque combattant doit rester identifiable instantanément :
     - *Sir Konradin* : profil vertical élancé, cimier/heaume ou tête dégagée, spallières nettes, fourreau et longue lame rectiligne bien séparée du torse.
     - *Grashnak* : profil massif brisé par les pointes des spallières fer noir, la fourrure hérissée aux épaules, la posture voûtée et le large fer cranté de la hache-couperet.
3. **Interdiction des obstacles de lisibilité** :
   - Aucune cape dépassant la **mi-cuisse** en vue de combat : les genoux, tibias, appuis au sol et gardes basses (`2LK`, balayettes, coups bas) doivent demeurer **100 % visibles** sous tous les angles de la caméra 2.5D.
   - Armes surdimensionnées de manière mesurée (`+10 %` à `+15 %` d'épaisseur de silhouette de lame/tranchant par rapport au réalisme historique) pour assurer la lisibilité sur écran 1080p lors des frames *Startup / Active / Recovery*.

### 2.2 Calibration Stricte des Valeurs PBR (Espace sRGB & Linear)
Sous tonemapping **`ACES Filmic`**, les extrêmes d'albédo cassent la réponse lumineuse (noirs bouchés illisibles ou blancs écrêtés détruisant le *Rim Light*).

| Paramètre PBR | Règle Studio `v1.1` | Justification Technique |
| :--- | :--- | :--- |
| **Albédo (`BaseColor`)** | Strictement borné à **`30–220` sRGB** (`#1E1E1E` à `#DCDCDC` en luminance) | Évite l'écrasement des ombres et la saturation ACES ; laisse de la marge aux spéculaires, *Rim Lights* et VFX d'impact. |
| **Roughness (`ORM.G`)** | Plages différenciées par matériau (jamais uniforme sur tout un personnage) | Crée un contraste de brillance entre métal poli (`0.18–0.30`), métal forgé (`0.42–0.50`), peau (`0.55–0.62`), cuir (`0.68–0.75`), tissu/fourrure (`0.78–0.90`). |
| **Metallic (`ORM.B`)** | Binaire franc : **`0.00`** (diélectriques) ou **`0.85–0.95`** (métaux) | Proscrit les valeurs intermédiaires boueuses (`0.3–0.6`), sauf zones de transition masque rouille/saleté très fines. |
| **AO (`ORM.R`)** | Baked High->Low (Cycles CPU Blender 5.2.2) multipliée à `0.35–0.55` | Ancrage visuel des plaques d'armure, sangles et plis sans noircir excessivement les zones mobiles. |
| **Normal Map** | Tangent-space OpenGL (`+Y`), bake High->Low sans artefacts de cage | Biseaux (*bevels*) de plaques et crans d'armes suffisamment doux pour capter les reflets spéculaires. |

### 2.3 Budgets Topologie, Textures & *Texel Density*
| Actif | Polycount Cible | Textures & Format | Texel Density Cible |
| :--- | :--- | :--- | :--- |
| **Combattant (Corps + Armure + Arme)** | `15 000 – 35 000` triangles (cible `~24 000–28 000` tris) | Max `2048x2048` ORM/Albedo/Normal (BPTC), `margin >= 4 px` | `~10.24 px/cm` (`1024 px/m`), priorité tête/torse/arme (`1.2x` vs bottes `0.85x`) |
| **Arme Principale (si texture dédiée)** | `1 500 – 4 000` triangles | `1024x1024` ORM/Albedo/Normal (BPTC) | `>= 10.24 px/cm` pour lecture des entailles et du tranchant |
| **Arène (`stage_weldyn_courtyard`)** | Budget global scène fluide `60 FPS` sur RTX 2060 (`< 16.66 ms`) | `1024x1024` à `2048x2048` tilables CC0 (Poly Haven / AmbientCG, BPTC) | Plan `Z=0` : `~5.12 px/cm` ; Plan moyen : `~2.56–3.84 px/cm` ; Fond : `~1.28 px/cm` |

---

## 3. FICHES LOOKDEV & PALETTES COULEURS EXACTES

### 3.1 Combattant 1 — `swordsman_weldyn` (*Sir Konradin d'Elensefar*, Épéiste Loyaliste de Weldyn)
*Référence Concept 2D* : `assets_pipeline/concepts/CONCEPT_2D_SWORDSMAN_WELDYN_APOSE.png`

#### Identité Visuelle & Proportions
- **Archétype** : Chevalier Loyaliste discipliné de la garde de Weldyn.
- **Stature** : **`7.8` têtes** (environ `1.82 m` en unités monde Godot), torse droit, posture haute et alerte.
- **Silhouette clé** : Plaques d'épaule nettement détachées du cou, taille cintrée par un ceinturon de cuir armorié, tabard fendu à l'avant et sur les côtés pour libérer les hanches, **cape courte s'arrêtant impérativement à mi-cuisse** (zéro occlusion des genoux/jambes), épée longue bâtarde tenue de manière lisible devant/à côté du buste.

#### Nuancier Hexadécimal & Calibration PBR (`30–220 sRGB`)
| Matériau / Zone | Hex Exact | sRGB `(R, G, B)` | Roughness (`ORM.G`) | Metallic (`ORM.B`) | Directives de Surfacing PBR Stylisé |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Acier poli satiné** (plastron, spallières, grèves, gantelets) | **`#A8B2BD`** | `(168, 178, 189)` | **`0.28`** (`0.22–0.34`) | **`0.90`** | Grain brossé directionnel très doux ; usure claire sur arêtes (`#C6CFD9`, Roughness `0.20`), oxydation légère dans les rivets (`#6A737D`, Roughness `0.48`). |
| **Tabard bleu royal** (tissu lourd héraldique & doublure cape) | **`#1E3F7A`** | `(30, 63, 122)` | **`0.78`** (`0.72–0.84`) | **`0.00`** | Base froide saturée mais sous `220` sRGB ; armure/plis marqués par AO (`#142952` en creux, bornes `>= 30` sRGB dans zones clés). |
| **Or royal** (bordures, boucles, emblème couronne/lion, garde & pommeau) | **`#D4AF37`** | `(212, 175, 55)` | **`0.22`** (`0.18–0.28`) | **`0.95`** | Touches d'accent ciblées (`<= 12 %` de la surface totale) servant de points focaux visuels pour le buste et la garde de l'épée. |
| **Cuir sangles, gants & bottes** *(support)* | `#3D2B1F` | `(61, 43, 31)` | `0.68` (`0.62–0.74`) | `0.00` | Contraste chaud sombre ancrant les bottes sur le dallage calcaire `#8C8881`. |
| **Lame d'épée longue bâtarde** | `#C4CCD6` | `(196, 204, 214)` | `0.18` (biseau) / `0.30` (gorge) | `0.95` | Contraste spéculaire franc entre la gorge centrale satinée et le fil tranchant très brillant pour lire les trajectoires d'estoc/taille. |
| **Visage / Peau** *(si non casqué)* | `#CFA184` | `(207, 161, 132)` | `0.55` | `0.00` | Subsurface Scattering léger (`0.15`), ombrage propre autour des arcades et de la mâchoire. |

---

### 3.2 Combattant 2 — `grunt_northerner` (*Grashnak Brise-Crâne*, Guerrier Orque du Nord)
*Référence Concept 2D* : `assets_pipeline/concepts/CONCEPT_2D_GRUNT_NORTHERNER_APOSE.png`

#### Identité Visuelle & Proportions
- **Archétype** : Pillard vétéran des Terres du Nord, force brute et asymétrie tribale.
- **Stature** : **Carrure massive voûtée** (hauteur en garde `~1.88–1.92 m` équivalente à Konradin une fois redressé, soit `~7.0` têtes apparentes en posture courbée, avec largeur d'épaules dominante et trapèzes saillants).
- **Silhouette clé** : Asymétrie marquée entre l'épaule cuirassée (spallière en fer noir clouté + collet de fourrure) et les bras musculeux partiellement découverts laissant voir la peau olive balafrée et les peintures de guerre ; pagne de cuir lourd segmenté au niveau des hanches (fendu latéralement pour libérer le mouvement des cuisses) ; **hache-couperet crantée** massive à fer asymétrique.

#### Nuancier Hexadécimal & Calibration PBR (`30–220 sRGB`)
| Matériau / Zone | Hex Exact | sRGB `(R, G, B)` | Roughness (`ORM.G`) | Metallic (`ORM.B`) | Directives de Surfacing PBR Stylisé |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Peau vert-olive balafrée** (torse, bras, visage) | **`#4E6338`** | `(78, 99, 56)` | **`0.62`** (`0.54–0.68`) | **`0.00`** | **Subsurface subtil** (`SSS 0.20–0.25`, teinte chaude olive/ocre `#6B7441`) sur oreilles, cicatrices anciennes (`#6D7B57`, Roughness `0.48`) et jointures. |
| **Spallières fer noir clouté** (plaques, brassards, rivets) | **`#2B2D30`** | `(43, 45, 48)` | **`0.45`** (`0.38–0.52`) | **`0.85`** | Fer forgé sombre restant strictement `>= 30` sRGB (`43`) ; chanfreins et clous martelés éclaircis (`#646970`, Roughness `0.32`) pour capter le *Rim Fresnel*. |
| **Fourrure loup des neiges** (collet d'épaules & bordures) | **`#D9D6CF`** | `(217, 214, 207)` | **`0.88`** (`0.82–0.92`) | **`0.00`** | Calibrée juste sous le plafond `220` sRGB (`217`) ; mèches sculptées en masses stylisées (zéro alpha-card coûteux/bruité), racine légèrement grisée `#9E9A92`. |
| **Pagne cuir lourd** (tassettes, lanières, bandages) | **`#5A3B28`** | `(90, 59, 40)` | **`0.72`** (`0.65–0.78`) | **`0.00`** | Cuir tanné épais à grain large, coutures brutes `#8A6A4E` et bords élimés pour lisibilité des couches. |
| **Peintures claniques rouge sang** (torse, joue, épaule, tissu) | **`#8C2318`** | `(140, 35, 24)` | **`0.65`** (`0.58–0.72`) | **`0.00`** | Pigment mat appliqué au doigt sur la peau et le cuir : crée un point de lecture immédiat chaud/agressif opposé au bleu `#1E3F7A` de Konradin. |
| **Hache-couperet crantée** (fer forgé & biseau) | `#43474D` / `#9BA3AD` | `(67, 71, 77)` / `(155, 163, 173)` | `0.44` (plat) / `0.24` (tranchant) | `0.88` / `0.94` | Tranchant large et crans marqués bien découpés dans l'espace silhouette ; manche bois/cuir `#4A3324` (`Roughness 0.78`). |
| **Défenses & ornements osseux** *(support)* | `#C9BFAA` | `(201, 191, 170)` | `0.48` | `0.00` | Contraste fort contre la mâchoire olive `#4E6338` pour la lisibilité faciale en gros plan et écran VS. |

---

### 3.3 Arène 1 — `stage_weldyn_courtyard` (*Cour d'Honneur de la Citadelle de Weldyn*)
*Référence Concept 2D* : `assets_pipeline/concepts/CONCEPT_2D_STAGE_WELDYN_COURTYARD.png`

#### Architecture 3 Plans FGC & *Value Blocking* Strict (`ADR-004`)
L'arène est construite comme un théâtre martial orienté en **3 plans de profondeur stricts**, avec séparation tonale, chromatique et de contraste entre l'aire de combat (`Z = 0`) et l'arrière-plan :

| Plan Spatial | Plage Profondeur (`Z`) | Matériaux & Éléments Clés | Hex & Roughness | Règles de *Value Blocking* & Lisibilité FGC |
| :--- | :--- | :--- | :--- | :--- |
| **Plan 1 — Sol de combat** | `Z = -1.5 m` à `+2.0 m` (axe `X`: `-8 m` à `+8 m`) | **Dallage calcaire royal plat**, bordures de cour sobrement taillées | **`#8C8881`** (Roughness `0.78–0.86`, Metallic `0.00`) | **Surface géométriquement plate** (zéro bosse/pente physique susceptible de causer du foot-sliding). Contraste interne des joints limité (`±8–10 %` de valeur) pour garder un contraste fort avec les bottes sombres (`#3D2B1F` / `#5A3B28`) et les ombres de contact. |
| **Plan 2 — Plan moyen (Cadre)** | `Z = -3.5 m` à `-10.0 m` | **Braseros fer forgé**, murets bas crénelés, colonnes, bannières de Weldyn atténuées | Fer **`#32353A`** (`R 0.50`, `M 0.85`), Flammes **`#E87A24`** (`Emission`), Pierre moyenne `#696763` (`R 0.85`) | Les braseros `#E87A24` encadrent les extrémités latérales ou restent en dessous/au-dessus de la ligne des têtes des combattants : **interdiction de placer une flamme lumineuse juste derrière la silhouette du torse/visage au centre de l'arène**. |
| **Plan 3 — Arrière-plan (Fond)** | `Z < -12.0 m` | **Remparts crépusculaires de Weldyn**, tours lointaines, ciel du soir | Remparts **`#3B4454`** (`R 0.90`, `M 0.00`), Ciel `#2D394B` -> `#6D5B57` | **Saturation et contraste réduits** (`saturation <= 25 %`, plage de valeurs comprimée). Aucun micro-détail net ni spéculaire fort dans ce plan : garantit que les armures (`#A8B2BD`, `#D4AF37`, `#D9D6CF`) et les *Rim Lights* se détachent avec un écart de luminance `>= 25 %`. |

---

## 4. ÉCLAIRAGE 3-POINTS, RENDU GODOT 4.7.2 & CONFORMITÉ FGC

### 4.1 Rig d'Éclairage 3-Points par Combattant (`ADR-001`)
Chaque combattant bénéficie d'un éclairage dédié (ou d'un rig asservi à la caméra FGC) garantissant une lecture volumétrique homogène quel que soit son côté (`P1` gauche / `P2` droite) :
1. **`Key Light` (Lumière Clé Chaude)** :
   - Température : `~5200 K` (`#FFE8CC`), angle `35°–45°` avant-haut côté caméra.
   - Rôle : Sculpter le plastron de Konradin, la musculature olive de Grashnak et révéler le modelé des spéculaires métalliques.
2. **`Fill Light` (Lumière de Débouchage Froide)** :
   - Température : `~8500 K` (`#9EC4F0`), intensité `25–35 %` de la *Key Light*, sans projection d'ombre (*shadowless*).
   - Rôle : Préserver la lisibilité des matériaux sombres (fer noir `#2B2D30`, cuir `#3D2B1F`, tabard `#1E3F7A`) dans les ombres portées sans aplatir les volumes.
3. **`Rim Light` Fresnel (Contre-Jour Silhouette)** :
   - Teinte : `#DCEBFF` (ou accent subtil P1 bleu-glace / P2 ambre-chaud), placée à `135°–160°` derrière l'axe caméra.
   - Rôle : Tracer un **liseré lumineux franc** sur les épaules, le crâne/heaume, les lames et la fourrure, découpant net le combattant face aux remparts `#3B4454`.

### 4.2 Caméra, Post-Processing & Shaders (`Godot 4.7.2 Forward+`)
- **Caméra 2.5D (`ADR-004`)** : FOV étroit quasi-orthographique (`24°–28°`), suivi fluide horizontal centré sur `(P1.x + P2.x) / 2` avec recul dynamique borné ; un combattant debout occupe **`45 %`** de la hauteur écran (plage autorisée `40–50 %`).
- **Tonemapping** : `ACES Filmic` activé dans `WorldEnvironment` ; exposition calibrée pour qu'aucun reflet sur l'or `#D4AF37` ou la fourrure `#D9D6CF` ne sature le HUD.
- **GI / Ombres** : **`SDFGI` et `VoxelGI` strictement interdits** (`ADR-001`). Utilisation d'ombres directionnelles propres (shadow bias ajusté pour zéro *peter-panning* aux pieds) + `LightmapGI` ou ambiance hémisphérique légère pour l'arène, maintenant la scène largement sous `2.5 Go` VRAM et `<= 16.66 ms/frame` sur RTX 2060.
- **VFX Combat** :
  - *Hit Sparks* (coup normal/lourd) : étincelles chaudes ambre/blanc (`#FFB347` -> `#FFF0C2`), durée courte (`4–8 frames`, cône directionnel suivant l'angle de frappe, opacité décroissante pour ne jamais masquer la pose d'*Active/Recovery*).
  - *Block Sparks* (garde) : ondes/éclats bleu acier (`#5BA4FF`), lecture immédiate de la différence *Hit* vs *Block*.
  - *Weapon Trails* : traînées translucides fines derrière le tranchant de l'épée (bleu/blanc royal pour Konradin) et la hache (rouge-braise/acier pour Grashnak) uniquement durant les frames *Active*.

### 4.3 Cohérence Visuelle P1 / P2 & HUD eSport (`ADR-004`)
- **Différenciation P1 vs P2** :
  - **P1 (Loyaliste / Couleur principale)** : Dominante **Bleu Royal / Or** (`#1E3F7A` / `#D4AF37`).
  - **P2 (Opposant / Couleur miroir ou Orque)** : Dominante **Rouge Cramoisi / Fer** (`#8C2318` / `#2B2D30` ou `#A8B2BD` en combat miroir).
- **HUD Combat eSport** :
  - Barres de vie à **drain convergent (*Inward Drain*)** vers le timer central, avec **traînée de dégâts retardés (*Red Chunk*)** haute visibilité.
  - Zones supérieures et inférieures maintenues compactes (`<= 14 %` en haut, `<= 10 %` en bas) afin de laisser le cœur de l'arène (`45 %` hauteur combattant) totalement dégagé.

---

## 5. CHECKLIST DE CONTRÔLE QUALITÉ (PRE-PROD 3D & RED TEAM QA)

Tout livrable 3D ou scène soumise à `qa-visual-art-critic` (Loi du Facteur Limitant, sans dilution) doit passer **100 % des vérifications suivantes** :

1. **Conformité Concept Art 2D** : Proportions, silhouette et détails fidèles aux planches `CONCEPT_2D_*.png` (zéro dérive anatomique ou pièce d'armure improvisée).
2. **Zéro Primitive BMesh (Invariant 4)** : Maillages issus exclusivement du Pipeline Hybride Pro (`ADR-002`) — retopo quad propre `15 000 – 35 000` tris.
3. **Audit Albédo & ORM** : Aucun pixel albédo significatif hors plage `30–220 sRGB` ; maps `ORM` packées (`R=AO`, `G=Roughness`, `B=Metallic`) `<= 2048x2048` en BPTC.
4. **Test Niveaux de Gris (*Value Check*)** : En désaturation complète sur capture in-game, les combattants restent immédiatement lisibles devant le dallage `#8C8881` et les remparts `#3B4454`.
5. **Test Silhouette & Jambes** : Cape courte `swordsman_weldyn` et pagne `grunt_northerner` ne masquent jamais les chevilles/genoux lors d'une garde basse, d'un dash ou d'un coup bas.
6. **Budget RTX 2060** : Éclairage 3-points + Rim Fresnel actifs, `ACES Filmic` actif, `SDFGI`/`VoxelGI` désactivés, VRAM totale `<= 2.5 Go`, `60 FPS` constant.
