#!/usr/bin/env python3
"""
Pipeline Rigging Humanoide, Skinning Analytique & Bibliotheque 25 Animations Combat 60 Hz
Wesnoth Fighters Studio v2.0 (Org-v2.0.0) — ADR-002 & ADR-004

Rigging Blender 5.2.2 LTS Headless :
- Importe char_swordsman_weldyn.glb (1.82 m) et char_grunt_northerner.glb (1.98 m)
- Construit une Armature compatible Godot 4 SkeletonProfileHumanoid + Root (0,0,0) + WeaponSlot_R
- Applique un skinning multi-os anatomique doux (max 4 influences, 0 pincement, 0 cross-bleed)
- Attache Weapon_R a 100% sur WeaponSlot_R (enfant de RightHand)
- Genere 25 clips d'animation combat a 60 Hz avec IK analytique 2-os sur les jambes (0 foot-sliding)
  et synchronisation exacte Startup / Active / Recovery sur les JSON de simulation 60 Hz
- Exporte les .glb vers assets_pipeline/game_ready_glb/ ET game/assets/characters/
- Genere des planches contact multi-poses Cycles CPU pour inspection QA visuelle
"""
import argparse
import math
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

ROOT = Path(r"D:\dev\wesnoth-fighters")
GLB_DIR = ROOT / "assets_pipeline" / "game_ready_glb"
TEX_DIR = GLB_DIR / "textures"
GAME_CHAR_DIR = ROOT / "game" / "assets" / "characters"
RENDERS_DIR = ROOT / "assets_pipeline" / "sculpted_highpoly" / "renders"

GAME_CHAR_DIR.mkdir(parents=True, exist_ok=True)
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

FPS = 60


# ==============================================================================
# 1. DEFINITION ANATOMIQUE DES SQUELETTES (BLENDER Z-UP, -Y FORWARD, -X RIGHT)
# ==============================================================================

def get_skeleton_spec(char_id: str) -> dict:
    if char_id == "swordsman_weldyn":
        return {
            "height": 1.82,
            "weapon_grip": Vector((-0.5495, -0.2944, 1.0128)),
            "ankle_z": 0.105,
            "foot_ball_z": 0.025,
            "toe_split_y": -0.145,
            "arm_x_min": 0.215,
            "arm_z_min": 0.90,
            "leg_z_max": 0.90,
            "neck_z": 1.46,
            "bones": {
                # (head, tail, parent, roll_deg, skin_radius)
                "Root": (Vector((0.0, 0.0, 0.0)), Vector((0.0, -0.25, 0.0)), None, 0.0, 0.0),
                "Hips": (Vector((0.0, -0.020, 0.900)), Vector((0.0, -0.020, 1.015)), "Root", 0.0, 0.16),
                "Spine": (Vector((0.0, -0.020, 1.015)), Vector((0.0, -0.022, 1.155)), "Hips", 0.0, 0.16),
                "Chest": (Vector((0.0, -0.022, 1.155)), Vector((0.0, -0.024, 1.310)), "Spine", 0.0, 0.18),
                "UpperChest": (Vector((0.0, -0.024, 1.310)), Vector((0.0, -0.022, 1.455)), "Chest", 0.0, 0.18),
                "Neck": (Vector((0.0, -0.022, 1.455)), Vector((0.0, -0.032, 1.545)), "UpperChest", 0.0, 0.09),
                "Head": (Vector((0.0, -0.032, 1.545)), Vector((0.0, -0.048, 1.770)), "Neck", 0.0, 0.16),

                "LeftShoulder": (Vector((0.055, -0.022, 1.395)), Vector((0.175, -0.020, 1.375)), "UpperChest", 0.0, 0.09),
                "LeftUpperArm": (Vector((0.175, -0.020, 1.375)), Vector((0.385, -0.042, 1.245)), "LeftShoulder", 0.0, 0.09),
                "LeftLowerArm": (Vector((0.385, -0.042, 1.245)), Vector((0.5495, -0.2944, 1.0128)), "LeftUpperArm", 0.0, 0.08),
                "LeftHand": (Vector((0.5495, -0.2944, 1.0128)), Vector((0.595, -0.345, 0.960)), "LeftLowerArm", 0.0, 0.08),

                "RightShoulder": (Vector((-0.055, -0.022, 1.395)), Vector((-0.175, -0.020, 1.375)), "UpperChest", 0.0, 0.09),
                "RightUpperArm": (Vector((-0.175, -0.020, 1.375)), Vector((-0.385, -0.042, 1.245)), "RightShoulder", 0.0, 0.09),
                "RightLowerArm": (Vector((-0.385, -0.042, 1.245)), Vector((-0.5495, -0.2944, 1.0128)), "RightUpperArm", 0.0, 0.08),
                "RightHand": (Vector((-0.5495, -0.2944, 1.0128)), Vector((-0.595, -0.345, 0.960)), "RightLowerArm", 0.0, 0.08),
                "WeaponSlot_R": (Vector((-0.5495, -0.2944, 1.0128)), Vector((-0.5495, -0.4500, 1.0128)), "RightHand", 0.0, 0.0),

                "LeftUpperLeg": (Vector((0.115, -0.018, 0.875)), Vector((0.168, -0.015, 0.480)), "Hips", 0.0, 0.12),
                "LeftLowerLeg": (Vector((0.168, -0.015, 0.480)), Vector((0.205, -0.045, 0.105)), "LeftUpperLeg", 0.0, 0.10),
                "LeftFoot": (Vector((0.205, -0.045, 0.105)), Vector((0.215, -0.180, 0.025)), "LeftLowerLeg", 0.0, 0.09),
                "LeftToes": (Vector((0.215, -0.180, 0.025)), Vector((0.218, -0.255, 0.015)), "LeftFoot", 0.0, 0.08),

                "RightUpperLeg": (Vector((-0.115, -0.018, 0.875)), Vector((-0.168, -0.015, 0.480)), "Hips", 0.0, 0.12),
                "RightLowerLeg": (Vector((-0.168, -0.015, 0.480)), Vector((-0.205, -0.045, 0.105)), "RightUpperLeg", 0.0, 0.10),
                "RightFoot": (Vector((-0.205, -0.045, 0.105)), Vector((-0.215, -0.180, 0.025)), "RightLowerLeg", 0.0, 0.09),
                "RightToes": (Vector((-0.215, -0.180, 0.025)), Vector((-0.218, -0.255, 0.015)), "RightFoot", 0.0, 0.08),
            },
        }
    elif char_id == "grunt_northerner":
        return {
            "height": 1.98,
            "weapon_grip": Vector((-0.6359, -0.3432, 1.2031)),
            "ankle_z": 0.105,
            "foot_ball_z": 0.025,
            "toe_split_y": -0.155,
            "arm_x_min": 0.245,
            "arm_z_min": 1.05,
            "leg_z_max": 0.90,
            "neck_z": 1.56,
            "bones": {
                "Root": (Vector((0.0, 0.0, 0.0)), Vector((0.0, -0.25, 0.0)), None, 0.0, 0.0),
                "Hips": (Vector((0.0, -0.035, 0.900)), Vector((0.0, -0.030, 1.035)), "Root", 0.0, 0.18),
                "Spine": (Vector((0.0, -0.030, 1.035)), Vector((0.0, -0.025, 1.195)), "Hips", 0.0, 0.18),
                "Chest": (Vector((0.0, -0.025, 1.195)), Vector((0.0, -0.045, 1.380)), "Spine", 0.0, 0.21),
                "UpperChest": (Vector((0.0, -0.045, 1.380)), Vector((0.0, -0.075, 1.545)), "Chest", 0.0, 0.21),
                "Neck": (Vector((0.0, -0.075, 1.545)), Vector((0.0, -0.115, 1.655)), "UpperChest", 0.0, 0.11),
                "Head": (Vector((0.0, -0.115, 1.655)), Vector((0.0, -0.175, 1.925)), "Neck", 0.0, 0.18),

                "LeftShoulder": (Vector((0.075, -0.065, 1.500)), Vector((0.220, -0.070, 1.520)), "UpperChest", 0.0, 0.11),
                "LeftUpperArm": (Vector((0.220, -0.070, 1.520)), Vector((0.515, -0.075, 1.445)), "LeftShoulder", 0.0, 0.12),
                "LeftLowerArm": (Vector((0.515, -0.075, 1.445)), Vector((0.6359, -0.3432, 1.2031)), "LeftUpperArm", 0.0, 0.10),
                "LeftHand": (Vector((0.6359, -0.3432, 1.2031)), Vector((0.680, -0.405, 1.145)), "LeftLowerArm", 0.0, 0.09),

                "RightShoulder": (Vector((-0.075, -0.065, 1.500)), Vector((-0.220, -0.070, 1.520)), "UpperChest", 0.0, 0.11),
                "RightUpperArm": (Vector((-0.220, -0.070, 1.520)), Vector((-0.515, -0.075, 1.445)), "RightShoulder", 0.0, 0.12),
                "RightLowerArm": (Vector((-0.515, -0.075, 1.445)), Vector((-0.6359, -0.3432, 1.2031)), "RightUpperArm", 0.0, 0.10),
                "RightHand": (Vector((-0.6359, -0.3432, 1.2031)), Vector((-0.680, -0.405, 1.145)), "RightLowerArm", 0.0, 0.09),
                "WeaponSlot_R": (Vector((-0.6359, -0.3432, 1.2031)), Vector((-0.6359, -0.5000, 1.2031)), "RightHand", 0.0, 0.0),

                "LeftUpperLeg": (Vector((0.130, -0.035, 0.875)), Vector((0.190, -0.015, 0.470)), "Hips", 0.0, 0.14),
                "LeftLowerLeg": (Vector((0.190, -0.015, 0.470)), Vector((0.220, -0.040, 0.105)), "LeftUpperLeg", 0.0, 0.11),
                "LeftFoot": (Vector((0.220, -0.040, 0.105)), Vector((0.235, -0.190, 0.025)), "LeftLowerLeg", 0.0, 0.10),
                "LeftToes": (Vector((0.235, -0.190, 0.025)), Vector((0.240, -0.270, 0.015)), "LeftFoot", 0.0, 0.09),

                "RightUpperLeg": (Vector((-0.130, -0.035, 0.875)), Vector((-0.190, -0.015, 0.470)), "Hips", 0.0, 0.14),
                "RightLowerLeg": (Vector((-0.190, -0.015, 0.470)), Vector((-0.220, -0.040, 0.105)), "RightUpperLeg", 0.0, 0.11),
                "RightFoot": (Vector((-0.220, -0.040, 0.105)), Vector((-0.235, -0.190, 0.025)), "RightLowerLeg", 0.0, 0.10),
                "RightToes": (Vector((-0.235, -0.190, 0.025)), Vector((-0.240, -0.270, 0.015)), "RightFoot", 0.0, 0.09),
            },
        }
    else:
        raise ValueError(f"Unknown char_id: {char_id}")


# ==============================================================================
# 2. UTILITAIRES MATERIAUX ORM LOSSLESS & SKINNING ANALYTIQUE
# ==============================================================================

def load_image_cached(path: Path, colorspace: str = "sRGB"):
    if path.name in bpy.data.images:
        img = bpy.data.images[path.name]
    else:
        img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = colorspace
    return img


def apply_lossless_orm_material(char_id: str, objs: list):
    bc_path = TEX_DIR / f"{char_id}_BaseColor.png"
    nor_path = TEX_DIR / f"{char_id}_Normal.png"
    orm_path = TEX_DIR / f"{char_id}_ORM.png"

    mat = bpy.data.materials.new(name=f"MAT_{char_id}_PBR")
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.location = (-350, 260)
    t_bc.image = load_image_cached(bc_path, "sRGB")
    nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.location = (-450, -20)
    t_orm.image = load_image_cached(orm_path, "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-160, -20)
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_ng = bpy.data.node_groups.get("glTF Material Output") or bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    if "Occlusion" not in gltf_ng.interface.items_tree:
        gltf_ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    g_node = nt.nodes.new("ShaderNodeGroup")
    g_node.node_tree = gltf_ng
    g_node.location = (180, -320)
    nt.links.new(sep.outputs["Red"], g_node.inputs["Occlusion"])

    t_nor = nt.nodes.new("ShaderNodeTexImage")
    t_nor.location = (-450, -320)
    t_nor.image = load_image_cached(nor_path, "Non-Color")
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-120, -320)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = True


def point_segment_dist(p: Vector, a: Vector, b: Vector) -> tuple[float, float]:
    ab = b - a
    len_sq = ab.length_squared
    if len_sq < 1e-8:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / len_sq))
    proj = a + ab * t
    return (p - proj).length, t


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = _clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def assign_analytical_skin_weights(body_obj, arm_obj, fighter_key: str):
    """
    Skinning analytique sans déchirure (ADR-002 §8.3, Correctif 3).
    1. Poids initiaux par distance aux segments osseux, avec zones de mélange
       CONTINUES (cape dorsale, pans de tabard/pagne, chevilles) : aucun seuil
       binaire gauche/droite sur le plan sagittal.
    2. Diffusion laplacienne topologique (6 itérations, lambda = 0.45) sur le
       graphe d'arêtes, yeux exclus, puis top-4 + renormalisation stricte.
    """
    spec = get_skeleton_spec(fighter_key)
    bones_spec = spec["bones"]

    body_obj.vertex_groups.clear()
    vg_map = {}
    for bname in bones_spec.keys():
        vg_map[bname] = body_obj.vertex_groups.new(name=bname)

    arm_x_min = spec["arm_x_min"]
    arm_z_min = spec["arm_z_min"]
    leg_z_max = spec["leg_z_max"]
    ankle_z = spec["ankle_z"]
    toe_split_y = spec["toe_split_y"]
    neck_z = spec["neck_z"]

    left_arm_bones = ["LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand"]
    right_arm_bones = ["RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand"]
    left_leg_bones = ["LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "LeftToes"]
    right_leg_bones = ["RightUpperLeg", "RightLowerLeg", "RightFoot", "RightToes"]
    torso_bones = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head"]
    dorsal_chain = ["UpperChest", "Chest", "Spine", "Hips"]

    LAMBDA_SMOOTH = 0.45
    N_ITER = 6

    def is_eye(p) -> bool:
        return 1.56 <= p.z <= 1.67 and p.y < -0.075 and abs(p.x) < 0.058

    # ---------------------------------------------------------------- étape 1
    v_weights = {}
    eye_set = set()
    for v in body_obj.data.vertices:
        p = v.co
        if is_eye(p):
            eye_set.add(v.index)
            v_weights[v.index] = {"Head": 1.0}
            continue

        candidates = []
        mult = {}  # facteurs multiplicatifs continus par os

        if p.x > arm_x_min + 0.04 and p.z > arm_z_min:
            candidates = list(left_arm_bones)
        elif p.x < -(arm_x_min + 0.04) and p.z > arm_z_min:
            candidates = list(right_arm_bones)
        elif p.x > arm_x_min - 0.04 and p.z > arm_z_min + 0.12:
            candidates = left_arm_bones + ["UpperChest", "Chest"]
        elif p.x < -(arm_x_min - 0.04) and p.z > arm_z_min + 0.12:
            candidates = right_arm_bones + ["UpperChest", "Chest"]
        elif p.y > 0.065 and p.z > 0.64 and p.z <= neck_z - 0.04 and abs(p.x) < arm_x_min + 0.04:
            # Cape arrière : chaîne dorsale, cuisses seulement en bas, de façon
            # continue (gaussienne en distance => symétrique, sans coupure x).
            candidates = list(dorsal_chain) + ["LeftUpperLeg", "RightUpperLeg"]
            thigh_ramp = 0.6 * (1.0 - _smoothstep(0.64, 0.78, p.z))
            if p.z >= 0.78:
                thigh_ramp = 0.0
            mult["LeftUpperLeg"] = thigh_ramp
            mult["RightUpperLeg"] = thigh_ramp
            if p.z > 1.25:
                candidates += ["LeftShoulder", "RightShoulder"]
            if p.z > neck_z - 0.15:
                candidates.append("Neck")
        elif abs(p.x) < 0.19 and 0.62 <= p.z <= 0.96 and p.y < 0.065:
            # Pans avant tabard / pagne : blend linéaire Hips / cuisses.
            t_side = _clamp01((p.x + 0.14) / 0.28)  # 0 = droite, 1 = gauche
            center = 1.0 - _smoothstep(0.06, 0.14, abs(p.x))
            candidates = ["Hips", "Spine", "LeftUpperLeg", "RightUpperLeg"]
            mult["Hips"] = 1.0 + 2.5 * center
            mult["LeftUpperLeg"] = t_side
            mult["RightUpperLeg"] = 1.0 - t_side
        elif p.z < leg_z_max - 0.06:
            # Jambes : blend continu autour du plan sagittal (plus de seuil dur)
            t_side = _clamp01((p.x + 0.14) / 0.28)
            if p.x > 0.14:
                candidates = list(left_leg_bones)
            elif p.x < -0.14:
                candidates = list(right_leg_bones)
            else:
                candidates = left_leg_bones + right_leg_bones
                for b in left_leg_bones:
                    mult[b] = t_side
                for b in right_leg_bones:
                    mult[b] = 1.0 - t_side
            if p.z > leg_z_max - 0.18:
                candidates.append("Hips")
        elif p.z < leg_z_max + 0.08:
            t_side = _clamp01((p.x + 0.14) / 0.28)
            candidates = ["Hips", "Spine", "LeftUpperLeg", "RightUpperLeg"]
            mult["LeftUpperLeg"] = t_side * 0.6
            mult["RightUpperLeg"] = (1.0 - t_side) * 0.6
        elif p.z > neck_z:
            candidates = ["UpperChest", "Neck", "Head"]
        else:
            candidates = list(torso_bones)
            if p.z > 1.25:
                if p.x > 0.10:
                    candidates.append("LeftShoulder")
                elif p.x < -0.10:
                    candidates.append("RightShoulder")

        # Transition continue LowerLeg <-> Foot sur toute la botte (0.04 <= z <= 0.38, zero coupure)
        ankle_blend = _smoothstep(0.04, 0.38, p.z) if 0.04 <= p.z <= 0.38 else (0.0 if p.z < 0.04 else 1.0)

        weights = {}
        for bname in candidates:
            head, tail, _par, _r, rad = bones_spec[bname]
            if rad <= 0.0:
                continue
            d, _t = point_segment_dist(p, head, tail)

            extra = mult.get(bname, 1.0)
            if bname in ("LeftFoot", "RightFoot", "LeftToes", "RightToes") and p.z < ankle_z + 0.04:
                if "Toes" in bname:
                    alpha = _clamp01((toe_split_y - p.y + 0.025) / 0.05)
                    extra *= 0.05 + 3.5 * alpha
                else:
                    alpha = _clamp01((p.y - toe_split_y + 0.025) / 0.05)
                    extra *= 0.25 + 2.5 * alpha
            elif bname == "Head" and p.z > neck_z + 0.07:
                extra *= 3.5

            if bname in ("LeftFoot", "RightFoot") and 0.04 <= p.z <= 0.38:
                rad = rad * (1.0 + 0.85 * ankle_blend)  # cone d'influence etendu sur toute la tige de botte
                extra *= (1.0 - 0.65 * ankle_blend) * (1.0 + 0.5 * (1.0 - ankle_blend))
            elif bname in ("LeftLowerLeg", "RightLowerLeg") and 0.04 <= p.z <= 0.38:
                rad = rad * (1.0 + 0.55 * (1.0 - ankle_blend))
                extra *= ankle_blend  # s'annule progressivement au niveau de la semelle without abrupt cutoff

            if extra <= 0.0:
                continue
            w = extra * math.exp(-((d / rad) ** 2) * 1.45)
            if w > 1e-4:
                weights[bname] = w

        if not weights:
            weights["Hips"] = 1.0
        total = sum(weights.values())
        v_weights[v.index] = {b: w / total for b, w in weights.items()}

    # ---------------------------------------------------------------- étape 2
    # Graphe topologique SOUDÉ : l'import glTF duplique les sommets le long des
    # coutures UV (25 342 sommets pour 9 318 positions) ; sans soudure, chaque
    # copie diffuse de son côté et la couture se déchire. On travaille donc sur
    # des groupes de sommets co-localisés (gid) qui partagent exactement les
    # mêmes poids.
    verts = body_obj.data.vertices
    gid_of = [0] * len(verts)
    key_to_gid = {}
    g_pos = []
    g_members = []
    for v in verts:
        k = (round(v.co.x * 1e4), round(v.co.y * 1e4), round(v.co.z * 1e4))
        g = key_to_gid.get(k)
        if g is None:
            g = len(g_pos)
            key_to_gid[k] = g
            g_pos.append(v.co.copy())
            g_members.append([])
        gid_of[v.index] = g
        g_members[g].append(v.index)
    n_g = len(g_pos)

    g_w = [None] * n_g
    for g in range(n_g):
        g_w[g] = dict(v_weights[g_members[g][0]])
    g_eye = [all(i in eye_set for i in g_members[g]) for g in range(n_g)]

    adj_sets = [set() for _ in range(n_g)]
    for e in body_obj.data.edges:
        ga, gb = gid_of[e.vertices[0]], gid_of[e.vertices[1]]
        if ga != gb:
            adj_sets[ga].add(gb)
            adj_sets[gb].add(ga)
    adj = [list(x) for x in adj_sets]

    # Îlots topologiques soudés ; la PEAU = îlot contenant le sommet 0 (mh_body,
    # premier objet joint) ; tout le reste = vêtements / armure / cape / cheveux.
    island = [-1] * n_g
    n_isl = 0
    for g0 in range(n_g):
        if island[g0] != -1:
            continue
        stack = [g0]
        island[g0] = n_isl
        while stack:
            g = stack.pop()
            for h in adj[g]:
                if island[h] == -1:
                    island[h] = n_isl
                    stack.append(h)
        n_isl += 1
    skin_island = island[gid_of[0]]
    skin_gids = [g for g in range(n_g) if island[g] == skin_island]
    print(f"[{fighter_key}] skinning: {len(verts)} verts / {n_g} positions soudées / {n_isl} îlots ; peau = {len(skin_gids)} positions")

    def laplacian_pass(n_iter):
        nonlocal g_w
        for _it in range(n_iter):
            new_w = [None] * n_g
            for g in range(n_g):
                nb = adj[g]
                if g_eye[g] or not nb:
                    new_w[g] = g_w[g]
                    continue
                inv_n = 1.0 / len(nb)
                mixed = {b: (1.0 - LAMBDA_SMOOTH) * w for b, w in g_w[g].items()}
                for u in nb:
                    for b, w in g_w[u].items():
                        mixed[b] = mixed.get(b, 0.0) + LAMBDA_SMOOTH * w * inv_n
                new_w[g] = {b: w for b, w in mixed.items() if w > 1e-4}
            g_w = new_w

    # (a) diffusion laplacienne initiale (6 itérations, lambda = 0.45)
    laplacian_pass(N_ITER)

    # (b) transfert Data-Transfer « nearest interpolated » : poids de chaque sommet
    #     de vêtement/armure/cape = moyenne pondérée 1/d des K=4 sommets de peau les plus proches
    from mathutils.kdtree import KDTree
    K_NEAR = 4
    kd = KDTree(len(skin_gids))
    for i, g in enumerate(skin_gids):
        kd.insert(g_pos[g], i)
    kd.balance()
    skin_w = {g: g_w[g] for g in skin_gids}  # figé : source du transfert

    n_transferred = 0
    for g in range(n_g):
        if island[g] == skin_island or g_eye[g]:
            continue
        pg = g_pos[g]
        acc = {}
        wsum = 0.0
        for _co, idx, dist in kd.find_n(pg, K_NEAR):
            sw = 1.0 / (dist + 1e-4)
            wsum += sw
            for b, w in skin_w[skin_gids[idx]].items():
                acc[b] = acc.get(b, 0.0) + w * sw
        if wsum <= 0.0:
            continue
        transferred = {b: w / wsum for b, w in acc.items()}
        # Cape arrière et pans de tabard/pagne : on garde la pondération analytique
        # continue (dorsale / blend Hips-cuisses) et on la lisse par proximité (50/50).
        is_cape = pg.y > 0.065 and pg.z > 0.64
        is_apron = abs(pg.x) < 0.19 and 0.62 <= pg.z <= 0.96 and pg.y < 0.065
        if is_cape or is_apron:
            own = g_w[g]
            mixed = {b: 0.5 * w for b, w in transferred.items()}
            for b, w in own.items():
                mixed[b] = mixed.get(b, 0.0) + 0.5 * w
            transferred = mixed
        g_w[g] = transferred
        n_transferred += 1
    print(f"[{fighter_key}] skinning: poids transférés depuis la peau sur {n_transferred} positions de vêtement/armure")

    # (c) 2 itérations laplaciennes finales (couches désormais cohérentes ; zéro coupure brutale à z=0.08)
    laplacian_pass(2)

    # (d) Élagage < 0.01, top-4, renormalisation stricte, écriture
    for v in verts:
        w_map = g_w[gid_of[v.index]]
        kept = {b: w for b, w in w_map.items() if w >= 0.01}
        if not kept:
            kept = dict(w_map) if w_map else {"Hips": 1.0}
        top4 = sorted(kept.items(), key=lambda kv: kv[1], reverse=True)[:4]
        total = sum(w for _b, w in top4)
        if total <= 1e-8:
            vg_map["Hips"].add([v.index], 1.0, "REPLACE")
            continue
        for bname, w in top4:
            vg_map[bname].add([v.index], w / total, "REPLACE")


def build_armature_and_skin(char_id: str, body_obj, weapon_obj, spec: dict):
    arm_data = bpy.data.armatures.new("Armature")
    arm_data.display_type = "STICK"
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.collection.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    bones_spec = spec["bones"]
    edit_bones = {}
    for bname, (head, tail, parent_name, roll_deg, _rad) in bones_spec.items():
        eb = arm_data.edit_bones.new(bname)
        eb.head = head.copy()
        eb.tail = tail.copy()
        eb.roll = math.radians(roll_deg)
        eb.use_connect = False
        eb.use_deform = True
        edit_bones[bname] = eb

    for bname, (_h, _t, parent_name, _r, _rad) in bones_spec.items():
        if parent_name:
            edit_bones[bname].parent = edit_bones[parent_name]

    bpy.ops.object.mode_set(mode="OBJECT")

    # Ensure clean world transforms on meshes before parenting
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Bake Weapon_R location into its vertices so its origin is (0,0,0) matching Armature
    bpy.ops.object.select_all(action="DESELECT")
    weapon_obj.select_set(True)
    bpy.context.view_layer.objects.active = weapon_obj
    mw_wep = weapon_obj.matrix_world.copy()
    for v in weapon_obj.data.vertices:
        v.co = mw_wep @ v.co
    weapon_obj.data.update()
    weapon_obj.matrix_world = Matrix.Identity(4)

    # Parent meshes to Armature
    body_obj.parent = arm_obj
    weapon_obj.parent = arm_obj

    # Create vertex groups on body_obj and compute smooth anatomical weights
    # (Correctif 3 ADR-002 §8.3 : blends continus + diffusion laplacienne)
    assign_analytical_skin_weights(body_obj, arm_obj, char_id)

    # Normalize all weights cleanly in Blender (Dual Quaternion preserve volume enabled)
    bpy.context.view_layer.objects.active = body_obj
    mod_body = body_obj.modifiers.new("Armature", "ARMATURE")
    mod_body.object = arm_obj
    mod_body.use_vertex_groups = True
    mod_body.use_deform_preserve_volume = True

    # Weapon_R: 100% rigid attachment to WeaponSlot_R
    weapon_obj.vertex_groups.clear()
    vg_wep = weapon_obj.vertex_groups.new(name="WeaponSlot_R")
    all_w_idx = [v.index for v in weapon_obj.data.vertices]
    vg_wep.add(all_w_idx, 1.0, "REPLACE")
    mod_wep = weapon_obj.modifiers.new("Armature", "ARMATURE")
    mod_wep.object = arm_obj
    mod_wep.use_vertex_groups = True

    return arm_obj


# ==============================================================================
# 3. SOLVEUR DE POSES HYBRIDE (FK TORSE/BRAS + IK ANALYTIQUE 2-OS JAMBES/BRAS)
# ==============================================================================

class PoseSolver:
    """
    Calcule les rotations quaternion exactes des PoseBones dans l'espace local
    de l'Armature avec solveur IK analytique 2-os sur les jambes (0 foot-sliding).
    """

    def __init__(self, arm_obj, spec: dict):
        self.arm = arm_obj
        self.spec = spec
        self.bones = spec["bones"]
        self.rest_arm_rot = {}
        self.rest_local_rot = {}
        self.rest_head = {}
        self.rest_tail = {}
        self.bone_len = {}
        self.parent_name = {}

        for bname, (head, tail, pname, _roll, _rad) in self.bones.items():
            b = arm_obj.data.bones[bname]
            self.rest_arm_rot[bname] = b.matrix_local.to_3x3().copy()
            if pname:
                p = arm_obj.data.bones[pname]
                self.rest_local_rot[bname] = p.matrix_local.to_3x3().inverted() @ b.matrix_local.to_3x3()
            else:
                self.rest_local_rot[bname] = b.matrix_local.to_3x3().copy()
            self.rest_head[bname] = head.copy()
            self.rest_tail[bname] = tail.copy()
            self.bone_len[bname] = (tail - head).length
            self.parent_name[bname] = pname

        # Measure weapon local forward/blade axis in RightHand rest frame
        # (Used to orient sword/axe cleanly in attacks)
        self.pose_rot_arm = {}
        self.pose_head_arm = {}

    def reset_pose(self):
        for pb in self.arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.location = Vector((0.0, 0.0, 0.0))
            pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            pb.scale = Vector((1.0, 1.0, 1.0))
        self.pose_rot_arm.clear()
        self.pose_head_arm.clear()
        self.pose_rot_arm["Root"] = self.rest_arm_rot["Root"].copy()
        self.pose_head_arm["Root"] = Vector((0.0, 0.0, 0.0))

    @staticmethod
    def _rot_from_y_and_hint(y_dir: Vector, z_hint: Vector) -> Matrix:
        y = y_dir.normalized()
        # Orthonormalize z_hint against y
        z = z_hint - y * z_hint.dot(y)
        if z.length_squared < 1e-6:
            fallback = Vector((1.0, 0.0, 0.0)) if abs(y.x) < 0.8 else Vector((0.0, 1.0, 0.0))
            z = y.cross(fallback)
        z.normalize()
        x = y.cross(z).normalized()
        z = x.cross(y).normalized()
        # Columns are X, Y, Z axes in Armature space
        m = Matrix((x, y, z)).transposed()
        return m

    def set_hips(self, hips_offset: Vector, hips_euler_deg: tuple):
        pb = self.arm.pose.bones["Hips"]
        # Rotate Hips relative to rest orientation by world/armature euler (XYZ)
        r_delta = Euler(tuple(math.radians(a) for a in hips_euler_deg), "XYZ").to_matrix()
        r_arm = r_delta @ self.rest_arm_rot["Hips"]
        pb.rotation_quaternion = (self.rest_arm_rot["Hips"].inverted() @ r_arm).to_quaternion()
        pb.location = self.rest_arm_rot["Hips"].inverted() @ hips_offset
        self.pose_rot_arm["Hips"] = r_arm
        self.pose_head_arm["Hips"] = self.rest_head["Hips"] + hips_offset

    def set_fk_delta(self, bname: str, delta_euler_deg: tuple, world_space: bool = False):
        """
        Applique une rotation delta propre sur un os FK.
        En mode local os, X=pitch (flexion avant/arriere), Y=twist, Z=lateral bend.
        En mode world_space=True, applique le delta dans le repere Armature (pratique pour epaules/tete/bras).
        """
        pb = self.arm.pose.bones[bname]
        pname = self.parent_name[bname]
        p_rot = self.pose_rot_arm[pname]
        r_delta = Euler(tuple(math.radians(a) for a in delta_euler_deg), "XYZ").to_matrix()
        if world_space:
            # Rotate relative to parent-propagated rest orientation in Armature space
            r_base = p_rot @ self.rest_local_rot[bname]
            r_arm = r_delta @ r_base
            pb.rotation_quaternion = (r_base.inverted() @ r_arm).to_quaternion()
        else:
            pb.rotation_quaternion = r_delta.to_quaternion()
            r_arm = p_rot @ self.rest_local_rot[bname] @ r_delta
        self.pose_rot_arm[bname] = r_arm

    def solve_leg_ik(
        self,
        side: str,
        ankle_target: Vector,
        foot_yaw_deg: float = 0.0,
        foot_pitch_deg: float = 0.0,
        toe_bend_deg: float = 0.0,
        knee_out_bias: float = 0.08,
    ):
        """
        Solveur IK analytique exact 2-os pour la jambe (UpperLeg -> LowerLeg -> Foot -> Toes).
        Garantit ankle_target exact et semelle parfaitement plate sur le sol (0 foot-sliding).
        """
        u_name = f"{side}UpperLeg"
        l_name = f"{side}LowerLeg"
        f_name = f"{side}Foot"
        t_name = f"{side}Toes"

        r_hips = self.pose_rot_arm["Hips"]
        h_hips = self.pose_head_arm["Hips"]
        # Exact hip joint position in current posed Hips frame
        hip_offset_from_hips = self.rest_head[u_name] - self.rest_head["Hips"]
        hip_pos = h_hips + r_hips @ (self.rest_arm_rot["Hips"].inverted() @ hip_offset_from_hips)

        L1 = self.bone_len[u_name]
        L2 = self.bone_len[l_name]

        diff = ankle_target - hip_pos
        d_raw = diff.length
        d = max(abs(L1 - L2) + 0.02, min((L1 + L2) * 0.994, d_raw))
        dir_ha = diff.normalized() if d_raw > 1e-6 else Vector((0.0, 0.0, -1.0))

        # Knee pole vector: forward (-Y rotated by hips yaw) + slight outward flare
        hips_fwd = (r_hips @ self.rest_arm_rot["Hips"].inverted() @ Vector((0.0, -1.0, 0.0))).normalized()
        sgn = 1.0 if side == "Left" else -1.0
        pole = (hips_fwd + Vector((sgn * knee_out_bias, 0.0, 0.05))).normalized()

        # Plane normal & orthogonal bend direction in leg plane
        ortho = pole - dir_ha * pole.dot(dir_ha)
        if ortho.length_squared < 1e-6:
            ortho = Vector((0.0, -1.0, 0.0))
        ortho.normalize()

        cos_a = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
        sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        knee_pos = hip_pos + dir_ha * (L1 * cos_a) + ortho * (L1 * sin_a)

        # Compute UpperLeg orientation (-pole aligns rest +Z back axis -> 0 deg axial twist!)
        thigh_dir = (knee_pos - hip_pos).normalized()
        r_upper = self._rot_from_y_and_hint(thigh_dir, -pole)
        r_base_u = r_hips @ self.rest_local_rot[u_name]
        self.arm.pose.bones[u_name].rotation_quaternion = (r_base_u.inverted() @ r_upper).to_quaternion()
        self.pose_rot_arm[u_name] = r_upper

        # Compute LowerLeg orientation (-pole aligns rest +Z back axis -> 0 deg axial twist!)
        shin_dir = (ankle_target - knee_pos).normalized()
        r_lower = self._rot_from_y_and_hint(shin_dir, -pole)
        r_base_l = r_upper @ self.rest_local_rot[l_name]
        self.arm.pose.bones[l_name].rotation_quaternion = (r_base_l.inverted() @ r_lower).to_quaternion()
        self.pose_rot_arm[l_name] = r_lower

        # Foot orientation in world/Armature space (flat on floor at foot_pitch_deg=0)
        r_foot_delta = Euler((math.radians(foot_pitch_deg), 0.0, math.radians(foot_yaw_deg)), "XYZ").to_matrix()
        r_foot = r_foot_delta @ self.rest_arm_rot[f_name]
        r_base_f = r_lower @ self.rest_local_rot[f_name]
        self.arm.pose.bones[f_name].rotation_quaternion = (r_base_f.inverted() @ r_foot).to_quaternion()
        self.pose_rot_arm[f_name] = r_foot

        # Toes orientation
        r_toe_delta = Euler((math.radians(toe_bend_deg), 0.0, 0.0), "XYZ").to_matrix()
        r_toe = r_foot @ self.rest_local_rot[t_name] @ r_toe_delta
        self.arm.pose.bones[t_name].rotation_quaternion = r_toe_delta.to_quaternion()
        self.pose_rot_arm[t_name] = r_toe

    def solve_arm_ik(
        self,
        side: str,
        hand_target: Vector,
        elbow_pole: Vector,
        hand_euler_deg: tuple = (0.0, 0.0, 0.0),
        shoulder_shrug_deg: tuple = (0.0, 0.0, 0.0),
    ):
        """
        Solveur IK analytique 2-os pour les bras (Shoulder -> UpperArm -> LowerArm -> Hand).
        Permet de placer exactement les mains en garde, en coup ou a 2 mains sur la garde d'epee/hache !
        """
        sh_name = f"{side}Shoulder"
        u_name = f"{side}UpperArm"
        l_name = f"{side}LowerArm"
        h_name = f"{side}Hand"

        # 1. Shoulder FK
        self.set_fk_delta(sh_name, shoulder_shrug_deg, world_space=True)
        r_sh = self.pose_rot_arm[sh_name]

        # Compute shoulder pivot world position by walking UpperChest chain
        # Walk Hips -> Spine -> Chest -> UpperChest -> Shoulder -> UpperArm.head
        sh_pos = self._compute_bone_head_arm(u_name)

        L1 = self.bone_len[u_name]
        L2 = self.bone_len[l_name]

        diff = hand_target - sh_pos
        d_raw = diff.length
        d = max(abs(L1 - L2) + 0.02, min((L1 + L2) * 0.992, d_raw))
        dir_sh = diff.normalized() if d_raw > 1e-6 else Vector((0.0, -1.0, 0.0))

        pole = elbow_pole.normalized()
        ortho = pole - dir_sh * pole.dot(dir_sh)
        if ortho.length_squared < 1e-6:
            ortho = Vector((0.0, 1.0, -1.0)).normalized()
        ortho.normalize()

        cos_a = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
        sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        elbow_pos = sh_pos + dir_sh * (L1 * cos_a) + ortho * (L1 * sin_a)

        # UpperArm (minimum-twist parallel transport from rest orientation)
        u_dir = (elbow_pos - sh_pos).normalized()
        rest_u_dir = (self.rest_tail[u_name] - self.rest_head[u_name]).normalized()
        u_hint = rest_u_dir.rotation_difference(u_dir).to_matrix() @ self.rest_arm_rot[u_name].col[2]
        r_upper = self._rot_from_y_and_hint(u_dir, u_hint)
        r_base_u = r_sh @ self.rest_local_rot[u_name]
        self.arm.pose.bones[u_name].rotation_quaternion = (r_base_u.inverted() @ r_upper).to_quaternion()
        self.pose_rot_arm[u_name] = r_upper

        # LowerArm (minimum-twist parallel transport from rest orientation)
        l_dir = (hand_target - elbow_pos).normalized()
        rest_l_dir = (self.rest_tail[l_name] - self.rest_head[l_name]).normalized()
        l_hint = rest_l_dir.rotation_difference(l_dir).to_matrix() @ self.rest_arm_rot[l_name].col[2]
        r_lower = self._rot_from_y_and_hint(l_dir, l_hint)
        r_base_l = r_upper @ self.rest_local_rot[l_name]
        self.arm.pose.bones[l_name].rotation_quaternion = (r_base_l.inverted() @ r_lower).to_quaternion()
        self.pose_rot_arm[l_name] = r_lower

        # Hand in Armature space
        r_hand_delta = Euler(tuple(math.radians(a) for a in hand_euler_deg), "XYZ").to_matrix()
        r_hand = r_hand_delta @ self.rest_arm_rot[h_name]
        r_base_h = r_lower @ self.rest_local_rot[h_name]
        self.arm.pose.bones[h_name].rotation_quaternion = (r_base_h.inverted() @ r_hand).to_quaternion()
        self.pose_rot_arm[h_name] = r_hand

    def _compute_bone_head_arm(self, bname: str) -> Vector:
        chain = []
        cur = bname
        while cur and cur != "Hips":
            chain.append(cur)
            cur = self.parent_name[cur]
        chain.reverse()
        pos = self.pose_head_arm["Hips"].copy()
        prev = "Hips"
        for node in chain:
            # Local offset in prev's rest frame
            off_rest = self.rest_head[node] - self.rest_head[prev]
            off_local = self.rest_arm_rot[prev].inverted() @ off_rest
            pos = pos + self.pose_rot_arm[prev] @ off_local
            self.pose_head_arm[node] = pos.copy()
            prev = node
        return pos

    def set_weapon_slot(self, delta_euler_deg: tuple = (0.0, 0.0, 0.0)):
        pb = self.arm.pose.bones["WeaponSlot_R"]
        r = Euler(tuple(math.radians(a) for a in delta_euler_deg), "XYZ").to_matrix()
        pb.rotation_quaternion = r.to_quaternion()

    def apply_pose_dict(self, p: dict):
        """
        Applique un dictionnaire de pose complet :
        - hips_off: Vector, hips_rot: (x,y,z)
        - spine, chest, upper_chest, neck, head: (x,y,z) delta deg
        - foot_L, foot_R: Vector target cheville, yaw_L/R, pitch_L/R, toe_L/R
        - hand_L, hand_R: Vector target main (IK), pole_L/R, hand_rot_L/R, shoulder_L/R
        - weapon_rot: (x,y,z) deg
        """
        self.reset_pose()
        self.set_hips(p.get("hips_off", Vector((0, 0, 0))), p.get("hips_rot", (0, 0, 0)))
        self.set_fk_delta("Spine", p.get("spine", (0, 0, 0)), world_space=False)
        self.set_fk_delta("Chest", p.get("chest", (0, 0, 0)), world_space=False)
        self.set_fk_delta("UpperChest", p.get("upper_chest", (0, 0, 0)), world_space=False)
        self.set_fk_delta("Neck", p.get("neck", (0, 0, 0)), world_space=True)
        self.set_fk_delta("Head", p.get("head", (0, 0, 0)), world_space=True)

        self.solve_leg_ik(
            "Left",
            p["foot_L"],
            foot_yaw_deg=p.get("yaw_L", 12.0),
            foot_pitch_deg=p.get("pitch_L", 0.0),
            toe_bend_deg=p.get("toe_L", 0.0),
        )
        self.solve_leg_ik(
            "Right",
            p["foot_R"],
            foot_yaw_deg=p.get("yaw_R", -18.0),
            foot_pitch_deg=p.get("pitch_R", 0.0),
            toe_bend_deg=p.get("toe_R", 0.0),
        )

        self.solve_arm_ik(
            "Left",
            p["hand_L"],
            elbow_pole=p.get("pole_L", Vector((0.35, 0.65, -0.35))),
            hand_euler_deg=p.get("hand_rot_L", (0, 0, 0)),
            shoulder_shrug_deg=p.get("shoulder_L", (0, 0, 0)),
        )
        self.solve_arm_ik(
            "Right",
            p["hand_R"],
            elbow_pole=p.get("pole_R", Vector((-0.35, 0.65, -0.35))),
            hand_euler_deg=p.get("hand_rot_R", (0, 0, 0)),
            shoulder_shrug_deg=p.get("shoulder_R", (0, 0, 0)),
        )
        self.set_weapon_slot(p.get("weapon_rot", (0, 0, 0)))

    def keyframe_all(self, frame: int):
        for pb in self.arm.pose.bones:
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            if pb.name in ("Root", "Hips"):
                pb.keyframe_insert(data_path="location", frame=frame)


# ==============================================================================
# 4. INTERPOLATION & BIBLIOTHEQUE DES 25 POSES / CLIPS COMBAT 60 HZ
# ==============================================================================

def lerp_vec(a: Vector, b: Vector, t: float) -> Vector:
    return a.lerp(b, t)


def lerp_tup(a: tuple, b: tuple, t: float) -> tuple:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def blend_poses(pa: dict, pb: dict, t: float) -> dict:
    out = {}
    for k in ("hips_off", "foot_L", "foot_R", "hand_L", "hand_R", "pole_L", "pole_R"):
        if k in pa or k in pb:
            va = pa.get(k, Vector((0, 0, 0)))
            vb = pb.get(k, Vector((0, 0, 0)))
            out[k] = lerp_vec(va, vb, t)
    for k in ("hips_rot", "spine", "chest", "upper_chest", "neck", "head",
              "hand_rot_L", "hand_rot_R", "shoulder_L", "shoulder_R", "weapon_rot"):
        ta = pa.get(k, (0.0, 0.0, 0.0))
        tb = pb.get(k, (0.0, 0.0, 0.0))
        out[k] = lerp_tup(ta, tb, t)
    for k in ("yaw_L", "yaw_R", "pitch_L", "pitch_R", "toe_L", "toe_R"):
        fa = pa.get(k, 0.0)
        fb = pb.get(k, 0.0)
        out[k] = fa + (fb - fa) * t
    return out


def ease_in_out(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def ease_out_expo(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


def ease_in_coil(t: float) -> float:
    return t * t


def get_base_poses(char_id: str, spec: dict) -> dict:
    """
    Definit les poses canoniques propres a chaque combattant :
    - Sir Konradin (swordsman_weldyn) : garde de chevalier droite/athletique, epee haute/avant
    - Grashnak (grunt_northerner) : posture large d'orque berserker, couperet lourd pret a fendre
    """
    az = spec["ankle_z"]
    is_orc = (char_id == "grunt_northerner")

    if not is_orc:
        # --- SIR KONRADIN D'ELENSEFAR (1.82 m) ---
        idle = {
            "hips_off": Vector((0.0, 0.02, -0.06)),
            "hips_rot": (4.0, 0.0, 26.0),
            "spine": (4.0, 0.0, -6.0),
            "chest": (5.0, 0.0, -8.0),
            "upper_chest": (3.0, 0.0, -6.0),
            "neck": (-4.0, 0.0, -4.0),
            "head": (-6.0, 0.0, -4.0),
            "foot_L": Vector((0.20, -0.22, az)),
            "foot_R": Vector((-0.24, 0.24, az)),
            "yaw_L": 10.0,
            "yaw_R": -36.0,
            "hand_L": Vector((0.24, -0.44, 1.18)),
            "pole_L": Vector((0.55, 0.45, -0.45)),
            "hand_rot_L": (-35.0, 15.0, -25.0),
            "hand_R": Vector((-0.26, -0.42, 1.16)),
            "pole_R": Vector((-0.55, 0.55, -0.45)),
            # Tilt hand so sword blade points forward-up (~45 deg toward opponent in classic Pflug guard)
            "hand_rot_R": (-138.0, 12.0, 15.0),
            "weapon_rot": (0.0, 0.0, 0.0),
        }
        crouch = {
            "hips_off": Vector((0.0, 0.08, -0.36)),
            "hips_rot": (16.0, 0.0, 28.0),
            "spine": (12.0, 0.0, -6.0),
            "chest": (10.0, 0.0, -8.0),
            "upper_chest": (6.0, 0.0, -6.0),
            "neck": (-12.0, 0.0, -4.0),
            "head": (-14.0, 0.0, -4.0),
            "foot_L": Vector((0.22, -0.28, az + 0.012)),
            "foot_R": Vector((-0.26, 0.28, az + 0.012)),
            "yaw_L": 12.0,
            "yaw_R": -40.0,
            "hand_L": Vector((0.26, -0.42, 0.78)),
            "pole_L": Vector((0.55, 0.45, -0.45)),
            "hand_rot_L": (-40.0, 10.0, -20.0),
            "hand_R": Vector((-0.30, -0.38, 0.78)),
            "pole_R": Vector((-0.55, 0.55, -0.45)),
            "hand_rot_R": (-118.0, 14.0, 18.0),
        }
    else:
        # --- GRASHNAK BRISE-CRANE (1.98 m) ---
        idle = {
            "hips_off": Vector((0.0, 0.03, -0.09)),
            "hips_rot": (7.0, 0.0, 22.0),
            "spine": (8.0, 0.0, -4.0),
            "chest": (9.0, 0.0, -8.0),
            "upper_chest": (6.0, 0.0, -6.0),
            "neck": (-8.0, 0.0, -4.0),
            "head": (-10.0, 0.0, -2.0),
            "foot_L": Vector((0.26, -0.24, az + 0.008)),
            "foot_R": Vector((-0.28, 0.24, az + 0.008)),
            "yaw_L": 14.0,
            "yaw_R": -34.0,
            "hand_L": Vector((0.34, -0.48, 1.24)),
            "pole_L": Vector((0.65, 0.45, -0.35)),
            "hand_rot_L": (-45.0, 20.0, -30.0),
            "hand_R": Vector((-0.34, -0.36, 1.12)),
            "pole_R": Vector((-0.65, 0.55, -0.35)),
            # Heavy cleaver held forward-ready clearly above floor
            "hand_rot_R": (-116.0, 22.0, 20.0),
            "weapon_rot": (0.0, 0.0, 0.0),
        }
        crouch = {
            "hips_off": Vector((0.0, 0.08, -0.24)),
            "hips_rot": (16.0, 0.0, 24.0),
            "spine": (12.0, 0.0, -5.0),
            "chest": (12.0, 0.0, -8.0),
            "upper_chest": (8.0, 0.0, -6.0),
            "neck": (-14.0, 0.0, -4.0),
            "head": (-16.0, 0.0, -2.0),
            "foot_L": Vector((0.28, -0.28, az + 0.020)),
            "foot_R": Vector((-0.28, 0.20, az + 0.030)),
            "yaw_L": 16.0,
            "yaw_R": -34.0,
            "pitch_R": 6.0,
            "hand_L": Vector((0.34, -0.44, 0.94)),
            "pole_L": Vector((0.65, 0.45, -0.35)),
            "hand_rot_L": (-50.0, 15.0, -25.0),
            "hand_R": Vector((-0.36, -0.34, 0.90)),
            "pole_R": Vector((-0.65, 0.55, -0.35)),
            "hand_rot_R": (-112.0, 20.0, 24.0),
        }

    return {"idle": idle, "crouch": crouch}


def make_pose_mod(base: dict, **overrides) -> dict:
    p = {
        k: (v.copy() if isinstance(v, Vector) else v)
        for k, v in base.items()
    }
    for k, v in overrides.items():
        p[k] = v
    return p


def build_combat_clips(char_id: str, spec: dict) -> dict:
    """
    Construit la liste complete des 25 clips 60 Hz avec poses cles S/A/R exactes.
    Chaque clip retourne (total_frames, fn_pose(frame_idx_0_based) -> pose_dict).
    """
    bases = get_base_poses(char_id, spec)
    idle = bases["idle"]
    crouch = bases["crouch"]
    az = spec["ankle_z"]
    is_orc = (char_id == "grunt_northerner")

    # Exact frame timings from fighter JSONs
    if not is_orc:
        S5L, A5L, R5L = 4, 3, 7
        S2L, A2L, R2L = 5, 3, 8
        S5M, A5M, R5M = 7, 4, 13
        S2M, A2M, R2M = 8, 4, 14
        S5H, A5H, R5H = 11, 5, 18
        S2H, A2H, R2H = 10, 5, 21
        SSP, ASP, RSP = 11, 4, 17     # 236L
        SSP2, ASP2, RSP2 = 6, 8, 28   # 623M
        SAIR, AAIR, RAIR = 6, 5, 10   # j.M
        STH, ATH, RTH = 5, 3, 22      # throw
        SSUP, ASUP, RSUP = 7, 10, 28  # 236236H
    else:
        S5L, A5L, R5L = 5, 3, 8
        S2L, A2L, R2L = 6, 3, 9
        S5M, A5M, R5M = 9, 4, 15
        S2M, A2M, R2M = 10, 4, 16
        S5H, A5H, R5H = 13, 5, 20
        S2H, A2H, R2H = 12, 5, 23
        SSP, ASP, RSP = 15, 4, 19     # 236L
        SSP2, ASP2, RSP2 = 12, 8, 18  # 214L Charge de Loup Noir
        SAIR, AAIR, RAIR = 7, 5, 11   # j.M
        STH, ATH, RTH = 5, 3, 24      # throw
        SSUP, ASUP, RSUP = 8, 12, 30  # 236236H

    def sar_anim(base_pose: dict, coil_pose: dict, active_pose: dict, follow_pose: dict, s: int, a: int, r: int):
        total = s + a + r

        def eval_fn(f: int):
            # f in [0, total-1]
            if f < s:
                t = (f + 1) / float(max(1, s))
                # First 75% of startup: coil back; last 25%: explosive snap toward active
                if t < 0.72:
                    return blend_poses(base_pose, coil_pose, ease_in_out(t / 0.72))
                else:
                    return blend_poses(coil_pose, active_pose, ease_in_coil((t - 0.72) / 0.28))
            elif f < s + a:
                # Hold crisp impact pose with tiny drive-through
                t = (f - s) / float(max(1, a - 1)) if a > 1 else 0.0
                return blend_poses(active_pose, follow_pose, t * 0.22)
            else:
                t = (f - (s + a)) / float(max(1, r - 1)) if r > 1 else 1.0
                if t < 0.25:
                    return blend_poses(active_pose, follow_pose, t / 0.25)
                else:
                    return blend_poses(follow_pose, base_pose, ease_in_out((t - 0.25) / 0.75))

        return total, eval_fn

    # ---- KEY COMBAT POSES ----

    # Guard Stand & Guard Crouch
    guard_stand = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.06, -0.05)),
        hips_rot=(10.0, 0.0, 12.0),
        chest=(12.0, 0.0, -10.0),
        head=(-14.0, 0.0, -4.0),
        hand_L=Vector((0.10, -0.44, 1.32 if is_orc else 1.24)),
        hand_R=Vector((-0.14, -0.46, 1.24 if is_orc else 1.18)),
        hand_rot_R=(-145.0, -15.0, -45.0),
        hand_rot_L=(-75.0, 20.0, 25.0),
    )
    guard_crouch = make_pose_mod(
        crouch,
        hips_off=crouch["hips_off"] + Vector((0.0, 0.04, -0.04)),
        chest=(15.0, 0.0, -12.0),
        head=(-18.0, 0.0, -4.0),
        hand_L=Vector((0.12, -0.42, 0.86)),
        hand_R=Vector((-0.14, -0.44, 0.82)),
        hand_rot_R=(-140.0, -12.0, -40.0),
    )

    # 5L Light Attack: Swordsman = fast straight thrust; Grunt = heavy iron-knuckle jab
    if not is_orc:
        coil_5L = make_pose_mod(
            idle,
            hips_rot=(6.0, 0.0, 35.0),
            chest=(4.0, 0.0, 12.0),
            hand_R=Vector((-0.34, -0.15, 1.15)),
            hand_rot_R=(-92.0, 10.0, 8.0),
        )
        act_5L = make_pose_mod(
            idle,
            hips_off=Vector((0.0, -0.08, -0.08)),
            hips_rot=(8.0, 0.0, -18.0),
            spine=(6.0, 0.0, -10.0),
            chest=(10.0, 0.0, -18.0),
            upper_chest=(6.0, 0.0, -10.0),
            head=(-10.0, 0.0, 22.0),
            foot_L=Vector((0.20, -0.26, az)),
            foot_R=Vector((-0.24, 0.24, az)),
            hand_L=Vector((0.32, -0.18, 1.12)),
            hand_R=Vector((-0.12, -0.86, 1.18)),
            pole_R=Vector((-0.55, 0.45, -0.25)),
            hand_rot_R=(-88.0, 4.0, 6.0),
        )
    else:
        # Grunt 5L: snappy left iron-knuckle jab while cleaver stays braced
        coil_5L = make_pose_mod(
            idle,
            hips_rot=(8.0, 0.0, -16.0),
            chest=(10.0, 0.0, -12.0),
            hand_L=Vector((0.38, -0.14, 1.28)),
        )
        act_5L = make_pose_mod(
            idle,
            hips_off=Vector((0.0, -0.10, -0.10)),
            hips_rot=(10.0, 0.0, 34.0),
            chest=(14.0, 0.0, 22.0),
            upper_chest=(8.0, 0.0, 16.0),
            head=(-12.0, 0.0, -24.0),
            hand_L=Vector((0.10, -0.92, 1.32)),
            pole_L=Vector((0.55, 0.45, -0.20)),
            hand_rot_L=(-85.0, 0.0, 0.0),
            hand_R=Vector((-0.42, -0.16, 1.05)),
        )
    fol_5L = blend_poses(act_5L, idle, 0.25)

    # 2L Crouch Light: quick low slash / studded boot kick
    coil_2L = make_pose_mod(
        crouch,
        hips_rot=(16.0, 0.0, 36.0),
        hand_R=Vector((-0.34, -0.18, 0.72)),
    )
    if not is_orc:
        act_2L = make_pose_mod(
            crouch,
            hips_off=crouch["hips_off"] + Vector((0.0, -0.06, -0.02)),
            hips_rot=(18.0, 0.0, -18.0),
            chest=(14.0, 0.0, -20.0),
            head=(-16.0, 0.0, 20.0),
            hand_R=Vector((-0.08, -0.82, 0.62)),
            hand_rot_R=(-72.0, 35.0, 15.0),
        )
    else:
        # Grunt 2L: brutal low front boot kick!
        act_2L = make_pose_mod(
            crouch,
            hips_off=crouch["hips_off"] + Vector((0.04, 0.04, 0.05)),
            hips_rot=(-8.0, 0.0, 28.0),
            chest=(16.0, 0.0, -8.0),
            foot_L=Vector((0.14, -0.78, 0.24)),
            pitch_L=25.0,
            hand_L=Vector((0.36, -0.24, 0.88)),
            hand_R=Vector((-0.42, -0.20, 0.78)),
        )
    fol_2L = blend_poses(act_2L, crouch, 0.30)

    # 5M Medium Attack: Wide horizontal slash / cleaver backhand
    coil_5M = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.05, -0.03)),
        hips_rot=(6.0, 0.0, -32.0),
        spine=(5.0, 0.0, -12.0),
        chest=(6.0, 0.0, -22.0),
        head=(-8.0, 0.0, 28.0),
        hand_R=Vector((-0.52, 0.14, 1.32 if is_orc else 1.24)),
        hand_rot_R=(-95.0, -40.0, -45.0),
        hand_L=Vector((0.30, -0.45, 1.20)),
    )
    act_5M = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, -0.10, -0.05)),
        hips_rot=(10.0, 0.0, 42.0),
        spine=(8.0, 0.0, 16.0),
        chest=(12.0, 0.0, 28.0),
        upper_chest=(8.0, 0.0, 18.0),
        head=(-12.0, 0.0, -38.0),
        foot_L=Vector((0.24, -0.32, az)),
        foot_R=Vector((-0.26, 0.26, az)),
        hand_L=Vector((0.46, -0.12, 1.15)),
        hand_R=Vector((0.26, -0.78, 1.22 if is_orc else 1.14)),
        pole_R=Vector((-0.45, 0.45, -0.25)),
        hand_rot_R=(-88.0, 80.0, 42.0),
    )
    fol_5M = make_pose_mod(
        act_5M,
        hips_rot=(10.0, 0.0, 52.0),
        chest=(12.0, 0.0, 34.0),
        hand_R=Vector((0.42, -0.58, 1.18 if is_orc else 1.10)),
        hand_rot_R=(-86.0, 95.0, 55.0),
    )

    # 2M Crouch Medium: Low sweeping lunge
    coil_2M = make_pose_mod(
        crouch,
        hips_rot=(16.0, 0.0, -28.0),
        chest=(12.0, 0.0, -22.0),
        hand_R=Vector((-0.50, 0.10, 0.72)),
        hand_rot_R=(-75.0, -45.0, -35.0),
    )
    act_2M = make_pose_mod(
        crouch,
        hips_off=crouch["hips_off"] + Vector((0.0, -0.12, -0.02)),
        hips_rot=(20.0, 0.0, 36.0),
        chest=(16.0, 0.0, 24.0),
        head=(-18.0, 0.0, -30.0),
        foot_L=Vector((0.24, -0.36, az)),
        hand_R=Vector((0.22, -0.84, 0.56)),
        hand_rot_R=(-76.0, 75.0, 40.0),
    )
    fol_2M = blend_poses(act_2M, crouch, 0.30)

    # 5H Heavy Attack: Dramatic 2-handed overhead wind-up -> crushing groundward cleave!
    coil_5H = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.08, 0.02)),
        hips_rot=(-8.0, 0.0, 12.0),
        spine=(-8.0, 0.0, -8.0),
        chest=(-12.0, 0.0, -12.0),
        upper_chest=(-10.0, 0.0, -8.0),
        head=(8.0, 0.0, 6.0),
        hand_R=Vector((-0.14, 0.05, 1.98 if is_orc else 1.84)),
        hand_L=Vector((-0.02, 0.02, 1.94 if is_orc else 1.80)),
        pole_R=Vector((-0.65, -0.35, 0.25)),
        pole_L=Vector((0.55, -0.35, 0.25)),
        hand_rot_R=(-165.0, 10.0, 5.0),
    )
    act_5H = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, -0.14, -0.14)),
        hips_rot=(16.0, 0.0, 18.0),
        spine=(12.0, 0.0, 6.0),
        chest=(14.0, 0.0, 14.0),
        upper_chest=(10.0, 0.0, 10.0),
        head=(-20.0, 0.0, -14.0),
        foot_L=Vector((0.24, -0.38, az)),
        foot_R=Vector((-0.26, 0.28, az)),
        hand_R=Vector((-0.08, -0.78, 0.98 if is_orc else 0.92)),
        hand_L=Vector((0.02, -0.74, 0.96 if is_orc else 0.90)),
        pole_R=Vector((-0.55, 0.35, 0.15)),
        pole_L=Vector((0.55, 0.35, 0.15)),
        hand_rot_R=(-68.0, 14.0, 14.0),
    )
    fol_5H = make_pose_mod(
        act_5H,
        hips_off=act_5H["hips_off"] + Vector((0.0, -0.02, -0.02)),
        hand_R=Vector((0.08, -0.68, 0.94 if is_orc else 0.88)),
        hand_L=Vector((0.16, -0.64, 0.92 if is_orc else 0.86)),
        hand_rot_R=(-78.0, 28.0, 22.0),
    )

    # 2H Anti-Air: Deep crouch coil -> explosive skyward rising slash / anvil uppercut!
    coil_2H = make_pose_mod(
        crouch,
        hips_off=crouch["hips_off"] + Vector((0.0, 0.04, -0.05)),
        hips_rot=(20.0, 0.0, -32.0),
        chest=(18.0, 0.0, -24.0),
        hand_R=Vector((-0.44, -0.12, 0.56)),
        hand_rot_R=(-50.0, -35.0, -25.0),
    )
    act_2H = make_pose_mod(
        idle,
        hips_off=Vector((0.0, -0.06, 0.04)),
        hips_rot=(-10.0, 0.0, 32.0),
        spine=(-10.0, 0.0, 14.0),
        chest=(-14.0, 0.0, 22.0),
        upper_chest=(-10.0, 0.0, 14.0),
        head=(-18.0, 0.0, -22.0),
        foot_L=Vector((0.22, -0.24, az + 0.04)),
        foot_R=Vector((-0.24, 0.22, az)),
        pitch_L=-22.0,
        hand_R=Vector((-0.06, -0.46, 2.02 if is_orc else 1.88)),
        pole_R=Vector((-0.55, 0.45, -0.35)),
        hand_rot_R=(-170.0, 25.0, 15.0),
        hand_L=Vector((0.36, -0.20, 1.32)),
    )
    fol_2H = blend_poses(act_2H, idle, 0.35)

    # Special 1 (236): Fente Solaire de Weldyn / Fendoir de Tirigaz (deep lunging charge strike)
    coil_sp1 = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.14, -0.12)),
        hips_rot=(12.0, 0.0, -38.0),
        chest=(10.0, 0.0, -24.0),
        hand_R=Vector((-0.42, 0.24, 1.15)),
        hand_rot_R=(-92.0, -15.0, -15.0),
    )
    act_sp1 = make_pose_mod(
        idle,
        hips_off=Vector((0.0, -0.22, -0.22)),
        hips_rot=(18.0, 0.0, 24.0),
        spine=(14.0, 0.0, 14.0),
        chest=(18.0, 0.0, 20.0),
        head=(-24.0, 0.0, -24.0),
        foot_L=Vector((0.22, -0.48, az)),
        foot_R=Vector((-0.24, 0.42, az)),
        pitch_R=18.0,
        hand_L=Vector((0.44, 0.08, 1.12)),
        hand_R=Vector((-0.04, -0.96, 1.18 if is_orc else 1.06)),
        pole_R=Vector((-0.45, 0.55, -0.25)),
        hand_rot_R=(-90.0, 10.0, 12.0),
    )
    fol_sp1 = blend_poses(act_sp1, idle, 0.30)

    # Special 2 (623 DP for Swordsman / 214 Charge de Loup Noir for Grunt)
    if not is_orc:
        coil_sp2 = coil_2H
        act_sp2 = make_pose_mod(
            act_2H,
            hips_off=Vector((0.0, -0.10, 0.38)),
            foot_L=Vector((0.20, -0.26, az + 0.42)),
            foot_R=Vector((-0.22, 0.18, az + 0.32)),
            pitch_L=-30.0,
            pitch_R=-25.0,
            hand_R=Vector((-0.05, -0.42, 2.26)),
            hand_rot_R=(-176.0, 15.0, 5.0),
        )
        fol_sp2 = make_pose_mod(
            idle,
            hips_off=Vector((0.0, -0.02, -0.18)),
            foot_L=Vector((0.22, -0.26, az)),
            foot_R=Vector((-0.24, 0.24, az)),
        )
    else:
        # Grashnak 214: Charge de Loup Noir (shoulder-down bull rush!)
        coil_sp2 = make_pose_mod(
            idle,
            hips_off=idle["hips_off"] + Vector((0.0, 0.12, -0.16)),
            hips_rot=(18.0, 0.0, 38.0),
            chest=(18.0, 0.0, 22.0),
            head=(-22.0, 0.0, -24.0),
            hand_L=Vector((0.18, -0.45, 1.25)),
            hand_R=Vector((-0.46, 0.12, 1.04)),
        )
        act_sp2 = make_pose_mod(
            idle,
            hips_off=Vector((0.0, -0.20, -0.18)),
            hips_rot=(24.0, 0.0, 44.0),
            spine=(20.0, 0.0, 22.0),
            chest=(24.0, 0.0, 26.0),
            head=(-28.0, 0.0, -34.0),
            foot_L=Vector((0.26, -0.46, az)),
            foot_R=Vector((-0.28, 0.40, az)),
            hand_L=Vector((0.12, -0.68, 1.26)),
            hand_R=Vector((-0.36, -0.42, 1.12)),
            hand_rot_R=(-95.0, 45.0, 25.0),
        )
        fol_sp2 = blend_poses(act_sp2, idle, 0.35)

    # Air Attack
    air_base = make_pose_mod(
        idle,
        hips_off=Vector((0.0, 0.02, 0.12)),
        foot_L=Vector((0.22, -0.24, az + 0.34)),
        foot_R=Vector((-0.24, 0.16, az + 0.26)),
        pitch_L=-28.0,
        pitch_R=-24.0,
    )
    coil_air = make_pose_mod(
        air_base,
        chest=(-8.0, 0.0, -24.0),
        hand_R=Vector((-0.36, 0.06, 1.72)),
        hand_rot_R=(-155.0, 10.0, 10.0),
    )
    act_air = make_pose_mod(
        air_base,
        hips_rot=(18.0, 0.0, 32.0),
        chest=(18.0, 0.0, 24.0),
        hand_R=Vector((0.16, -0.78, 0.92)),
        hand_rot_R=(-50.0, 45.0, 25.0),
    )
    fol_air = blend_poses(act_air, air_base, 0.35)

    # Throw
    coil_throw = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.04, -0.06)),
        hips_rot=(10.0, 0.0, 12.0),
        hand_L=Vector((0.22, -0.58, 1.32)),
        hand_R=Vector((-0.24, -0.48, 1.18)),
    )
    act_throw = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, -0.14, -0.14)),
        hips_rot=(18.0, 0.0, -45.0),
        chest=(22.0, 0.0, -32.0),
        hand_L=Vector((0.06, -0.82, 1.24)),
        hand_R=Vector((-0.14, -0.72, 1.18)),
        hand_rot_R=(-75.0, 20.0, -30.0),
    )
    fol_throw = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.02, -0.08)),
        hips_rot=(12.0, 0.0, 52.0),
        chest=(16.0, 0.0, 32.0),
        hand_L=Vector((0.48, -0.14, 1.14)),
        hand_R=Vector((0.24, -0.68, 1.08)),
    )

    # Super Art (236236H): Explosive flash charge -> unstoppable sweeping cleave!
    coil_sup = make_pose_mod(
        coil_5H,
        hips_off=idle["hips_off"] + Vector((0.0, 0.14, -0.16)),
        hips_rot=(14.0, 0.0, -42.0),
        chest=(12.0, 0.0, -28.0),
        hand_R=Vector((-0.44, 0.18, 1.88 if is_orc else 1.76)),
        hand_L=Vector((-0.30, 0.14, 1.82 if is_orc else 1.70)),
        hand_rot_R=(-162.0, -20.0, -20.0),
    )
    act_sup = make_pose_mod(
        act_5H,
        hips_off=Vector((0.0, -0.24, -0.20)),
        hips_rot=(22.0, 0.0, 48.0),
        chest=(24.0, 0.0, 32.0),
        head=(-24.0, 0.0, -36.0),
        foot_L=Vector((0.26, -0.50, az)),
        foot_R=Vector((-0.26, 0.42, az)),
        hand_R=Vector((0.24, -0.88, 1.02)),
        hand_L=Vector((0.32, -0.80, 1.00)),
        hand_rot_R=(-65.0, 75.0, 35.0),
    )
    fol_sup = blend_poses(act_sup, idle, 0.25)

    # Hitstun, Knockdown, Wakeup, KO, Victory
    hit_pose = make_pose_mod(
        idle,
        hips_off=idle["hips_off"] + Vector((0.0, 0.14, -0.06)),
        hips_rot=(-18.0, 0.0, 18.0),
        spine=(-16.0, 0.0, 6.0),
        chest=(-18.0, 0.0, 10.0),
        head=(-22.0, 0.0, 14.0),
        foot_L=Vector((0.20, -0.14, az)),
        foot_R=Vector((-0.24, 0.30, az)),
        hand_L=Vector((0.38, -0.24, 1.38)),
        hand_R=Vector((-0.44, -0.14, 1.28)),
        hand_rot_R=(-65.0, 25.0, 35.0),
    )

    # Knockdown flat on back (Hips above floor so back/weapon rest cleanly at Z >= 0)
    kd_pose = make_pose_mod(
        idle,
        hips_off=Vector((0.0, 0.36, -0.64)),
        hips_rot=(-80.0, 0.0, 0.0),
        spine=(-4.0, 0.0, 0.0),
        chest=(-4.0, 0.0, 0.0),
        upper_chest=(-4.0, 0.0, 0.0),
        head=(12.0, 0.0, 15.0),
        foot_L=Vector((0.18, -0.66, 0.16)),
        foot_R=Vector((-0.20, -0.64, 0.16)),
        pitch_L=-70.0,
        pitch_R=-70.0,
        hand_L=Vector((0.46, 0.56, 0.22)),
        hand_R=Vector((-0.52, 0.52, 0.22)),
        pole_L=Vector((0.45, 0.0, -0.85)),
        pole_R=Vector((-0.45, 0.0, -0.85)),
        hand_rot_R=(-115.0, 10.0, 25.0),
    )

    ko_pose = make_pose_mod(
        kd_pose,
        hips_off=Vector((0.0, 0.42, -0.65)),
        hips_rot=(-84.0, 0.0, 6.0),
        head=(6.0, 0.0, 24.0),
        hand_L=Vector((0.54, 0.62, 0.18)),
        hand_R=Vector((-0.58, 0.58, 0.18)),
        hand_rot_R=(-115.0, 15.0, 35.0),
    )

    if not is_orc:
        victory_pose = make_pose_mod(
            idle,
            hips_off=Vector((0.0, 0.0, -0.02)),
            hips_rot=(-4.0, 0.0, 10.0),
            chest=(-8.0, 0.0, -6.0),
            head=(-12.0, 0.0, -6.0),
            foot_L=Vector((0.18, -0.18, az)),
            foot_R=Vector((-0.22, 0.16, az)),
            hand_L=Vector((0.30, -0.30, 1.06)),
            hand_R=Vector((-0.26, -0.34, 1.72)),
            pole_R=Vector((-0.55, 0.35, -0.45)),
            # Sword held straight skyward in royal salute!
            hand_rot_R=(-176.0, 8.0, 6.0),
        )
    else:
        victory_pose = make_pose_mod(
            idle,
            hips_off=Vector((0.0, 0.0, -0.04)),
            hips_rot=(-8.0, 0.0, -6.0),
            chest=(-14.0, 0.0, 4.0),
            head=(-22.0, 0.0, 0.0),
            foot_L=Vector((0.26, -0.16, az)),
            foot_R=Vector((-0.26, 0.16, az)),
            hand_L=Vector((0.48, -0.24, 1.88)),
            hand_R=Vector((-0.46, -0.24, 1.88)),
            pole_L=Vector((0.55, 0.45, -0.25)),
            pole_R=Vector((-0.55, 0.45, -0.25)),
            hand_rot_R=(-168.0, 22.0, -15.0),
        )

    # ---- CLIP FUNCTIONS ----

    def clip_idle(f: int):
        ph = 2.0 * math.pi * (f / 60.0)
        b = math.sin(ph)
        b2 = math.sin(ph + 0.6)
        return make_pose_mod(
            idle,
            hips_off=idle["hips_off"] + Vector((0.0, 0.0, 0.012 * b)),
            chest=(idle["chest"][0] - 2.5 * b, idle["chest"][1], idle["chest"][2]),
            upper_chest=(idle["upper_chest"][0] - 2.0 * b, idle["upper_chest"][1], idle["upper_chest"][2]),
            head=(idle["head"][0] + 2.0 * b, idle["head"][1], idle["head"][2]),
            hand_L=idle["hand_L"] + Vector((0.0, -0.012 * b2, 0.018 * b)),
            hand_R=idle["hand_R"] + Vector((0.0, -0.010 * b2, 0.022 * b)),
        )

    def clip_walk(forward: bool):
        def eval_fn(f: int):
            ph = 2.0 * math.pi * (f / 36.0)
            if not forward:
                ph = -ph
            # Left foot swings during [0, pi], plants during [pi, 2pi]; Right opposite
            s_l = math.sin(ph)
            c_l = math.cos(ph)
            s_r = math.sin(ph + math.pi)
            c_r = math.cos(ph + math.pi)

            lift_l = max(0.0, s_l) * 0.11
            lift_r = max(0.0, s_r) * 0.11
            stride = 0.24
            fwd_l = -stride * c_l
            fwd_r = -stride * c_r

            # Slight vertical bounce twice per stride
            bob = -0.025 * abs(math.sin(ph))
            hip_twist = 10.0 * c_l

            return make_pose_mod(
                idle,
                hips_off=idle["hips_off"] + Vector((0.02 * s_l, 0.0, bob)),
                hips_rot=(idle["hips_rot"][0] + 3.0, 0.0, idle["hips_rot"][2] + hip_twist),
                chest=(idle["chest"][0], 0.0, idle["chest"][2] - hip_twist * 0.7),
                foot_L=Vector((idle["foot_L"].x, -0.06 + fwd_l, az + lift_l)),
                foot_R=Vector((idle["foot_R"].x, 0.04 + fwd_r, az + lift_r)),
                pitch_L=-14.0 * max(0.0, s_l),
                pitch_R=-14.0 * max(0.0, s_r),
                hand_L=idle["hand_L"] + Vector((0.0, 0.04 * c_l, 0.02 * abs(s_l))),
                hand_R=idle["hand_R"] + Vector((0.0, -0.03 * c_l, 0.015 * abs(s_r))),
            )

        return 36, eval_fn

    def clip_crouch(f: int):
        t = min(1.0, (f + 1) / 4.0)
        b = math.sin(2.0 * math.pi * (f / 12.0))
        p = blend_poses(idle, crouch, ease_out_expo(t))
        p["hips_off"] = p["hips_off"] + Vector((0.0, 0.0, 0.008 * b))
        return p

    def clip_dash_fwd(f: int):
        t = f / 13.0
        lean = math.sin(math.pi * t)
        dash_pose = make_pose_mod(
            idle,
            hips_off=Vector((0.0, -0.08, -0.14)),
            hips_rot=(24.0, 0.0, 28.0),
            chest=(22.0, 0.0, -14.0),
            head=(-28.0, 0.0, -10.0),
            foot_L=Vector((0.20, -0.36, az + 0.08 * lean)),
            foot_R=Vector((-0.22, 0.40, az + 0.14 * lean)),
            pitch_R=28.0 * lean,
            hand_L=Vector((0.28, -0.52, 1.12)),
            hand_R=Vector((-0.44, 0.16, 1.06)),
            hand_rot_R=(-48.0, 15.0, 12.0),
        )
        return blend_poses(idle, dash_pose, ease_out_expo(min(1.0, t * 2.5)) if t < 0.7 else ease_in_out((1.0 - t) / 0.3))

    def clip_backdash(f: int):
        t = f / 17.0
        hop = math.sin(math.pi * t)
        bd_pose = make_pose_mod(
            idle,
            hips_off=Vector((0.0, 0.10, -0.08 + 0.14 * hop)),
            hips_rot=(-12.0, 0.0, 22.0),
            chest=(-10.0, 0.0, -12.0),
            head=(10.0, 0.0, -8.0),
            foot_L=Vector((0.22, -0.18, az + 0.16 * hop)),
            foot_R=Vector((-0.24, 0.28, az + 0.10 * hop)),
            hand_L=Vector((0.18, -0.48, 1.28)),
            hand_R=Vector((-0.24, -0.42, 1.24)),
        )
        return blend_poses(idle, bd_pose, ease_out_expo(min(1.0, t * 3.0)) if t < 0.72 else ease_in_out((1.0 - t) / 0.28))

    def clip_jump(f: int):
        # 4f pre-jump squat, then airborne tucked knees, then landing prep
        if f < 4:
            return blend_poses(idle, crouch, (f + 1) / 4.0 * 0.65)
        t = (f - 4) / 31.0
        tuck = math.sin(math.pi * min(1.0, t * 1.15))
        return make_pose_mod(
            idle,
            hips_off=Vector((0.0, 0.02, -0.04 + 0.16 * tuck)),
            hips_rot=(12.0 * tuck, 0.0, 22.0),
            chest=(10.0 * tuck, 0.0, -10.0),
            foot_L=Vector((0.22, -0.26, az + 0.40 * tuck)),
            foot_R=Vector((-0.24, 0.18, az + 0.28 * tuck)),
            pitch_L=-36.0 * tuck,
            pitch_R=-26.0 * tuck,
            hand_L=Vector((0.30, -0.44, 1.38)),
            hand_R=Vector((-0.34, -0.32, 1.32)),
        )

    def clip_guard(base_g: dict):
        def eval_fn(f: int):
            t = min(1.0, (f + 1) / 3.0)
            return blend_poses(idle if base_g is guard_stand else crouch, base_g, ease_out_expo(t))
        return 12, eval_fn

    def clip_hitstun(f: int):
        t = f / 17.0
        if t < 0.22:
            return blend_poses(idle, hit_pose, ease_out_expo(t / 0.22))
        return blend_poses(hit_pose, idle, ease_in_out((t - 0.22) / 0.78))

    def clip_knockdown(f: int):
        t = f / 25.0
        if t < 0.45:
            return blend_poses(hit_pose, kd_pose, ease_in_out(t / 0.45))
        # Bounce subtly on ground impact at t=0.45..0.65
        bounce = max(0.0, math.sin((t - 0.45) / 0.25 * math.pi)) * 0.06 if t < 0.70 else 0.0
        p = make_pose_mod(kd_pose, hips_off=kd_pose["hips_off"] + Vector((0.0, 0.0, bounce)))
        return p

    def clip_wakeup(f: int):
        t = f / 9.0
        mid = make_pose_mod(
            crouch,
            hips_off=Vector((0.0, 0.12, -0.46)),
            foot_L=Vector((0.20, -0.22, az)),
            foot_R=Vector((-0.22, 0.22, az)),
        )
        if t < 0.55:
            return blend_poses(kd_pose, mid, ease_in_out(t / 0.55))
        return blend_poses(mid, idle, ease_out_expo((t - 0.55) / 0.45))

    def clip_ko(f: int):
        t = f / 39.0
        return blend_poses(hit_pose, ko_pose, ease_in_out(min(1.0, t / 0.70)))

    def clip_victory(f: int):
        t = min(1.0, f / 24.0)
        b = math.sin(2.0 * math.pi * max(0.0, (f - 24) / 36.0))
        p = blend_poses(idle, victory_pose, ease_out_expo(t))
        if f >= 24:
            p["hips_off"] = p["hips_off"] + Vector((0.0, 0.0, 0.01 * b))
            p["hand_R"] = p["hand_R"] + Vector((0.0, 0.0, 0.015 * b))
        return p

    return {
        "idle": (60, clip_idle),
        "walk_fwd": clip_walk(True),
        "walk_back": clip_walk(False),
        "crouch": (12, clip_crouch),
        "dash_fwd": (14, clip_dash_fwd),
        "backdash": (18, clip_backdash),
        "jump": (36, clip_jump),
        "guard_stand": clip_guard(guard_stand),
        "guard_crouch": clip_guard(guard_crouch),
        "attack_light": sar_anim(idle, coil_5L, act_5L, fol_5L, S5L, A5L, R5L),
        "attack_crouch_light": sar_anim(crouch, coil_2L, act_2L, fol_2L, S2L, A2L, R2L),
        "attack_medium": sar_anim(idle, coil_5M, act_5M, fol_5M, S5M, A5M, R5M),
        "attack_crouch_medium": sar_anim(crouch, coil_2M, act_2M, fol_2M, S2M, A2M, R2M),
        "attack_heavy": sar_anim(idle, coil_5H, act_5H, fol_5H, S5H, A5H, R5H),
        "attack_anti_air": sar_anim(crouch, coil_2H, act_2H, fol_2H, S2H, A2H, R2H),
        "attack_special": sar_anim(idle, coil_sp1, act_sp1, fol_sp1, SSP, ASP, RSP),
        "attack_special_2": sar_anim(idle, coil_sp2, act_sp2, fol_sp2, SSP2, ASP2, RSP2),
        "attack_air": sar_anim(air_base, coil_air, act_air, fol_air, SAIR, AAIR, RAIR),
        "attack_throw": sar_anim(idle, coil_throw, act_throw, fol_throw, STH, ATH, RTH),
        "attack_super": sar_anim(idle, coil_sup, act_sup, fol_sup, SSUP, ASUP, RSUP),
        "hitstun": (18, clip_hitstun),
        "knockdown": (26, clip_knockdown),
        "wakeup": (10, clip_wakeup),
        "ko": (40, clip_ko),
        "victory": (60, clip_victory),
    }


def bake_all_actions(arm_obj, solver: PoseSolver, clips: dict):
    arm_obj.animation_data_create()
    created_actions = []

    for clip_name, (total_frames, eval_fn) in clips.items():
        act = bpy.data.actions.new(name=clip_name)
        arm_obj.animation_data.action = act

        # Keyframe every frame 0..total_frames-1 (at 60 FPS -> exact 1/60s per step!)
        for f in range(total_frames):
            pose_dict = eval_fn(f)
            solver.apply_pose_dict(pose_dict)
            solver.keyframe_all(frame=f)

        # Ensure cyclic idle/walk loops smoothly by matching frame total_frames to frame 0
        if clip_name in ("idle", "walk_fwd", "walk_back"):
            pose_dict = eval_fn(0)
            solver.apply_pose_dict(pose_dict)
            solver.keyframe_all(frame=total_frames)

        # Push onto NLA track so Blender 5.2 glTF exporter cleanly exports every Action
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = clip_name
        strip = track.strips.new(clip_name, 0, act)
        strip.action_frame_start = 0
        strip.action_frame_end = float(total_frames if clip_name in ("idle", "walk_fwd", "walk_back") else (total_frames - 1))
        created_actions.append((clip_name, total_frames))

    arm_obj.animation_data.action = None
    solver.reset_pose()
    return created_actions


# ==============================================================================
# 5. RENDU PLANCHE CONTACT MULTI-POSES POUR AUDIT QA VISUEL
# ==============================================================================

def render_pose_contact_sheet(char_id: str, arm_obj, clips: dict, solver: PoseSolver):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "NONE"
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 360
    scene.render.resolution_y = 450
    scene.view_settings.view_transform = (
        "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    )

    # Dark studio background + 3-point lighting
    world = bpy.data.worlds.new(f"World_{char_id}")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.025, 0.030, 0.042, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    def add_light(name, ltype, loc, rot_deg, color, energy):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.color = color
        ld.energy = energy
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    add_light("KeyLight", "AREA", (-1.8, -2.5, 2.3), (58, 0, -34), (1.0, 0.94, 0.84), 220.0)
    add_light("FillLight", "AREA", (2.2, -2.1, 1.6), (70, 0, 44), (0.62, 0.77, 0.95), 75.0)
    add_light("RimLight", "AREA", (0.2, 2.4, 2.3), (-55, 0, 180), (0.86, 0.92, 1.0), 210.0)

    # Subtle floor quad at Z=0 for ground contact check
    fmesh = bpy.data.meshes.new("_TempFloorMesh")
    fmesh.from_pydata([(-2.0, -2.0, -0.001), (2.0, -2.0, -0.001), (2.0, 2.0, -0.001), (-2.0, 2.0, -0.001)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new("_TempFloor", fmesh)
    bpy.context.collection.objects.link(floor)
    fmat = bpy.data.materials.new("_FloorMat")
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.085, 0.095, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(fmat)

    cam_d = bpy.data.cameras.new("PoseCam")
    cam_d.lens = 45.0
    cam_o = bpy.data.objects.new("PoseCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    # 3/4 side view (shows depth, weapon reach, and ground contact clearly!)
    cam_o.location = (-2.6, -2.5, 1.08)
    cam_o.rotation_euler = tuple(math.radians(a) for a in (87.0, 0.0, -45.0))

    # Pick 8 diagnostic frames across key animations
    if char_id == "swordsman_weldyn":
        samples = [
            ("IDLE", "idle", 0),
            ("GUARD", "guard_stand", 6),
            ("5L_ACT", "attack_light", 5),
            ("5M_ACT", "attack_medium", 8),
            ("5H_ACT", "attack_heavy", 12),
            ("2H_ACT", "attack_anti_air", 11),
            ("236_SP", "attack_special", 12),
            ("VICTORY", "victory", 35),
        ]
    else:
        samples = [
            ("IDLE", "idle", 0),
            ("CROUCH", "crouch", 8),
            ("5L_ACT", "attack_light", 6),
            ("5M_ACT", "attack_medium", 10),
            ("5H_ACT", "attack_heavy", 14),
            ("2H_ACT", "attack_anti_air", 13),
            ("214_CHG", "attack_special_2", 14),
            ("VICTORY", "victory", 35),
        ]

    # Supprime les NLA tracks apres export pour evaluer directement chaque Action bakee via frame_set()
    if arm_obj.animation_data:
        for tr in list(arm_obj.animation_data.nla_tracks):
            arm_obj.animation_data.nla_tracks.remove(tr)

    panel_paths = []
    for tag, clip_name, frame_idx in samples:
        arm_obj.animation_data.action = bpy.data.actions[clip_name]
        scene.frame_set(frame_idx)
        bpy.context.view_layer.update()
        out_p = RENDERS_DIR / f"_tmp_{char_id}_{tag}.png"
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        panel_paths.append((tag, out_p))

    # Assemble 4x2 contact sheet using Pillow
    try:
        from PIL import Image, ImageDraw
        cols, rows = 4, 2
        w, h = 420, 520
        sheet = Image.new("RGB", (w * cols, h * rows), (18, 20, 24))
        draw = ImageDraw.Draw(sheet)
        for idx, (tag, p) in enumerate(panel_paths):
            im = Image.open(p).convert("RGB")
            cx = (idx % cols) * w
            cy = (idx // cols) * h
            sheet.paste(im, (cx, cy))
            draw.rectangle([cx + 8, cy + 8, cx + 140, cy + 34], fill=(10, 12, 16))
            draw.text((cx + 16, cy + 14), f"{char_id[:5].upper()} | {tag}", fill=(245, 225, 160))
            p.unlink(missing_ok=True)
        sheet_out = RENDERS_DIR / f"{char_id}_combat_poses_sheet.png"
        sheet.save(sheet_out)
        print(f"[{char_id}] Saved combat pose contact sheet -> {sheet_out}")
    except ImportError:
        # Fallback sans Pillow : assemblage 4x2 via bpy.data.images + numpy (livrés avec Blender)
        try:
            import numpy as np
            cols, rows = 4, 2
            tiles = []
            for _tag, pth in panel_paths:
                img = bpy.data.images.load(str(pth), check_existing=False)
                tw, th = img.size
                arr = np.array(img.pixels[:], dtype=np.float32).reshape(th, tw, 4)
                tiles.append(arr)
                bpy.data.images.remove(img)
            th, tw = tiles[0].shape[:2]
            sheet_arr = np.zeros((th * rows, tw * cols, 4), dtype=np.float32)
            sheet_arr[..., :3] = (18 / 255.0, 20 / 255.0, 24 / 255.0)
            sheet_arr[..., 3] = 1.0
            for idx, arr in enumerate(tiles):
                cx = (idx % cols) * tw
                cy = (rows - 1 - (idx // cols)) * th  # origine image Blender = bas-gauche
                sheet_arr[cy:cy + th, cx:cx + tw, :] = arr
            sheet_img = bpy.data.images.new(f"{char_id}_sheet", tw * cols, th * rows, alpha=False)
            sheet_img.pixels.foreach_set(sheet_arr.ravel())
            sheet_img.file_format = "PNG"
            out_dirs = [RENDERS_DIR, ROOT / "assets_pipeline" / "rigged_characters" / "renders"]
            for od in out_dirs:
                od.mkdir(parents=True, exist_ok=True)
                sheet_img.filepath_raw = str(od / f"{char_id}_combat_poses_sheet.png")
                sheet_img.save()
                print(f"[{char_id}] Saved combat pose contact sheet (bpy fallback) -> {sheet_img.filepath_raw}")
            bpy.data.images.remove(sheet_img)
            for _tag, pth in panel_paths:
                pth.unlink(missing_ok=True)
        except Exception as exc2:
            print(f"[{char_id}] bpy sheet assembly warning: {exc2}")
    except Exception as exc:
        print(f"[{char_id}] sheet assembly warning: {exc}")

    # Clean temporary render objects before exporting or exit
    bpy.data.objects.remove(floor, do_unlink=True)
    solver.reset_pose()


# ==============================================================================
# 6. PIPELINE PRINCIPAL PAR COMBATTANT
# ==============================================================================

def process_fighter(char_id: str, render_sheet: bool = True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    src_glb = GLB_DIR / f"char_{char_id}.glb"
    if not src_glb.exists():
        raise FileNotFoundError(f"Missing source GLB: {src_glb}")

    bpy.ops.import_scene.gltf(filepath=str(src_glb))
    # Idempotence : supprime toute ancienne Armature/Action si le GLB etait deja riggue
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    for o in list(bpy.data.objects):
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o, do_unlink=True)
    body_obj = [o for o in bpy.data.objects if o.type == "MESH" and "Body" in o.name][0]
    weapon_obj = bpy.data.objects["Weapon_R"]
    for o in (body_obj, weapon_obj):
        o.parent = None
        for m in list(o.modifiers):
            if m.type == "ARMATURE":
                o.modifiers.remove(m)

    spec = get_skeleton_spec(char_id)
    arm_obj = build_armature_and_skin(char_id, body_obj, weapon_obj, spec)
    apply_lossless_orm_material(char_id, [body_obj, weapon_obj])

    solver = PoseSolver(arm_obj, spec)
    clips = build_combat_clips(char_id, spec)
    actions_info = bake_all_actions(arm_obj, solver, clips)
    print(f"[{char_id}] Baked {len(actions_info)} 60Hz actions: {[a[0] for a in actions_info]}")

    # Export GLB (Armature + Body + Weapon_R + All 25 Actions at 60Hz)
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    body_obj.select_set(True)
    weapon_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    out_glb = GLB_DIR / f"char_{char_id}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_all_influences=False,
        export_def_bones=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=True,
        export_bake_animation=True,
        export_optimize_animation_size=True,
        export_reset_pose_bones=True,
    )
    print(f"[{char_id}] EXPORTED RIGGED GLB -> {out_glb} ({out_glb.stat().st_size} bytes)")

    game_glb = GAME_CHAR_DIR / f"char_{char_id}.glb"
    shutil.copy2(out_glb, game_glb)
    print(f"[{char_id}] COPIED TO GAME -> {game_glb}")

    if render_sheet:
        render_pose_contact_sheet(char_id, arm_obj, clips, solver)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--fighter", choices=["swordsman_weldyn", "grunt_northerner", "both"], default="both")
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args(argv)
    targets = ["swordsman_weldyn", "grunt_northerner"] if args.fighter == "both" else [args.fighter]
    for t in targets:
        process_fighter(t, render_sheet=not args.no_render)


if __name__ == "__main__":
    main()
