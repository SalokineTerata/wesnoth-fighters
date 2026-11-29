---
name: pipeline-mixamo-mocap-retargeting
description: >-
  Use when rigging humanoid fighters via Mixamo or UniRig, importing Mixamo/Mocap FBX combat animations, cleaning root motion in Blender headless, and configuring SkeletonProfileHumanoid retargeting and AnimationTree in Godot 4.
---

# Pipeline Rigging & Retargeting Motion Capture (Mixamo $\rightarrow$ Blender $\rightarrow$ Godot 4)

## Workflow Éprouvé
1. **Auto-Rigging Pro** :
   - Personnage en **T-Pose** propre $\rightarrow$ **Adobe Mixamo** (auto-rigging squelette standard `mixamorig_*`) ou **UniRig** (open source).
2. **Acquisition d'Animations de Combat (Mixamo / ActorCore / CMU)** :
   - Télécharger les packs combat (*Idle, Walk Forward/Backward, Dash, Jump, Crouch, Punch Jab/Cross/Hook, Kick Low/High/Spin, Sword Slash/Thrust, Block, Hit React, Knockdown, Stand Up, Victory, Defeat*).
   - Format : **FBX Binary**, option *Without Skin* pour les animations supplémentaires, *In Place* coché pour la locomotion contrôlée par le code FGC.
3. **Nettoyage Blender Headless (`blender -b -P ...`)** :
   - Supprimer les échelles parasites (`Apply Scale`), normaliser le `Root` bone au sol, corriger toute dérive latérale (*foot-sliding*), couper les frames mortes au début des attaques pour un **Startup nerveux (4–12 frames)**, exporter en **`.glb`**.
4. **Retargeting Natif Godot 4 (`SkeletonProfileHumanoid`)** :
   - Dans les options d'import du personnage et des packs d'animation, associer le **`BoneMap` (`SkeletonProfileHumanoid`)** partagé.
   - Importer les clips en **`AnimationLibrary`** (`.res`) réutilisable par tous les combattants humanoïdes.
5. **State Machine Combat (`AnimationTree`)** :
   - Transitions instantanées (0.04–0.08 s max sur attaques/impacts) pilotées par la FSM 60 Hz (`ANIMATION_PROCESS_MANUAL` ou synchronisation déterministe par frame).
