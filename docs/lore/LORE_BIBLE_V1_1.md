# 📜 BIBLE LORE & SPÉCIFICATION MARTIALE — WESNOTH FIGHTERS `v1.1`

> **Document de Référence Canonique — Phase 2 (`PAG-V11-LORE-CONCEPT-01`)**  
> **Auteur** : `dev-lore-narrative` (Pôle 2 — Production de Jeu Spécialisée)  
> **Univers** : *The Battle for Wesnoth* (Continent d'Irdya — Grande Terre)  
> **Standard Contrôles** : **Xbox Controller First** (`X`, `Y`, `B`, `A`, `LB`, `RB`, `LT`, `RT`, `D-Pad / Stick`) — Mapping clavier configurable pour J1/J2 en option.  
> **Destinataires** : Concept Art (`dev-art-director-concept`), Personnages 3D (`dev-character-artist`), Environnement (`dev-environment-prop-artist`), Rigging/Animation (`dev-rigging-animation`), Gameplay 60 Hz (`dev-gameplay-combat`), Audio (`dev-audio-sound-designer`), UI/HUD (`dev-ui-hud-ux`).

---

## 0. PRINCIPES D'ANCRAGE CANONIQUE, LISIBILITÉ & ERGONOMIE MANETTE XBOX

1. **Fidélité stricte à Irdya** : Chaque nom de lieu, d'arme, d'ordre militaire ou de clan est directement ancré dans la géographie et l'histoire canonique de *The Battle for Wesnoth* (Weldyn, Elensefar, Halstead, Sceptre de Feu, Barag Gór, Tirigaz).
2. **Esthétique Médiévale-Fantastique Noble & Sombre** : Pas de high-fantasy clinquante ni de proportions cartoon exagérées. L'acier porte les marques de campagne, le cuir est tanné par la boue et le givre, les blasons expriment une appartenance politique et martiale réelle.
3. **Lisibilité de Jeu de Combat 2.5D (`60 Hz`)** :
   - Les équipements (capes courtes, spallières différenciées, armes bien détachées) sont conçus pour ne **jamais** occulter les jambes, les pieds ni les poses clés (*startup / active / recovery*).
4. **Standardisation 100 % Manette Xbox ("Xbox Controller First")** :
   - *Wesnoth Fighters* est pensé avant tout pour une prise en main immédiate à la **manette Xbox** (avec possibilité de configurer un mapping clavier pour J1 ou J2 dans les options).
   - **Référentiel Officiel des Boutons Xbox** :
     - **`X`** = Coup Rapide (*Light*)
     - **`Y`** = Coup Médian (*Medium*)
     - **`B`** = Coup Lourd (*Heavy*)
     - **`A`** = Coup Spécial / Compétence Martiale (*Special*)
     - **`LB`** (ou **`X + A`**) = Choppe / Déchoppe (*Throw / Tech*)
     - **`RB`** = Ruée / Parade / Garde Macro (*Dash / Macro*)
     - **`LT`** = Provocation / Posture (*Taunt*)
     - **`RT`** (ou **`↓ ↘ → + RT`**) = Super Art (*Super*)
   - *Note moteur* : La notation technique FGC numpad (`5L`, `236`, etc.) est indiquée uniquement entre parenthèses secondaires pour l'architecture interne du moteur 60 Hz.

---

## 1. COMBATTANT 1 (`swordsman_weldyn`) — SIR KONRADIN D'ELENSEFAR

### 1.1 Identité & Ancrage Lore

| Champ | Spécification Canonique |
| :--- | :--- |
| **ID Technique** | `swordsman_weldyn` |
| **Nom Complet** | **Sir Konradin d'Elensefar** |
| **Titre / Unité Wesnoth** | Épéiste Loyaliste de Weldyn *(Loyalist Swordsman — Niveau 2)* |
| **Faction** | **Loyalistes de Weldyn** (Armée Royale du Royaume de Wesnoth) |
| **Alignement Wesnoth** | Loyal (*Lawful*) |
| **Origine & Parcours** | Né dans la cité portuaire disputée d'**Elensefar**, formé à l'escrime militaire dans les garnisons frontalières de la forteresse d'**Halstead**, puis promu au corps d'élite de la Citadelle de **Weldyn**. |
| **Motivation Narrative** | Maintenir l'ordre royal et l'honneur de la Couronne face aux raids venus des Terres du Nord ; prouver que la discipline d'acier de Wesnoth surclasse la fureur brute des clans. |

### 1.2 Silhouette, Équipement & Directives Visuelles (Concept Art & 3D)

* **Stature & Posture** : Athlétique, droite, port altier de duelliste militaire (`~1,83 m`). Garde semi-latérale disciplinée, épée longue pointée à mi-hauteur vers l'adversaire.
* **Armure** :
  * Cuirasse et tassettes en **acier poli satiné** (micro-rayures et marques d'usure réalistes sur les arêtes, zéro aspect plastique neuf).
  * **Épaulières asymétriques** : spallière gauche plus large et renforcée à ailette défensive (côté exposé en garde), spallière droite plus compacte et articulée pour libérer les coupes amples à une main et demie.
  * Gantelets articulés en acier avec renforts aux jointures ; grèves et solerets d'acier bien dessinés pour une lecture immédiate des coups bas (**`↓ + X`**, **`↓ + Y`**).
* **Héraldique & Textiles** :
  * **Tabard bleu royal** (`#1A3A7A`) bordé de galons **or terni** (`#D4AF37`), fendu à mi-cuisse et frappé sur la poitrine du blason stylisé du **Sceptre de Feu** (sceptre royal surmonté d'une gemme rubis enflammée).
  * **Cape courte bleu nuit** s'arrêtant strictement au niveau du bassin / haut des cuisses : **interdiction formelle qu'elle tombe sous les genoux** afin de préserver la lisibilité totale des déplacements, sauts et attaques basses.
  * Sous-tunique de lin sombre / gambison matelassé brun-ardoise aux plis serrés.
* **Tête & Casque** : Demi-heaume royal ouvert (*barbute / salade ouverte*) laissant le bas du visage et le regard découverts pour l'expressivité des intros/K.O., avec gorgerin d'acier ajusté.
* **Arme Principale** : **Épée longue bâtarde (une main et demie)** :
  * Garde droite en acier bruni à quillons légèrement évasés.
  * Fusée gainée de cuir sombre cordé, **pommeau massif en laiton ouvragé** (utilisé dans la choppe *Pommeau Royal* sur **`LB`** / **`X + A`**).
  * Lame droite à double tranchant avec gouttière centrale profonde et gravure discrète de la garnison de Weldyn.

### 1.3 Archétype & Identité Martiale

* **Archétype** : *All-Rounder / Footsies* (équilibré, maîtrise de la mi-distance, fondamentaux solides).
* **Forces** : Portée franche et propre sur les coups médians et bas (**`Stick/D-Pad Neutre + Y`**, **`↓ + Y`**, **`Stick/D-Pad Neutre + B`**), anti-air fiable (**`↓ + B`** et **`→ ↓ ↘ + X / Y / B`** ou **`↑ + A`**), avance rapide contrôlée (**`↓ ↘ → + X / Y / B`** ou **`→ + A`**), bonne conversion en combo.
* **Faiblesses** : Dégâts bruts unitaires inférieurs aux poids lourds, absence d'hyper-armure sur les spéciaux standards, vulnérable s'il est acculé dans le coin sans jauge Super (**`RT`**).
* **Identité Audio / VFX** : Claquement d'acier pur, sifflement de lame tendue, pas cadencés sur pierre ; VFX sobres de traînées d'acier argenté rehaussées d'éclats **or et rubis** (évocation symbolique du Sceptre de Feu) sur les coups spéciaux (**`A`**) et le Super (**`RT`**).

### 1.4 Liste Complète des Coups (`swordsman_weldyn` — Commandes Manette Xbox)

| Commande Manette Xbox *(Moteur 60 Hz)* | Type | Nom Canonique du Coup | Description Martiale & Rôle Combat |
| :--- | :--- | :--- | :--- |
| **`Stick/D-Pad Neutre + X`** *(5L)* | Coup Rapide | **Estoc de Garde** | Coup de pointe sec à une main depuis la garde haute. Démarrage très rapide pour casser la pression proche. |
| **`↓ + X`** *(2L)* | Coup Rapide Bas | **Taille Basse aux Grèves** | Fente accroupie rasant le sol, frappant bas les tibias (*Low*). Sert de poke rapide et d'amorce de mix-up. |
| **`Stick/D-Pad Neutre + Y`** *(5M)* | Coup Médian | **Fauchage d'Halstead** | Taille horizontale contrôlée à une main et demie. Outil central de *footsies* à mi-distance. |
| **`↓ + Y`** *(2M)* | Coup Médian Bas | **Estoc Rampant** | Avancée glissée en fente basse, lame tendue au ras du dallage (*Low*). Excellente allonge, annulable en coup spécial (**`A`**). |
| **`Stick/D-Pad Neutre + B`** *(5H)* | Coup Lourd | **Grand Taillant du Sceptre** | Ample taille diagonale à deux mains. Gros dégâts, fort *hitstun* et recul notable sur garde. |
| **`↓ + B`** *(2H)* | Anti-Air Lourd | **Fauche Montante d'Acier** | Grand arc ascendant depuis le sol au-dessus de la tête. Anti-air normal principal et *launcher* de combo. |
| **`Saut + X`** *(j.L)* | Aérien Rapide | **Pointe en Chute** | Estoc court dirigé vers l'avant-bas en saut, idéal pour les affrontements air-air. |
| **`Saut + Y`** *(j.M)* | Aérien Médian | **Croissant de Garde** | Coup circulaire horizontal en plein saut permettant un bon contrôle d'espace aérien (*cross-up* possible). |
| **`Saut + B`** *(j.H)* | Aérien Lourd | **Taille Plongeante d'Elensefar** | Coupe lourde à deux mains vers le bas pour initier un combo au sol (*jump-in*). |
| **`LB`** ou **`X + A`** *(L+M)* | Choppe / Déchoppe | **Pommeau Royal** | Saisie du col adverse à la main gauche, frappe sèche du pommeau en laiton au sternum, puis projection contrôlée au sol. |
| **`LT`** *(Taunt)* | Provocation / Posture | **Salut de la Citadelle** | Redresse la lame devant le visage en posture d'honneur wesnothienne. |
| **`↓ ↘ → + X / Y / B`** ou **`→ + A`** *(236L/M/H)* | Spécial | **Fente Solaire de Weldyn** | Percée linéaire rapide, lame alignée à deux mains dans un sillage doré. **`X`** : rapide et sûr en garde ; **`Y`** : portée moyenne ; **`B`** : longue avancée traversante provoquant une projection au sol (*knockdown*). |
| **`→ ↓ ↘ + X / Y / B`** ou **`↑ + A`** *(623L/M/H)* | Spécial Anti-Air | **Garde Montante d'Halstead** | Pas chassé suivi d'une ascension tranchante en vrille verticale. Anti-air invincible au démarrage contre les attaques aériennes (**`Y`**/**`B`** plus hauts et punitifs, mais très punissables s'ils ratent). |
| **`↓ ↘ → ↓ ↘ → + RT`** ou **`RT`** *(236236H)* | Super Art | **Jugement de la Couronne** | Enchaînement cinématique : parade d'épée suivie de trois tailles croisées fulgurantes dessinant l'éclat du Sceptre de Feu, conclues par une estoc frontale embrasée d'or et de rubis projetant l'adversaire à l'autre bout de la cour. |

### 1.5 Répliques Canoniques (FR — Doublage / Sous-titres UI)

* **Intro (Générique)** : *« Par l'acier de Weldyn et la mémoire d'Haldric, garde ta lame haute ! »*
* **Intro (vs Grashnak)** : *« Arrière, brute des Terres du Nord ! La Citadelle ne pliera jamais devant ta horde ! »*
* **Provocation (`LT`)** : *« Ta garde est ouverte. Apprends la discipline royale. »*
* **Efforts / Coups clés** :
  * **`↓ ↘ → + X/Y/B`** ou **`→ + A`** (*Fente Solaire de Weldyn*) : *« Fente royale ! »* / *« Transperce ! »*
  * **`→ ↓ ↘ + X/Y/B`** ou **`↑ + A`** (*Garde Montante d'Halstead*) : *« Garde d'Halstead ! »*
  * **`↓ ↘ → ↓ ↘ → + RT`** ou **`RT`** (*Jugement de la Couronne*) : *« Au nom du Sceptre de Feu... À genoux ! »*
* **K.O. subi / Défaite** : *« Mon bras faiblit... mais Weldyn tiendra... »* / *« Impossible... la ligne est rompue... »*
* **Victoire (Générique)** : *« La victoire appartient à ceux qui respectent l'acier et le devoir. »*
* **Victoire (vs Grashnak)** : *« Retourne hurler dans les neiges de Tirigaz, guerrier. Ces pierres sont royales. »*

---

## 2. COMBATTANT 2 (`grunt_northerner`) — GRASHNAK BRISE-CRÂNE

### 2.1 Identité & Ancrage Lore

| Champ | Spécification Canonique |
| :--- | :--- |
| **ID Technique** | `grunt_northerner` |
| **Nom Complet** | **Grashnak Brise-Crâne** |
| **Titre / Unité Wesnoth** | Guerrier Orque des Tribus du Nord *(Orcish Grunt — Niveau 1 vétéran)* |
| **Faction** | **Tribus Orques du Nord** (*Northerners* — Clans de **Tirigaz** et **Barag Gór**) |
| **Alignement Wesnoth** | Chaotique (*Chaotic*) |
| **Origine & Parcours** | Élevé dans les fosses sanglantes du port nordique de **Tirigaz**, aguerri lors des combats pour le maintien du Conseil de **Barag Gór**. Brisé puis reforgé par la loi du plus fort, il mène les avant-gardes orques jusque sous les murailles humaines. |
| **Motivation Narrative** | Écraser l'arrogance dorée des Loyalistes, arracher un trophée de fer royal et prouver que seule la force brute règne sur le Grand Continent. |

### 2.2 Silhouette, Équipement & Directives Visuelles (Concept Art & 3D)

* **Stature & Posture** : Massif, épaules extrêmement larges, musculature noueuse et épaisse (`~2,02 m` redressé, mais **`~1,88 m` en posture de combat voûtée**). Buste penché vers l'avant, tête rentrée entre les épaules, centre de gravité bas et prédateur — **contraste de silhouette immédiat** avec la posture droite de Sir Konradin.
* **Anatomie & Carnation** :
  * Peau **vert-olive sombre et calleuse** (`#4B5937`), parcourue de cicatrices blanchâtres en relief (torse, épaule, joue) et de peintures claniques asymétriques noir-suie / ocre rouge.
  * Mâchoire proéminente avec deux crocs inférieurs jaunâtres légèrement asymétriques (un croc ébréché), regard ambre injecté de sang, crête de cheveux noirs tressés avec anneaux de fer.
* **Armure & Équipement** :
  * **Spallières de fer noir clouté** lourdes et irrégulières, sanglées par d'épais harnais de cuir croisés sur le torse nu partiellement protégé par des plaques de fer martelé.
  * **Fourrure de loup des neiges** (blanc-gris sale et givré) recouvrant le col et les épaules sous les spallières, ancrant visuellement le climat glacial du Nord.
  * **Pagne de cuir lourd** renforcé de lanières métalliques, chaînes courtes et ossements rituels, s'arrêtant au-dessus du genou ; protège-tibias de cuir bouilli cerclés de fer laissant les chevilles et pieds cloutés parfaitement lisibles pour les coups bas (**`↓ + X`**, **`↓ + Y`**).
  * Brassards épais en fer noir clouté sur les avant-bras (utilisés pour les frappes au poing **`Stick/D-Pad Neutre + X`** et l'absorption d'hyper-armure).
* **Arme Principale** : **Hache-couperet orque massive (*Orcish Cleaver-Axe*)** :
  * Large lame lourde en fer noir brut martelé, tranchant épais et **cranté**, entaillé par d'innombrables batailles.
  * Manche court et robuste gainé de lanières de cuir ensanglantées, terminé par un sabot contrepoids en pointe de fer.

### 2.3 Archétype & Identité Martiale

* **Archétype** : *Heavy Brawler / Power* (cogneur lourd à fort impact, pression écrasante à courte/moyenne portée).
* **Forces** : Dégâts bruts très élevés, *hitstop* massif et forte pression sur la garde (*chip* / *blockstun* importants), **hyper-armure** sur certains coups spéciaux (**`↓ ↙ ← + Y / B`** ou **`← + A`**, **`↓ ↘ → + B`**) permettant de traverser les pokes adverses.
* **Faiblesses** : *Startup* plus lent sur les coups moyens (**`Y`**) et lourds (**`B`**), *recovery* vulnérable en cas d'esquive ou de garde adverse (*whiff punish*), boîte de collision (*hurtbox*) plus large.
* **Identité Audio / VFX** : Impact sourd d'enclume et de chair, crissement de fer brut, grognements graves ; VFX terreux d'étincelles **rouge-braise**, éclats de poussière de pierre et ondes de choc sombres au sol.

### 2.4 Liste Complète des Coups (`grunt_northerner` — Commandes Manette Xbox)

| Commande Manette Xbox *(Moteur 60 Hz)* | Type | Nom Canonique du Coup | Description Martiale & Rôle Combat |
| :--- | :--- | :--- | :--- |
| **`Stick/D-Pad Neutre + X`** *(5L)* | Coup Rapide | **Coup de Poing Ferré** | Direct brutal du poing gauche ganté de fer clouté. Coup d'interruption le plus rapide de Grashnak. |
| **`↓ + X`** *(2L)* | Coup Rapide Bas | **Balayage de Botte Cloutée** | Coup de pied rasant lourd en appui bas (*Low*). Maintient la pression au corps à corps. |
| **`Stick/D-Pad Neutre + Y`** *(5M)* | Coup Médian | **Revers du Couperet** | Frappe transversale violente à une main avec le plat/tranchant de la hache. Plus lent que celui de Konradin, mais bien plus punitif. |
| **`↓ + Y`** *(2M)* | Coup Médian Bas | **Taille Rasante de Barag Gór** | Large fauchage au ras du sol avec la hache-couperet (*Low*). Couvre beaucoup d'espace horizontal. |
| **`Stick/D-Pad Neutre + B`** *(5H)* | Coup Lourd | **Brise-Bouclier** | Abattage diagonal massif à deux mains. Énorme *blockstun*, repousse fortement l'adversaire et détruit la confiance en garde. |
| **`↓ + B`** *(2H)* | Anti-Air Lourd | **Uppercut d'Enclume** | Remontée violente de la hache de bas en haut avec tout le poids du buste. Anti-air dévastateur à très fort *hitstop*. |
| **`Saut + X`** *(j.L)* | Aérien Rapide | **Coup de Coude d'Assaut** | Frappe sèche du coude ferré en l'air, rapide pour contester un saut adverse. |
| **`Saut + Y`** *(j.M)* | Aérien Médian | **Fauchage Aérien Cranté** | Balayage large de la hache en plein saut avec arc horizontal généreux. |
| **`Saut + B`** *(j.H)* | Aérien Lourd | **Écrasement Tombant** | Descente brutale hache levée à deux mains, écrasant les défenseurs debout ou accroupis. |
| **`LB`** ou **`X + A`** *(L+M)* | Choppe / Déchoppe | **Écrasement du Clan** | Saisie brutale à une main par l'épaule, violent coup de front en pleine face suivi d'une projection lourde au dallage. |
| **`LT`** *(Taunt)* | Provocation / Posture | **Cri de Guerre de Tirigaz** | Frappe le poitrail du poing ferré dans un rire guttural de défi. |
| **`↓ ↘ → + X / Y / B`** ou **`→ + A`** *(236L/M/H)* | Spécial | **Fendoir de Tirigaz** | Saut court suivi d'un abattage écrasant de la hache sur la pierre. **`X`** : démarrage rapide ; **`Y`** : avancée plus lointaine ; **`B`** : **hyper-armure (1 coup)** pendant la descente + onde d'impact faisant rebondir l'adversaire au sol (*ground bounce*). |
| **`↓ ↙ ← + X / Y / B`** ou **`← + A`** *(214L/M/H)* | Spécial | **Charge de Loup Noir** | Ruée sauvage épaule cloutée en avant dans une aura de suie et de fourrure hérissée. **`X`** : charge courte sûre ; **`Y`**/**`B`** : **hyper-armure (1 coup)** durant la course pour punir les coups lents et projectiles. |
| **`↓ ↘ → ↓ ↘ → + RT`** ou **`RT`** *(236236H)* | Super Art | **Fureur de la Horde du Nord** | Rugissement de guerre proche brisant la posture adverse, suivi de trois coups de hache-couperet en furie croisée puis d'un saut écrasant final fendant la dalle sous une gerbe de braises rouges. |

### 2.5 Répliques Canoniques (FR — Doublage / Sous-titres UI)

* **Intro (Générique)** : *« Du sang, du fer et des os brisés ! Viens mourir sous ma lame ! »*
* **Intro (vs Sir Konradin)** : *« Un joli pantin d'acier doré ! Voyons quel bruit fait ta boîte quand je l'ouvre ! »*
* **Provocation (`LT`)** : *« Tu frappes comme un gobelin affamé ! Recommence ! »*
* **Efforts / Coups clés** :
  * **`↓ ↘ → + X/Y/B`** ou **`→ + A`** (*Fendoir de Tirigaz*) : *« Fends la pierre ! »* / *« Crève ! »*
  * **`↓ ↙ ← + X/Y/B`** ou **`← + A`** (*Charge de Loup Noir*) : *« Hors de mon chemin ! »*
  * **`↓ ↘ → ↓ ↘ → + RT`** ou **`RT`** (*Fureur de la Horde du Nord*) : *« Pour Barag Gór ! ÉCRASEZ-LES TOUS ! »*
* **K.O. subi / Défaite** : *« Grrr... pas... pas par un homme de fer... »* / *« Le Nord... se vengera... »*
* **Victoire (Générique)** : *« HAHAHA ! Voilà ce que valent les faibles devant les clans ! »*
* **Victoire (vs Sir Konradin)** : *« Ton beau Sceptre ne t'a pas sauvé, chevalier ! Tes terres sont à nous ! »*

---

## 3. ARÈNE 1 (`stage_weldyn_courtyard`) — COUR D'HONNEUR DE LA CITADELLE DE WELDYN

### 3.1 Contexte Narratif & Géographique

Établie au cœur de **Weldyn**, capitale fortifiée du Royaume de Wesnoth fondée par le Roi Haldric Ier, la **Cour d'Honneur** sert habituellement aux serments des chevaliers et aux parades de la Garde Royale. Aujourd'hui, à l'heure grave où les éclaireurs des Tribus du Nord franchissent les défenses extérieures, ses dalles millénaires deviennent le théâtre d'un duel décisif entre l'ordre loyaliste et la brutalité des clans.

### 3.2 Architecture, Matériaux & Lisibilité 3 Plans (Conforme `ADR-004`)

| Plan Spatial | Éléments Architecturaux & Props | Matériaux PBR & Palette | Contrainte de Lisibilité (`ADR-004`) |
| :--- | :--- | :--- | :--- |
| **Plan 1 : Sol de Combat (`Z = 0`)** | Large esplanade plane de **dallage de pierre royale** rectangulaire, bordée de caniveaux de pierre taillée et d'une frise géométrique centrale discrète marquant le centre d'arène. | Pierre calcaire gris-beige chaude, joints nets faiblement creusés, légère patine d'usure et reflets rasants modérés (`Roughness` ~0.65–0.80). | **Zéro obstacle physique**, zéro dénivelé, contraste local doux sur le sol pour lire nettement les ombres portées et les appuis des combattants. |
| **Plan 2 : Périmètre Intermédiaire (`Z = -4 m à -9 m`)** | Colonnes royales cannelées, murets d'honneur bas, **braseros en fer forgé** montés sur trépieds de pierre, et **hautes bannières bleu royal et or** (blason du Sceptre de Feu) suspendues aux hampes. | Fer forgé martelé sombre, flammes ambre/orangées animées, tissu lourd brodé bleu royal (`#1A3A7A`) et or (`#D4AF37`). | Les braseros fournissent un contre-jour chaud latéral cohérent ; les bannières restent espacées hors de la zone de lecture directe des têtes/armes. |
| **Plan 3 : Arrière-Plan (`Z < -12 m`)** | **Remparts crénelés de la Citadelle de Weldyn**, tours de guet anguleuses, porte fortifiée à herse levée et beffroi lointain sous un ciel crépusculaire nuageux. | Pierre grise froide/ardoise désaturée, tuiles sombres de Wesnoth, voile de brume atmosphérique dorée/ardoise. | **Contraste maîtrisé selon `ADR-004`** : luminance réduite, désaturation progressive et brume de profondeur en arrière-plan pour détacher sans ambiguïté Konradin (acier/bleu/or) et Grashnak (vert-olive/fer noir/fourrure blanche). |

### 3.3 Ambiance Lumineuse & Sonore de l'Arène

* **Éclairage de scène** : Fin d'après-midi solennelle (*Golden/Slate Dusk*). Soleil bas rasant de biais dessinant des ombres longues en arrière-plan sans aveugler le plan de combat, complété par la lueur chaude des braseros sur les rebords de la cour.
* **Couche Audio d'Arène** :
  * Claquement souple du vent dans les grandes bannières de Weldyn.
  * Crépitement grave et régulier des braseros de fer forgé.
  * Impacts secs et minéraux des bottes ferrées / lourdes sur le dallage calcaire.
  * Thème musical épique médiéval-symphonique de Weldyn (cuivres nobles, cordes tendues, tambours de marche).

---

## 4. FICHIERS STRUCTURÉS ASSOCIÉS (EXPLOITATION PIPELINE)

Pour automatiser l'intégration vers le Concept Art, le Gameplay `60 Hz`, l'Audio et l'UI (avec affichage natif **Manette Xbox**), les données canoniques de cette Bible sont également déclinées au format JSON dans `game/data/lore/` :
* `game/data/lore/swordsman_weldyn.json`
* `game/data/lore/grunt_northerner.json`
* `game/data/lore/stage_weldyn_courtyard.json`
