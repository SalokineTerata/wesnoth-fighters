# ⚔️ WESNOTH FIGHTER — Cahier des Charges & Spécifications Techniques

> **Version :** 1.2.0 (Proof of Concept & Simulateur de Gameplay)  
> **Auteur :** Antigravity & Équipe de Développement  
> **Date de création :** 17 Octobre 2026  
> **Dernière mise à jour :** 17 Octobre 2026  
> **Statut :** Validé — Roster 3 combattants, correctifs physiques et simulateur actif  

---

## 1. 🎯 Vision & Objectifs du Projet

### 1.1. Concept Général
**Wesnoth Fighter** est un jeu de combat 2D typé Arcade / Versus Fighting en **Pixel Art 16-bit**, rendant un hommage direct au classique indémodable **Street Fighter II: The World Warrior**.  
Le jeu transpose les personnages emblématiques, les factions et l'univers médiéval-fantastique du célèbre jeu de stratégie open-source **Battle for Wesnoth** dans un jeu de combat dynamique, précis et nerveux.

### 1.2. Objectif du Proof of Concept (PoC)
L'objectif prioritaire est de livrer un **Proof of Concept complet et jouable localement sur PC**, respectant scrupuleusement la logique, la maniabilité et l'ergonomie de *Street Fighter II* :
- Prise en charge native du **Plein Écran** (Fullscreen) et des résolutions d'écran modernes avec rendu pixel-art rétro (mise à l'échelle entière sans déformation).
- Support complet du **Clavier** et de **deux Manettes simultanées** (Xbox, PlayStation, génériques USB/Bluetooth).
- **Menu de configuration et de remapping** complet des commandes avec sauvegarde permanente.
- **Règles Street Fighter II** : 6 boutons d'attaque, système de garde haute/basse, rounds, jauges de vie, KO, time over.
- **Système de coups spéciaux** authentiques par combinaisons de touches (quarts de cercle, dragon punch, charges).
- **2 modes de jeu initiaux** :
  - **Versus Local (2 Joueurs)**.
  - **Solo vs Ordinateur (IA paramétrable de 1 à 10 en difficulté)**.
- **Roster initial (PoC)** : 2 combattants contrastés et fidèles à Wesnoth (ex: **L'Épéiste Loyaliste** vs **Le Guerrier Orque**).

---

## 2. 🕹️ Système de Combat & Gameplay (Règles Street Fighter II)

### 2.1. Disposition des Commandes (Standard 6 Boutons)
Chaque combattant dispose de 6 boutons d'attaque fondamentaux :

| Type | Faible (Light) | Moyen (Medium) | Fort (Heavy) |
| :--- | :--- | :--- | :--- |
| **Poings (Punches)** | **LP** (Petit Poing / Jab) | **MP** (Moyen Poing / Strong) | **HP** (Gros Poing / Fierce) |
| **Pieds (Kicks)** | **LK** (Petit Pied / Short) | **MK** (Moyen Pied / Forward) | **HK** (Gros Pied / Roundhouse) |

### 2.2. États & Déplacements
- **Marche avant / arrière** : Vitesses de déplacement propres à chaque personnage.
- **Accroupi (Crouch)** : Réduit la hurtbox du combattant, modifie la panoplie des 6 coups normaux.
- **Sauts** :
  - Saut vertical (Neutre).
  - Saut avant.
  - Saut arrière.
  - Coups normaux aériens disponibles pour chaque bouton.
- **Système de Garde (Block)** :
  - **Garde haute** (maintenir Arrière) : Bloque les attaques hautes et sautées (Overheads). Vulnérable aux attaques basses.
  - **Garde basse** (maintenir Diagonale Bas-Arrière) : Bloque les attaques basses et moyennes. Vulnérable aux attaques sautées/overheads.
  - Blocage sans dégâts sur les coups normaux ; légers dégâts de grattage (*chip damage*) sur les coups spéciaux bloqués.

### 2.3. Boîtes de Collision (Hitboxes, Hurtboxes, Pushboxes)
Pour garantir la rigueur d'un jeu de combat authentique :
- **Pushbox** : Empêche les deux personnages de se chevaucher au sol.
- **Hurtbox (Verte)** : Zone vulnérable du personnage recevant les dégâts.
- **Hitbox (Rouge)** : Zone active de l'attaque infligeant dégâts, hitstun et recul.
- **Frame Data standardisée** :
  - *Startup* : Frames d'activation du coup avant que la hitbox n'apparaisse.
  - *Active* : Durée de présence de la hitbox de dégâts.
  - *Recovery* : Frames de récupération où le personnage ne peut agir.
  - *Hitstun* / *Blockstun* : Temps d'immobilisation de l'adversaire lorsqu'il encaisse ou bloque.

### 2.4. Système d'Entrée des Coups Spéciaux (Input Buffer)
Un buffer d'entrée glissant (environ 15 à 20 frames) analyse les séquences directionnelles pour déclencher les coups spéciaux :
- **Quart de Cercle Avant (QCF / 236)** : Bas ➔ Bas-Avant ➔ Avant + Poing (*ex: Hadoken / Boule d'énergie*).
- **Dragon Punch (DP / 623)** : Avant ➔ Bas ➔ Bas-Avant + Poing (*ex: Shoryuken / Coup ascendant anti-aérien*).
- **Quart de Cercle Arrière (QCB / 214)** : Bas ➔ Bas-Arrière ➔ Arrière + Pied (*ex: Coup tournoyant / Balayage magique*).
- **Charge Arrière ➔ Avant [4]6** : Maintenir Arrière pendant au moins 1,5s, puis Avant + Bouton (*ex: Ruée d'assaut orque*).

### 2.5. Règles de Match & Jauges
- **Jauge de Vie (Health Bar)** : Décroissance fluide avec barre de dégâts récents.
- **Format de Match** : Best of 3 rounds (Premier à 2 rounds gagnés).
- **Chronomètre de Round** : 99 secondes arcade.
- **Conditions de fin de round** :
  - **K.O.** (Une jauge de vie tombe à zéro).
  - **Double K.O.** (Les deux combattants tombent simultanément ➔ Round nul).
  - **Time Over** (Fin des 99 secondes ➔ Victoire du joueur ayant le plus de points de vie restants).

---

## 3. 👥 Personnages du Roster Initial (PoC)

### 3.1. Combattant 1 : L'Épéiste Loyaliste (*Loyalist Swordsman*)
- **Archétype :** Shoto / Équilibré (Inspiré de Ryu / Ken).
- **Description :** Vétéran de l'armée royale de Wesnoth, armé d'une lame en acier trempé et d'une discipline de fer.
- **Style de jeu :** Polyvalent, bon contrôle de l'espace à mi-distance, coups rapides et efficaces.
- **Coups Spéciaux :**
  1. **Étincelle Arcanique (*Arcane Spark*)** : `↓ ↘ → + Poing (236 + P)`  
     *Effet :* Tire un projectile d'énergie magique blanche/bleue traversant l'écran. La version HP est plus rapide que la LP.
  2. **Lame Ascendante (*Skyward Slash*)** : `→ ↓ ↘ + Poing (623 + P)`  
     *Effet :* Coup d'estoc tranchant ascendant invulnérable au démarrage, idéal pour intercepter les adversaires dans les airs.
  3. **Frappe Tournoyante (*Whirlwind Blade*)** : `↓ ↙ ← + Pied (214 + K)`  
     *Effet :* Rotation d'épée avançant vers l'avant, touche plusieurs fois et passe au-dessus des coups bas.

---

### 3.2. Combattant 2 : Le Guerrier Orque (*Orcish Grunt*)
- **Archétype :** Brawler / Poids Lourd (Inspiré de Zangief / Balrog / Blanka).
- **Description :** Brute du Nord massive issue des tribus orques, maniant un couperet massif et des coups brutaux.
- **Style de jeu :** Dégâts élevés, portée courte à moyenne dévastatrice, résistance accrue, vitesse de marche plus lente.
- **Coups Spéciaux :**
  1. **Charge Bestiale (*Bull Rush*)** : `Maintenir ← (1.5s) puis → + Poing ([4]6 + P)`  
     *Effet :* Ruée en avant tête baissée qui projette l'adversaire au sol s'il est touché.
  2. **Écrasement Sismique (*Ground Slam*)** : `↓ ↙ ← + Poing (214 + P)`  
     *Effet :* Frappe violemment le sol de ses deux poings, projetant des débris rocheux à courte distance.
  3. **Hachoir du Nord (*Brutal Cleave*)** : `→ ↓ ↘ + Poing (623 + P)`  
     *Effet :* Saut court parabolique armant le couperet pour trancher l'adversaire de haut en bas (brise la garde basse).

---

### 3.3. Combattant 3 : Le Mage Rouge (*Red Mage*) — *Nouveau !*
- **Archétype :** Zoner / Contrôle de distance (Inspiré de Dhalsim / Guile).
- **Description :** Érudit de l'Académie de Magie de Wesnoth maniant les flammes destructrices et les arcanes de déplacement.
- **Style de jeu :** Vitesse de déplacement modérée, portée extrême grâce aux projectiles et au bâton, esquives par téléportation.
- **Coups Spéciaux :**
  1. **Boule de Feu (*Fireball*)** : `↓ ↘ → + Poing (236 + P)`  
     *Effet :* Projette un orbe de feu ardent infligeant des dégâts de brûlure et du recul.
  2. **Pas Éthéré / Téléportation (*Flash Step*)** : `→ ↓ ↘ + Poing ou Pied (623 + P/K)`  
     *Effet :* Dématérialisation invulnérable pour réapparaître en avant (avec Poing) ou en retrait (avec Pied).
  3. **Pilier de Flammes (*Flame Pillar*)** : `↓ ↙ ← + Poing (214 + P)`  
     *Effet :* Éruption verticale de flammes brisant les sauts adverses et infligeant un lourd knockdown.

---

### 3.4. Extensions futures du Roster
- **Combattante Elfe (Elvish Fighter)** : Vitesse extrême, feintes rapides, tirs d'arc en cloche.
- **Berserker Nain (Dwarvish Berserker)** : Pression continue au corps-à-corps, doubles haches, attaques roulées.
- **Assassin Orque (Orcish Assassin)** : Dagues empoisonnées et esquives rapides.

---

## 4. 🧠 Intelligence Artificielle & Niveaux de Difficulté (1 à 10)

L'IA régit le comportement de l'adversaire contrôlé par l'ordinateur en mode 1 Joueur :

| Niveau de Difficulté | Description | Comportement & Précision |
| :---: | :--- | :--- |
| **1 - 2** | Débutant absolu | Temps de réaction très lent (40-60 frames). Se déplace lentement, ne garde presque jamais, lance des coups normaux espacés aléatoirement. |
| **3 - 4** | Facile | Réaction modérée (30 frames). Commence à bloquer les attaques prévisibles, tente des coups spéciaux de temps à autre. |
| **5 - 6** | Moyen (Arcade Standard) | Réaction normale (18-24 frames). Bloque correctement en haut et en bas, répond aux projectiles, commence à punir les sauts prévisibles. |
| **7 - 8** | Difficile | Réaction rapide (12-16 frames). Exécute des enchaînements (Normaux annulés en Spéciaux), bloque la majorité des attaques, utilise les anti-aériens avec régularité. |
| **9 - 10** | Maître / Boss Arcade | Réaction quasi frame-perfect (4-8 frames). Punition immédiate des ouvertures (*whiff punish*), zoning millimétré, gestion chirurgicale des distances et de la garde. |

---

## 5. 🎛️ Contrôles, Manettes & Menu de Configuration

### 5.1. Périphériques Pris en Charge
- **Clavier** (Joueur 1 & Joueur 2 peuvent se partager le clavier ou combiner clavier + manette).
- **Manettes de Jeu (Gamepads)** :
  - Contrôleurs Xbox (Series X/S, One, 360 - XInput).
  - Contrôleurs PlayStation (DualSense PS5, DualShock 4).
  - Contrôleurs Nintendo Switch Pro / Génériques USB & Bluetooth (DirectInput / SDL2 GameController).
  - Reconnaissance automatique du branchement à chaud (*Hot-plugging*).

### 5.2. Affectation par Défaut des Commandes

#### Joueur 1 (Clavier par défaut) :
- **Déplacements :** Flèches directionnelles (`Haut`, `Bas`, `Gauche`, `Droite`) ou `Z, Q, S, D`
- **Coups de Poing :**
  - LP (Faible) : `U`
  - MP (Moyen) : `I`
  - HP (Fort) : `O`
- **Coups de Pied :**
  - LK (Faible) : `J`
  - MK (Moyen) : `K`
  - HK (Fort) : `L`
- **Start / Pause :** `Entrée` ou `Échap`

#### Joueur 1 & 2 (Manette par défaut - Disposition Arcade Street Fighter) :
- **Déplacements :** D-Pad (Croix directionnelle) ou Stick Analogique Gauche
- **Coups de Poing :**
  - LP : Bouton `X` (PlayStation: `Carré`)
  - MP : Bouton `Y` (PlayStation: `Triangle`)
  - HP : Gâchette Haute Droite `RB` / `R1`
- **Coups de Pied :**
  - LK : Bouton `A` (PlayStation: `Croix`)
  - MK : Bouton `B` (PlayStation: `Rond`)
  - HK : Gâchette Basse Droite `RT` / `R2`
- **Start / Pause :** Bouton `Start` / `Options`

### 5.3. Menu de Configuration des Touches (Remapping)
Un sous-menu accessible depuis le menu principal permet de :
1. Sélectionner le joueur à configurer (Joueur 1 ou Joueur 2).
2. Choisir le périphérique cible (Clavier ou Manette détectée).
3. Réaffecter touche par touche chaque action avec écoute en temps réel.
4. Réinitialiser aux valeurs par défaut (*Reset Defaults*).
5. Sauvegarder automatiquement les assignations dans un fichier persistant `user_controls.json`.

---

## 6. 🎨 Direction Artistique, Graphismes & Audio

### 6.1. Rendu Graphique
- **Résolution Interne :** 480 × 270 (format 16:9 rétro) ou 384 × 224 (format 4:3 arcade CP System).
- **Mise à l'échelle :** Redimensionnement net en plein écran par rapport à la résolution native de l'écran du joueur (1080p, 1440p, 4K) avec **filtrage au plus proche voisin (Nearest-Neighbor / Pixel-Art net)**.
- **Taux de rafraîchissement :** 60 FPS constants avec synchronisation verticale (VSync).

### 6.2. Sprites & Décors
- **Sources authentiques :** Sprites de combat et portraits originaux de *Battle for Wesnoth* (licence libre GPLv2+), adaptés et animés pour la vue latérale 2D.
- **Animations requises par combattant :**
  - *Idle* (Respiration / posture de garde en boucle).
  - *Walk Forward / Walk Backward* (Marche avant / arrière).
  - *Crouch* (Accroupi).
  - *Jump* (Décollage, sommet, chute).
  - *Normaux debout* (LP, MP, HP, LK, MK, HK).
  - *Normaux accroupis* (Crouch LP, MP, HP, LK, MK, HK avec balayage knockdown).
  - *Normaux sautés* (Jump LP, HP, LK, HK).
  - *Coups Spéciaux* (Animations dédiées pour chaque coup spécial).
  - *Hitstun* (Encaissement haut, bas).
  - *Knockdown & Wakeup* (Chute au sol et relèvement).
  - *Win Pose* & *Time Over Defeat*.
- **Arène de Combat :**
  - *Arène PoC :* **La Clairière de Wesmere** (Arbres anciens, ruines médiévales, ciel animé, bannières royales flottant au vent, sol herbeux rétro avec scrolling parallaxe).

### 6.3. Audio & Ambiance
- **Musique :** Pistes orchestrales épiques emblématiques de Battle for Wesnoth réarrangées en boucle pour les combats.
- **Bruitages (SFX) :**
  - Chocs métalliques, claquements de coups de poing/pied, swooshes d'armes.
  - Détonations magiques pour les projectiles et les impacts sismiques.
  - Voix d'annonceur d'arcade rétro : *"Round 1"*, *"Fight!"*, *"K.O.!"*, *"You Win"*, *"Perfect!"*.

### 6.4. Qualité Graphique, Fluidité des Mouvements & Système de Particules ("Juice")
Afin d'atteindre le niveau de dynamisme et d'impact visuel de *Street Fighter II*, un moteur dédié aux effets visuels (`core/effects_manager.py`) et des principes d'animation traditionnels ont été intégrés :
1. **Fluidité des Postures (Idle & Respiration Organique) :**
   - Remplacement des sprites statiques par des séquences multi-images authentiques de Wesnoth (respiration, ondulation de cape, balancement d'armes).
   - Modulation verticale subtile par onde sinusoïdale (`math.sin(self.idle_phase) * 1.5`) évitant tout effet de découpage cartonné.
2. **Principes d'Animation Disney / Capcom (Squash & Stretch) :**
   - Écrasement et étirement dynamiques lors de l'impulsion de saut, étirement vertical en apogée, écrasement d'impact au contact du sol et déformation sous l'impact d'un coup lourd.
   - Interpolation fluide de retour à l'échelle normale `(1.0, 1.0)`.
3. **Ombres Portées Réalistes Multi-Couches :**
   - Double ellipse d'ombre au sol avec dégradé d'alpha.
   - Réduction de taille et atténuation de l'opacité selon l'altitude aérienne du combattant par rapport à `GROUND_Y`.
4. **Impact Physique & Sensation de Frappe (Hitstop & Screen Shake) :**
   - **Hitstop (Freeze frames) :** Gel instantané de la physique pendant 6 à 10 frames lors d'un coup réussi pour conférer un poids physique réel aux frappes.
   - **Secousse d'écran (Screen Shake) :** Décalage chaotique de la caméra avec amortissement sur les impacts lourds et les K.O.
5. **Moteur de Particules & Effets Visuels Arcade :**
   - **Étincelles d'impact (Hit Sparks) :** Rayons lumineux éclatants avec cœur blanc et halo doré/orange lors des frappes normales, ou gerbe de flammes lors des coups pyrotechniques.
   - **Étincelles de garde (Block Deflections) :** Éclats bleu-argenté étincelants signalant un blocage parfait.
   - **Traînées d'armes (Slash Arcs) :** Croissants d'énergie semi-transparents suivant la trajectoire des lames et des masses.
   - **Nuages de poussière (Dust Puffs) :** Volutes de terre et de sable soulevées à chaque pas, saut, atterrissage et glissade au sol.
   - **Particules atmosphériques ambiantes :** Braises incandescentes s'élevant des laves des Cavernes, poussières dorées flottant dans la salle du Château, pollens légers portés par la brise des Plaines.
6. **Refonte Arcade du HUD :**
   - Portraits officiels incrustés dans un cadre doré biseauté.
   - Barres de vie 3D biseautées avec ligne de brillance spéculaire supérieure et barre de dégâts récents rouge en fondu.
   - Contour clignotant rouge d'alerte critique lorsque les points de vie chutent sous 25%.
   - Compteur de combos arcade dynamique (`"2 HITS!"`, `"3 HITS!"`) avec effet de pop et ombrage prononcé.

---

## 7. 🛠️ Architecture Technique & Choix de Développement

### 7.1. Stack Technologique Retenue
- **Moteur & Langage :** **Python 3.14 + Pygame-CE (Community Edition 2.5+)**.
- **Justification du choix :**
  - Déjà installé et opérationnel dans l'environnement du projet.
  - Basé sur SDL 2.32 : support natif parfait de l'accélération matérielle, du plein écran et des manettes.
  - Performance optimale garantissant un 60 FPS constant.

### 7.2. Arborescence du Projet
```text
wensoth-fighter/
├── CAHIER_DES_CHARGES.md          # Le présent document de référence
├── main.py                        # Point d'entrée principal du jeu
├── run_game.bat                   # Lanceur rapide du jeu pour Windows
├── run_simulator.bat              # Lanceur du simulateur de gameplay & tests
├── requirements.txt               # Dépendances (pygame-ce, pillow, requests)
├── config.json                    # Configuration persistante (résolution, volume, touches)
├── scripts/
│   ├── gameplay_simulator.py      # Simulateur d'utilisation autonome (inputs, menus, physique, combat)
│   ├── capture_action_previews.py # Capture des effets visuels, étincelles et HUD
│   └── fetch_red_mage_and_announcer.py # Script de récupération des assets additionnels
├── tests/
│   └── test_game.py               # Tests unitaires du moteur de jeu
├── core/
│   ├── game.py                    # Boucle de jeu principale, gestion des scènes et FPS
│   ├── fight_scene.py             # Scène de combat principale (caméra, collisions, rounds)
│   ├── scene_manager.py           # Transition Titre -> Sélection -> Combat -> Options
│   ├── input_manager.py           # Gestion unifiée Clavier + Gamepads (Hot-plug & Buffer)
│   ├── audio_manager.py           # Lecture des sons et musiques
│   ├── effects_manager.py         # Moteur de particules, hitstop, secousses et étincelles
│   └── constants.py               # Constantes de jeu, dimensions, frame rates
├── entities/
│   ├── fighter.py                 # Classe de base combattant (Physique, FSM, Hurtbox/Hitbox, Squash & Stretch)
│   ├── swordsman.py               # Spécification de l'Épéiste Loyaliste
│   ├── orcish_grunt.py            # Spécification du Guerrier Orque
│   ├── red_mage.py                # Spécification du Mage Rouge (Zoner)
│   └── projectile.py              # Entités de projectiles (boules d'énergie arcanique & feu)
├── physics/
│   ├── hitbox.py                  # Boîtes de collision (Pushbox, Hurtbox, Hitbox)
│   └── collisions.py              # Détecteur d'impacts et calcul de recul
├── ai/
│   └── cpu_controller.py          # Intelligence artificielle (Difficulté paramétrable de 1 à 10)
├── ui/
│   ├── hud.py                     # Barres de vie 3D, chronomètre, portraits, combo popups
│   ├── menu_title.py              # Écran titre arcade
│   ├── menu_select.py             # Sélection des personnages (Grille 3 combattants)
│   ├── menu_options.py            # Menu de configuration des touches et audio
│   └── crt_filter.py              # Option de filtre rétro / scanlines (désactivable)
└── assets/
    ├── sprites/                   # Spritesheets et animations découpées
    ├── portraits/                 # Portraits haute qualité Wesnoth pour la sélection et HUD
    ├── stages/                    # Décors et couches de parallaxe (Plaines, Château, Cavernes)
    ├── sounds/                    # Bruitages d'impacts, coups et voix synthétisées
    └── music/                     # Thèmes de combat et défaite
```

---

## 8. 📅 Feuille de Route de Développement (Roadmap)
| Étape | Intitulé | Objectifs Clés | Statut |
| :---: | :--- | :--- | :---: |
| **0** | **Spécifications & Architecture** | Rédaction du cahier des charges, cadrage technique et structure. | **COMPLÉTÉ** |
| **1** | **Fondation Moteur & Fenêtre** | Boucle 60 FPS, rendu fenêtré / plein écran, gestionnaire de scènes. | **COMPLÉTÉ** |
| **2** | **Gestionnaire d'Inputs & Remapping** | Support clavier + 2 gamepads, écoute des touches, menu de config. | **COMPLÉTÉ** |
| **3** | **Collecte & Intégration des Assets** | Téléchargement/adaptation des sprites, sons et musiques officiels Wesnoth. | **COMPLÉTÉ** |
| **4** | **Moteur de Combat & Hitboxes** | FSM des combattants, 6 boutons d'attaques, déplacements, collisions. | **COMPLÉTÉ** |
| **5** | **Coups Spéciaux & Input Buffer** | Détection quarts de cercle / Dragon punch, gestion des projectiles. | **COMPLÉTÉ** |
| **6** | **HUD & Règles de Match** | Barres de vie, timer 99s, rounds, K.O., écran de victoire. | **COMPLÉTÉ** |
| **7** | **Intelligence Artificielle (1 à 10)** | Implémentation des 10 paliers de difficulté pour le mode Solo. | **COMPLÉTÉ** |
| **8** | **Extension Roster & Voix Arcade** | Intégration du Mage Rouge, 3 arènes (Plaines, Château, Lave), voix d'annonceur. | **COMPLÉTÉ** |
| **9** | **Simulateur de Gameplay & Correctifs**| Création de `gameplay_simulator.py`, correction navigation flèches, physique de recul et roster 3 persos. | **COMPLÉTÉ** |
| **10** | **Refonte Graphique & Fluidité ("Juice")**| Moteur de particules, étincelles d'impact, hitstop, squash & stretch, ombres dynamiques et HUD biseauté. | **COMPLÉTÉ** |
| **11** | **Super Combos & Nouveaux Combattants**| Jauges Ex, Combattante Elfe et Berserker Nain. | *Prochaine étape* |

---

## 9. 📝 Suivi des Décisions & Retours Utilisateur

### 9.1. Corrections Récentes (Octobre 2026 - Phases v1.2.0 & v1.3.0)
1. **Navigation aux flèches dans le menu principal :**
   - *Problème :* Sous SDL2 sur Windows, les codes des flèches dépassaient la taille standard du tableau `pygame.key.get_pressed()`, empêchant les touches Haut/Bas de fonctionner.
   - *Solution :* Refonte de la capture des événements avec gestion sécurisée des codes étendus, ajout des touches alternatives (Z/S, W/S, Entrée).
2. **Propulsion du joueur hors-champ lors d'un coup (Knockdown infini) :**
   - *Problème :* L'application de la gravité n'était activée que dans l'état de saut aérien (`STATE_JUMP_AIR`). Lors d'un knockdown avec vélocité verticale négative (`vy = -4.5`), le combattant montait indéfiniment vers le haut et sortait de l'écran.
   - *Solution :* Gravité universelle appliquée en continu dès que `y < GROUND_Y`, arrêt net à l'impact au sol avec friction de glissade (`vx * 0.82`), et délimitation stricte de l'arène (`x` entre 28 et 452).
3. **Visibilité du Mage Rouge dans l'écran de sélection :**
   - *Problème :* L'écran de sélection affichait uniquement les deux premiers combattants.
   - *Solution :* Création d'une grille supérieure de sélection de style Arcade présentant l'ensemble du roster (Épéiste, Grunt, Mage Rouge), avec curseurs P1 et CPU/P2 dynamiques et fiches détaillées.
4. **Simulateur d'Utilisation & de Gameplay (`scripts/gameplay_simulator.py`) :**
   - *Objectif :* Permettre de tester automatiquement le jeu comme un véritable utilisateur (déplacements, menus, physique de combat, projectiles) sans intervention manuelle.
   - *Résultat :* 5 tests de simulation automatisés exécutés avec 100% de succès, lançables en un clic via [run_simulator.bat](file:///d:/Google%20Drive/Dev/wensoth-fighter/run_simulator.bat).
5. **Lisibilité des Touches et Boutons (Menu Options & Remapping) :**
   - *Problème :* Les touches du clavier et boutons de manette étaient affichés sous forme de codes numériques bruts ou identifiants internes (`117`, `1073741906`, `27`, etc.), et le titre du périphérique débordait de l'écran.
   - *Solution :* Implémentation d'un formateur ergonomique traduisant instantanément tous les codes en noms clairs et conviviaux (`U`, `I`, `Flèche Haut`, `Échap`, `A / Croix`, `Gâchette RB / R1`, etc.) et réajustement des marges/tailles de polices pour un affichage parfaitement centré et sans coupure.
6. **Refonte Graphique, Fluidité des Mouvements & Moteur de Particules (v1.3.0) :**
   - *Problème :* Les combattants manquaient de vivacité et d'organicité (sprites statiques en posture de garde), et les coups manquaient de punch et d'effets visuels éclatants.
   - *Solution :*
     - Cycles de respiration et de balancement multi-images couplés à une onde sinusoïdale verticale.
     - Squash & stretch dynamique lors des sauts, atterrissages et réceptions de coups.
     - Ombres projetées au sol à double couche dégradée rétrécissant en l'air.
     - Hitstop (gel d'impact) et secousse d'écran pour un impact physique authentique digne de *Street Fighter II*.
     - Moteur de particules complet : étincelles d'impact rayonnantes dorées, déflexions de garde bleu-argenté, traînées d'armes courbées, nuages de poussière au sol et particules d'ambiance d'arène.
     - HUD arcade enrichi avec portraits de héros intégrés, barres de vie 3D biseautées, alerte critique rouge clignotante et compteur de combos pop-up (`2 HITS!`, `3 HITS!`).

---

## 11. 🦀 Refonte 3D (2.5D) avec Bevy Engine (Rust Edition 2024)

> **Version :** 2.0.0 (Architecture 3D Bevy ECS & Simulation Déterministe 60 Hz)  
> **Moteur :** Bevy 0.15.3 (Rust Edition 2021/2024)  
> **Format Frame Data :** RON (`assets/data/fighters/*.ron`)  
> **Format Configuration :** Serde JSON (`user_controls.json`)  

### 11.1. Architecture Découplée (Simulation 2D Entière vs Rendu 3D)
Conformément aux exigences strictes du cahier des charges et des jeux de combat professionnels compatibles rollback netcode (`bevy_ggrs`) :
1. **Simulation Logique 2D Entière (60 Hz stricts) :**
   - Aucune coordonnée flottante (`f32`) dans la logique de combat. Utilisation de sous-pixels entiers où `1 unité arcade = 1000 sous-unités`.
   - Limites de l'arène : largeur `480_000`, bornes strictement délimitées entre `X_MIN = 28_000` et `X_MAX = 452_000`, sol fixé à `GROUND_Y = 0` (axe vertical positif vers le haut).
   - **Gravité universelle :** Décrémentation systématique de `vy -= gravity` dès que `pos.y > GROUND_Y`, quel que soit l'état FSM (empêche tout bug de propulsion infinie hors-champ lors d'un knockdown aérien).
   - **Friction de glissade :** Rétention de 82 % de la vitesse horizontale par frame au sol (`vx = vx * 82 / 100`).
   - **Pushbox AABB symétrique :** Résolution instantanée de l'interpénétration physique des deux combattants.
2. **Rendu 3D (2.5D) Découplé :**
   - Le système `sync_fighter_to_3d_render` convertit les positions logiques `(x, y)` vers le monde 3D (`Transform.translation = Vec3::new((x/1000.0)/100.0 - 2.40, (y/1000.0)/100.0, 0.0)`).
   - Orientation face-à-face dynamique par rotation Y (`Quat::from_rotation_y(FRAC_PI_2)` / `-FRAC_PI_2`).
   - **Squash & Stretch procédural :** Modulation de `Transform.scale` sur les sauts (`1.18, 0.82, 1.18`), l'ascension (`0.90, 1.12, 0.90`) et l'atterrissage/impact, avec retour fluide vers `Vec3::ONE`.
   - **Caméra 3D Dynamique (`FightCamera`) :** Zoom avant/arrière fluide calculé d'après l'écartement des combattants, centrage automatique et secousse d'écran chaotique amortie (`CameraShake`).
   - **3 Arènes 3D PBR :** *La Clairière de Wesmere*, *La Salle du Château de Dan'Tonk*, et *Les Cavernes de Lave de Knalga*.

### 11.2. Externalisation Totale de la Frame Data en RON (`assets/data/fighters/`)
Toutes les statistiques et boîtes de collisions sont déclarées dans des fichiers `.ron` :
- `swordsman.ron` (L'Épéiste Loyaliste — Shoto équilibré) :
  - *Étincelle Arcanique* (`special_qcf_p`, 236 + P) : Projectile blanc/bleu.
  - *Lame Ascendante* (`special_dp_p`, 623 + P) : Anti-aérien invulnérable au startup (`invulnerable_startup: true`).
  - *Frappe Tournoyante* (`special_qcb_k`, 214 + K) : Avancée multi-hits écrasant les coups bas (`low_crush: true`).
- `orcish_grunt.ron` (Le Guerrier Orque — Brawler lourd) :
  - *Charge Bestiale* (`special_charge_p`, [4]6 + P) : Ruée d'assaut après 1,5s (90 frames) de charge infligeant un knockdown.
  - *Écrasement Sismique* (`special_qcb_p`, 214 + P) : Frappe au sol Low avec recul prononcé.
  - *Hachoir du Nord* (`special_dp_p`, 623 + P) : Saut parabolique brisant la garde basse (`hit_type: Overhead`).
- `red_mage.ron` (Le Mage Rouge — Zoner arcanique) :
  - *Boule de Feu* (`special_qcf_p`, 236 + P) : Projectile pyrotechnique.
  - *Pas Éthéré* (`special_dp_p`, 623 + P/K) : Téléportation d'esquive invulnérable.
  - *Pilier de Flammes* (`special_qcb_p`, 214 + P) : Éruption verticale anti-aérienne infligeant un knockdown.

### 11.3. Arborescence du Projet Rust
```
wesnoth-fighter-3d/
├── Cargo.toml
├── assets/
│   └── data/
│       └── fighters/
│           ├── swordsman.ron
│           ├── orcish_grunt.ron
│           └── red_mage.ron
├── src/
│   ├── lib.rs
│   ├── main.rs
│   ├── core/
│   │   ├── mod.rs
│   │   └── constants.rs
│   ├── combat/
│   │   ├── mod.rs
│   │   ├── frame_data.rs
│   │   └── combat_system.rs
│   ├── simulation/
│   │   ├── mod.rs
│   │   ├── components.rs
│   │   ├── input.rs
│   │   ├── physics.rs
│   │   └── match_sim.rs
│   ├── render3d/
│   │   ├── mod.rs
│   │   ├── camera.rs
│   │   ├── fighter_renderer.rs
│   │   ├── mesh_builder.rs
│   │   ├── stages.rs
│   │   └── particles.rs
│   ├── ai/
│   │   ├── mod.rs
│   │   └── cpu_controller.rs
│   └── ui/
│       ├── mod.rs
│       ├── controls.rs
│       ├── hud.rs
│       └── menus.rs
└── tests/
    ├── frame_data_test.rs
    ├── physics_and_combat_test.rs
    └── gameplay_simulator.rs
```

### 11.4. Commandes de Validation CLI
- `cargo test --test frame_data_test` : Valide le chargement et la conformité des 3 fichiers `.ron`.
- `cargo test --test physics_and_combat_test` : Valide la gravité universelle, la friction, les bornes d'arène, les pushboxes et les règles de garde SF2.
- `cargo test --test gameplay_simulator` : Valide à 100 % les 5 scénarios automatisés (navigation menus, physique, collisions/garde, input buffer/projectiles, déroulé de match 60 Hz IA vs IA).
- `cargo run -- --headless` : Exécute le simulateur complet de combat à 60 Hz en mode console sans affichage de fenêtre.
- `cargo run` : Lance le jeu complet avec rendu 3D Bevy, modèles PBR, caméra dynamique et arènes.

