# ADR-004 — Référentiel Étalon FGC AAA & Grille d'Acceptation Red Team (`v1.1`)

- **Statut** : Proposé pour validation Studio (`PHASE_1_VEILLE`)
- **Auteur** : `veille-fgc-market-benchmark` (Pôle 1 — Veille & Autorité Technologique Mondiale)
- **Version cible** : Vertical Slice `v1.1` (Seuil QA non-technique : **`12.0 / 20`** sous la **Loi du Facteur Limitant** `min(axes)` ; QA Technique `qa-tech-perf-engine` : **`20 / 20`** binaire éliminatoire)
- **Étalons de référence** : *Granblue Fantasy Versus: Rising* (GBVSR), *Street Fighter 6* (SF6), *Soulcalibur VI* (SC6), *Guilty Gear -Strive-* (GGST)

---

## 1. Positionnement & Rejet des Références Hors-Genre

Pour *Wesnoth Fighters* (jeu de combat 2.5D médiéval-fantastique 1v1 en temps réel à 60 Hz), toute comparaison avec des genres tiers (FPS/cell-shading type *Borderlands*, RPG tactique 2D ou beat'em up) est **bannie**. La direction artistique, l'ergonomie et la rigueur mécanique s'alignent exclusivement sur quatre références FGC AAA :

| Étalon AAA | Apport normatif principal pour *Wesnoth Fighters* | Application directe au Vertical Slice `v1.1` |
| :--- | :--- | :--- |
| ***Granblue Fantasy Versus: Rising* (GBVSR)** | Lisibilité fantasy des silhouettes avec armes, proportions généreuses sur plan 2.5D strict, accessibilité HUD & jauges spéciales claires. | Épéiste Loyaliste de Weldyn & Guerrier Orque : armes intégrées à la silhouette, lecture immédiate des portées (*footsies*). |
| ***Street Fighter 6* (SF6)** | Grammaire frame-data 60 Hz (Startup/Active/Recovery), hitstop de confirmation, input buffer (4–5f), ergonomie audio compétitive & HUD *inward drain*. | Boucle de combat 6 boutons 60 Hz, feedback visuel/sonore distinct Hit vs Block vs Counter, HUD eSport lisible en `< 0.2 s`. |
| ***Soulcalibur VI* (SC6)** | Esthétique médiévale-fantastique à armes blanches, hiérarchie métal/cuir/pierre, typographie héroïque lisible en arène ouverte. | Matériaux PBR stylisés des armures et arène de Weldyn (sans bruit visuel excessif derrière les combattants). |
| ***Guilty Gear -Strive-* (GGST)** | Séparation personnage/décor par *rim lighting* et *value blocking*, hitstop expressif et *sidechain ducking* audio sur impact. | Éclairage 3-points + rim light sur les combattants pour garantir 100 % de lisibilité devant l'arène. |

---

## 2. Standards Techniques & Artistiques par Axe d'Évaluation

### 2.1 Axe Visuel (`qa-visual-art-critic`) — Silhouette, Caméra 1v1 & Contraste Arène

1. **Cadrage Caméra 2.5D & Proportions** :
   - Caméra perspective à **FOV étroit** (quasi-orthographique) afin d'éviter la distorsion de perspective aux bords de l'écran et préserver la lecture exacte des distances de garde/frappe.
   - Ancrage horizontal sur le **point médian** `(P1.x + P2.x) / 2` avec lissage anti-jitter et zoom dynamique borné.
   - **Proportion verticale cible** : un combattant debout en garde neutre occupe **40 % à 50 %** de la hauteur utile de l'écran (cible recommandée à distance neutre : **`45 %`**).
2. **Lisibilité de la Silhouette** :
   - Profils immédiatement différenciables en contre-jour (ex. : stature droite, épée longue, heaume/cape Loyaliste vs carrure massive, posture basse, hache/lame Orque).
   - L'arme prolonge la silhouette sans la fusionner en masse confuse ; les poses *Idle*, *Walk*, *Guard*, *Startup* et *Recovery* restent identifiables en < 100 ms.
   - Zéro primitive BMesh brute : maillages organiques/armures issus du Pipeline Pro (texturing PBR stylisé, proportions anatomiques cohérentes).
3. **Contraste Personnage / Arène & Éclairage** :
   - **Value Blocking** : l'arrière-plan de l'arène (Weldyn) conserve un contraste et une saturation inférieurs au plan de combat ; les détails haute fréquence (foule, drapeaux, débris) sont tenus hors de la bande focale des combattants (ou légèrement adoucis par DoF).
   - **Éclairage 3-points + Rim Light** : lumière principale lisible + *rim light* nette détachant les contours des combattants du sol et du fond.
   - **Superposition des VFX** : les éclats de frappe, traînées d'arme et particules ne doivent jamais occulter entièrement la silhouette ou l'état (hit/block) du défenseur.

---

### 2.2 Axe Animation & Game Feel (`qa-animation-gamefeel`) — 60 Hz, Hitstop & Impact

1. **Clarté Cinétique & Poses Clés** :
   - Chaque attaque respecte la triade **Anticipation (Startup) $\rightarrow$ Contact/Extension (Active) $\rightarrow$ Retour (Recovery)**.
   - Aucune dérive flottante (*floaty mocap*) ni glissement visible des pieds au sol (*foot sliding*) en *Idle*, *Walk* ou *Attack*.
   - Transitions fluides sans cassure d'ossature (*gimbal lock*, épaules/genoux retournés) lors du retargeting Mixamo.
2. **Calibration du Hitstop / Blockstop (à 60 FPS)** :
   - Le hitstop fige simultanément attaquant et défenseur sur les frames de contact sans modifier le différentiel mathématique d'avantage, tout en offrant un ressenti d'impact et une fenêtre de *hit-confirm* :
     - **Coups Légers (Light)** : **5 à 8 frames** (83–133 ms)
     - **Coups Moyens (Medium)** : **9 à 12 frames** (150–200 ms)
     - **Coups Lourds / Spéciaux / Counter-Hit** : **13 à 20 frames** (217–333 ms)
3. **Juice Cinétique Proportionnel** :
   - Micro *camera shake* directionnel et *hit-sparks* color-codés (ex. : étincelles vives sur Hit vs halo/onde contenue sur Block) proportionnels à la catégorie du coup.

---

### 2.3 Axe Gameplay & Ergonomie HUD (`qa-gameplay-fgc`) — Frame Data 60 Hz & Interface eSport

1. **Horloge Déterministe 60 Hz** :
   - Simulation combat strictement cadencée à **60 ticks/s** (`1 frame = 16.667 ms`), découplée des variations d'affichage.
   - **Input Buffer** : fenêtre recommandée de **4 à 5 frames** (standard SF6) pour les liens, cancels et *reversals* afin de garantir une réactivité compétitive sans frustration.
2. **Gabarits Frame-Data Standards (`v1.1`)** :

| Catégorie d'attaque | Startup (frames) | Active (frames) | Recovery (frames) | Avantage typique on Block | Rôle FGC |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Light (`5L` / `2L`)** | **4 – 6 f** | **2 – 4 f** | **6 – 10 f** | `+2` à `-2` (Safe) | Jab / interruption / *check* rapide |
| **Medium (`5M` / `2M`)** | **7 – 10 f** | **3 – 5 f** | **11 – 16 f** | `-2` à `-5` | *Poke* / *footsies* / contrôle d'espace |
| **Heavy (`5H` / `2H`)** | **11 – 16 f** | **3 – 6 f** | **17 – 24 f** | `-5` à `-10` (Punissable) | Gros dégâts / *whiff punish* / *cancel* |
| **Spécial / Anti-Air** | **6 – 18 f** | **3 – 8 f** | **16 – 30 f** | `-6` à `-18` (sauf *safe-block*) | Outil tactique à risque/récompense clair |

3. **Règles d'Ergonomie HUD eSport** :
   - **Règle de Drain Convergent (*Inward Drain*)** : les deux barres de vie en haut à gauche (P1) et en haut à droite (P2) se vident **de l'extérieur vers le centre**, concentrant les extrémités critiques autour du timer central pour lecture en vision périphérique (`< 0.2 s`).
   - **Traînée de Dégâts (*Red Chunk*)** : affichage immédiat en rouge/blanc de la portion de vie récemment perdue afin de rendre les *bursts* lisibles instantanément.
   - **Timer & Rounds** : horloge centrée en haut (repère neutre, alerte visuelle/pulsation sous 10 s), pastilles de rounds gagnés lisibles sous ou près du timer.
   - **Jauges de Ressource (Super/Spécial)** : segmentées par paliers visuels nets, ancrées dans les coins inférieurs ou juste sous les barres de vie sans jamais masquer les pieds ni les coups bas (*lows*).
   - **Contraste UI** : ombres portées / fonds sombres semi-opaques ; convention couleur **P1 Cool/Bleu vs P2 Warm/Rouge** (ou doré/cramoisi à fort contraste).

---

### 2.4 Axe Audio & UX (`qa-audio-ux`) — Télémétrie Sonore Compétitive

1. **Anatomie Sonore d'un Impact (3 couches)** :
   - **Transitoire HF** (clic/claquement sec sur la frame d'impact) + **Corps Médium** (acier, cuir, armure) + **Sub-Bass** (poids proportionnel : léger = sec/aigu, lourd = grave/long).
2. **Différenciation Instantanée Hit / Block / Counter** :
   - **Hit confirmé** : son perçant et réactif.
   - **Block (Garde)** : son mat, boisé ou métallique *absorbé*, dépourvu de sub-bass explosive, permettant au joueur de distinguer à l'oreille si la garde a tenu.
   - **Counter / Parry / KO** : signature acoustique dédiée (carillon métallique / onde grave / voix annonceur).
3. **Clarté du Mix & Sidechain Ducking** :
   - Baisse dynamique automatique (*ducking*) de la musique (BGM) et de l'ambiance d'arène lors des coups lourds, *Counters*, *Supers* et *KO*.
   - Zéro saturation/clipping (`< 0 dBFS` sur bus master) ; séparation claire des plages de fréquences entre BGM, SFX combat et annonceur/voix.

---

## 3. Matrice Officielle d'Acceptation Red Team (`v1.1`)

> **Rappel Constitutionnel (Invariant 6)** :
> - `qa-tech-perf-engine` exécute un **filtre binaire éliminatoire (`20 / 20` exigé : 60 FPS stables, 0 crash, budget VRAM RTX 2060 respecté, 0 erreur console)**. Tout échec technique entraîne un **KO immédiat** sans évaluation artistique.
> - La note qualité globale est calculée en dur par `qa_submit_review` comme **`min(axes)`** des 4 juges non-techniques. Pour valider `v1.1`, **chaque axe** doit atteindre **`>= 12.0 / 20`** sur preuves tangibles (`studio/qa/evidence/*.png` + captures/logs).

### 3.1 Échelle de Notation Red Team

| Tranche de note | Statut | Signification pour *Wesnoth Fighters* |
| :---: | :---: | :--- |
| **`0.0 – 7.9`** | **KO CRITIQUE** | Artefacts majeurs, primitives BMesh, crash logique 60 Hz, HUD illisible ou absence de feedback. |
| **`8.0 – 11.9`** | **VETO QA** | Prototype amateur : silhouette noyée dans le décor, *foot sliding*, frame-data incohérente, audio plat/clippé. Rebouclage Pôle 1 obligatoire si veto Artistique/Animation. |
| **`12.0 – 14.9`** | **VALIDÉ `v1.1`** | **Seuil Vertical Slice `v1.1` atteint** : lisibilité AAA fonctionnelle, 60 Hz propre, HUD eSport conforme, feedback audio/hitstop solide. |
| **`15.0 – 17.9`** | **STANDARD AA+** | Finition robuste prête pour extension roster : lookDev maîtrisé, *juice* percutant, ergonomie tournoi. |
| **`18.0 – 20.0`** | **ÉTALON AAA** | Niveau comparable à GBVSR / SF6 / GGST sur l'axe évalué. |

### 3.2 Grille de Décision par Juge (Critères de Veto vs Seuil `>= 12.0/20`)

| Juge Red Team | Preuves obligatoires exigées | Veto immédiat (`< 12.0 / 20`) | Conditions minimales de validation (`>= 12.0 / 20`) |
| :--- | :--- | :--- | :--- |
| **`qa-visual-art-critic`** | `.png` combat neutre, close-up, garde & impact dans `studio/qa/evidence/` | Primitives BMesh visibles ; personnage occupant `< 35 %` ou `> 60 %` de l'écran ; silhouette indiscernable du fond ; absence de rim/key light ; VFX masquant les combattants. | Personnages Pipeline Pro à `40–50 %` hauteur écran ; caméra FOV étroit centrée `(P1.x+P2.x)/2` ; contraste net personnage/Weldyn ; éclairage 3-points + rim lisible. |
| **`qa-animation-gamefeel`** | Séquence `.png` Startup/Active/Recovery + capture vidéo/frames d'impact | *Foot sliding* flagrant ; déformation de rig/peau ; hitstop absent (`0 f`) ou figé hors combat ; aucune différence visuelle entre coup léger et lourd. | Poses clés lisibles (Anticipation/Contact/Recovery) ; retargeting propre ; hitstop calibré (5–8f Light, 9–12f Med, 13–20f Heavy) ; *hit-sparks* différenciés Hit/Block. |
| **`qa-gameplay-fgc`** | Frame-data JSON + `.png` HUD en combat actif + log tests 60 Hz | Boucle dépendante du framerate ; startup/recovery incohérents ; HUD drainant vers l'extérieur ; barres masquant les pieds ; input drop récurrent (`buffer < 3f`). | Simulation fixe 60 Hz ; input buffer 4–5f ; gabarits L/M/H conformes ; HUD *inward drain* + *red chunk* + timer centré + jauges segmentées lisibles en `< 0.2 s`. |
| **`qa-audio-ux`** | Audit spectre/niveaux FFmpeg + test auditif combat + menu/UX | Silence sur Hit/Block ; clipping master (`>= 0 dBFS`) ; son identique pour Hit et Block ; BGM écrasant les SFX d'impact et l'annonceur. | Hit vs Block immédiatement distincts à l'oreille ; scaling sonore L/M/H ; *ducking* audible de la BGM sur gros impacts/KO ; navigation menus claire (clavier & manette). |

---

## 4. Sources & Références (Veille Web Certifiée)

1. **Silhouettes, Value Blocking & Rim Lighting (SF6, GGST, GBVSR)** : analyse de séparation plan de combat / arrière-plan, éclairage centré personnage et gestion des particules (Arc System Works / Capcom).
2. **Frame Data 60 FPS & Hitstop (SF6, GBVSR)** : standards Startup / Active / Recovery / Hitstun / Blockstun et rôle du Hitstop dans le *hit-confirm* — *Dustloop Wiki (GBVSR)*, *Infil Fighting Game Glossary*.
3. **Caméra 2.5D & Proportions** : FOV étroit quasi-orthographique, ancrage `(P1.x + P2.x)/2`, proportion verticale de référence `40–50 %` (cible `45 %`) à distance neutre.
4. **Ergonomie HUD eSport** : règle du *Inward Drain*, traînée *Red Chunk*, segmentation des *Super Meters* et lisibilité broadcast `< 0.2 s`.
5. **Audio Compétitif FGC (SF6, GGST)** : structure multi-couches des impacts, différenciation acoustique Block/Parry/Hit et *sidechain ducking* dynamique.
