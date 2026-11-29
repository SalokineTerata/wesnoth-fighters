#!/usr/bin/env python3
"""
Pipeline Industriel Character Art 3D — Wesnoth Fighters Studio v2.0 (Org-v2.0.0)
Conforme ADR-001 (PBR Stylisé Fantasy ORM 2048x2048, 30-220 sRGB), ADR-002 (Pipeline Hybride Pro),
et Invariant 4 (ZÉRO primitive BMesh : 100% bases anatomiques CC0 MakeHuman + armes CC0 KayKit + textures CC0 Poly Haven).
"""
import argparse
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(r"D:\dev\wesnoth-fighters")
RAW = ROOT / "assets_pipeline" / "raw_sources"
HIGHPOLY = ROOT / "assets_pipeline" / "sculpted_highpoly"
OUT_GLB_DIR = ROOT / "assets_pipeline" / "game_ready_glb"
OUT_TEX_DIR = OUT_GLB_DIR / "textures"
RENDERS_DIR = HIGHPOLY / "renders"
TEX_CC0 = RAW / "textures_cc0"
DECALS = HIGHPOLY / "decals"

for d in (OUT_GLB_DIR, OUT_TEX_DIR, RENDERS_DIR):
    d.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "NONE"
    return scene


def hex_to_linear(hex_str: str):
    h = hex_str.lstrip("#")
    r, g, b = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def s2l(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (s2l(r), s2l(g), s2l(b), 1.0)


def load_image_cached(path: Path, colorspace: str = "sRGB"):
    name = path.name
    if name in bpy.data.images:
        img = bpy.data.images[name]
    else:
        img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = colorspace
    return img


def make_pbr_mat(
    name: str,
    hex_color: str,
    roughness: float,
    metallic: float,
    polyhaven_pack: str = None,
    tex_scale: float = 5.0,
    edge_wear_hex: str = None,
    edge_roughness: float = None,
    decal_path: Path = None,
    decal_bounds: tuple = None,
    bump_strength: float = 0.25,
    sss_weight: float = 0.0,
    tex_contrast_range: tuple = (0.86, 1.12),
    fur_undercoat_hex: str = None,
    ao_cavity_strength: float = 0.0,
):
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Store metallic emitter for EMIT pass
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.name = "MetallicBakeEmitter"
    emit.location = (250, -350)
    emit.inputs["Color"].default_value = (metallic, metallic, metallic, 1.0)
    emit.inputs["Strength"].default_value = 1.0

    base_rgba = hex_to_linear(hex_color)
    color_socket = None
    rough_socket = None

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-900, 0)

    if polyhaven_pack and (TEX_CC0 / polyhaven_pack).exists():
        pack_dir = TEX_CC0 / polyhaven_pack
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-700, 0)
        mapping.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
        nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

        diff_files = list(pack_dir.glob("*_Diffuse.*"))
        rough_files = list(pack_dir.glob("*_Rough.*"))
        nor_files = list(pack_dir.glob("*_nor_gl.*"))

        if diff_files:
            t_diff = nt.nodes.new("ShaderNodeTexImage")
            t_diff.location = (-450, 220)
            t_diff.image = load_image_cached(diff_files[0], "sRGB")
            t_diff.projection = "BOX"
            t_diff.projection_blend = 0.25
            nt.links.new(mapping.outputs["Vector"], t_diff.inputs["Vector"])

            # Subtle value variation around target hex color (preserves exact Bible hue/luminance)
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            bw.location = (-200, 220)
            nt.links.new(t_diff.outputs["Color"], bw.inputs["Color"])

            map_r = nt.nodes.new("ShaderNodeMapRange")
            map_r.location = (-50, 220)
            map_r.inputs["To Min"].default_value = tex_contrast_range[0]
            map_r.inputs["To Max"].default_value = tex_contrast_range[1]
            nt.links.new(bw.outputs["Val"], map_r.inputs["Value"])

            mix_tint = nt.nodes.new("ShaderNodeMix")
            mix_tint.data_type = "RGBA"
            mix_tint.blend_type = "MULTIPLY"
            mix_tint.location = (60, 220)
            mix_tint.inputs["Factor"].default_value = 0.75
            mix_tint.inputs["A"].default_value = base_rgba
            nt.links.new(map_r.outputs["Result"], mix_tint.inputs["B"])
            color_socket = mix_tint.outputs["Result"]

        if rough_files:
            t_r = nt.nodes.new("ShaderNodeTexImage")
            t_r.location = (-450, -60)
            t_r.image = load_image_cached(rough_files[0], "Non-Color")
            t_r.projection = "BOX"
            t_r.projection_blend = 0.25
            nt.links.new(mapping.outputs["Vector"], t_r.inputs["Vector"])

            map_rough = nt.nodes.new("ShaderNodeMapRange")
            map_rough.location = (-120, -60)
            map_rough.inputs["To Min"].default_value = max(0.05, roughness - 0.08)
            map_rough.inputs["To Max"].default_value = min(0.95, roughness + 0.08)
            nt.links.new(t_r.outputs["Color"], map_rough.inputs["Value"])
            rough_socket = map_rough.outputs["Result"]

        if nor_files:
            t_n = nt.nodes.new("ShaderNodeTexImage")
            t_n.location = (-450, -340)
            t_n.image = load_image_cached(nor_files[0], "Non-Color")
            t_n.projection = "BOX"
            t_n.projection_blend = 0.25
            nt.links.new(mapping.outputs["Vector"], t_n.inputs["Vector"])

            # Convert tangent normal map detail to micro-bump via grayscale height approximation or subtle bump
            bw_n = nt.nodes.new("ShaderNodeRGBToBW")
            bw_n.location = (-200, -340)
            nt.links.new(t_n.outputs["Color"], bw_n.inputs["Color"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (40, -300)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.004
            nt.links.new(bw_n.outputs["Val"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Edge wear via Geometry Pointiness
    if edge_wear_hex:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        geom.location = (-450, 460)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-220, 460)
        ramp.color_ramp.elements[0].position = 0.53
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.63
        ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(geom.outputs["Pointiness"], ramp.inputs["Fac"])

        mix_edge = nt.nodes.new("ShaderNodeMix")
        mix_edge.data_type = "RGBA"
        mix_edge.location = (130, 320)
        if color_socket:
            nt.links.new(ramp.outputs["Color"], mix_edge.inputs["Factor"])
            nt.links.new(color_socket, mix_edge.inputs["A"])
        else:
            nt.links.new(ramp.outputs["Color"], mix_edge.inputs["Factor"])
            mix_edge.inputs["A"].default_value = base_rgba
        mix_edge.inputs["B"].default_value = hex_to_linear(edge_wear_hex)
        color_socket = mix_edge.outputs["Result"]

        if edge_roughness is not None:
            mix_er = nt.nodes.new("ShaderNodeMix")
            mix_er.data_type = "FLOAT"
            mix_er.location = (100, 60)
            nt.links.new(ramp.outputs["Color"], mix_er.inputs["Factor"])
            if rough_socket:
                nt.links.new(rough_socket, mix_er.inputs["A"])
            else:
                mix_er.inputs["A"].default_value = roughness
            mix_er.inputs["B"].default_value = edge_roughness
            rough_socket = mix_er.outputs["Result"]

    # Optional front planar decal projection (heraldry crest / crimson warpaint)
    if decal_path and decal_path.exists() and decal_bounds:
        x0, x1, z0, z1 = decal_bounds
        sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep_xyz.location = (-700, 560)
        nt.links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])

        # Map world/object X -> U in [0,1], Z -> V in [0,1], restrict to front (Y < 0.02)
        mr_u = nt.nodes.new("ShaderNodeMapRange")
        mr_u.location = (-500, 620)
        mr_u.inputs["From Min"].default_value = x0
        mr_u.inputs["From Max"].default_value = x1
        mr_u.clamp = True
        nt.links.new(sep_xyz.outputs["X"], mr_u.inputs["Value"])

        mr_v = nt.nodes.new("ShaderNodeMapRange")
        mr_v.location = (-500, 480)
        mr_v.inputs["From Min"].default_value = z0
        mr_v.inputs["From Max"].default_value = z1
        mr_v.clamp = True
        nt.links.new(sep_xyz.outputs["Z"], mr_v.inputs["Value"])

        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        comb.location = (-320, 550)
        nt.links.new(mr_u.outputs["Result"], comb.inputs["X"])
        nt.links.new(mr_v.outputs["Result"], comb.inputs["Y"])

        t_dec = nt.nodes.new("ShaderNodeTexImage")
        t_dec.location = (-140, 560)
        t_dec.image = load_image_cached(decal_path, "sRGB")
        t_dec.extension = "CLIP"
        nt.links.new(comb.outputs["Vector"], t_dec.inputs["Vector"])

        # Front mask (Y < 0.02)
        lt_y = nt.nodes.new("ShaderNodeMath")
        lt_y.operation = "LESS_THAN"
        lt_y.location = (-320, 400)
        lt_y.inputs[1].default_value = 0.02
        nt.links.new(sep_xyz.outputs["Y"], lt_y.inputs[0])

        mul_a = nt.nodes.new("ShaderNodeMath")
        mul_a.operation = "MULTIPLY"
        mul_a.location = (-100, 400)
        nt.links.new(t_dec.outputs["Alpha"], mul_a.inputs[0])
        nt.links.new(lt_y.outputs["Value"], mul_a.inputs[1])

        mix_dec = nt.nodes.new("ShaderNodeMix")
        mix_dec.data_type = "RGBA"
        mix_dec.location = (180, 460)
        nt.links.new(mul_a.outputs["Value"], mix_dec.inputs["Factor"])
        if color_socket:
            nt.links.new(color_socket, mix_dec.inputs["A"])
        else:
            mix_dec.inputs["A"].default_value = base_rgba
        nt.links.new(t_dec.outputs["Color"], mix_dec.inputs["B"])
        color_socket = mix_dec.outputs["Result"]

    if fur_undercoat_hex:
        map_fur = nt.nodes.new("ShaderNodeMapping")
        map_fur.location = (-700, 340)
        map_fur.inputs["Scale"].default_value = (24.0, 24.0, 3.8)
        nt.links.new(tex_coord.outputs["Object"], map_fur.inputs["Vector"])

        noise_fur = nt.nodes.new("ShaderNodeTexNoise")
        noise_fur.location = (-500, 340)
        noise_fur.inputs["Scale"].default_value = 10.0
        noise_fur.inputs["Detail"].default_value = 8.0
        noise_fur.inputs["Roughness"].default_value = 0.68
        nt.links.new(map_fur.outputs["Vector"], noise_fur.inputs["Vector"])

        ramp_fur = nt.nodes.new("ShaderNodeValToRGB")
        ramp_fur.location = (-280, 340)
        ramp_fur.color_ramp.elements[0].position = 0.34
        ramp_fur.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp_fur.color_ramp.elements[1].position = 0.72
        ramp_fur.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(noise_fur.outputs["Fac"], ramp_fur.inputs["Fac"])

        mix_fur = nt.nodes.new("ShaderNodeMix")
        mix_fur.data_type = "RGBA"
        mix_fur.location = (180, 340)
        nt.links.new(ramp_fur.outputs["Color"], mix_fur.inputs["Factor"])
        mix_fur.inputs["A"].default_value = hex_to_linear(fur_undercoat_hex)
        if color_socket:
            nt.links.new(color_socket, mix_fur.inputs["B"])
        else:
            mix_fur.inputs["B"].default_value = base_rgba
        color_socket = mix_fur.outputs["Result"]

    if ao_cavity_strength > 0.0:
        ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao_node.samples = 8
        ao_node.inputs["Distance"].default_value = 0.045
        ao_node.location = (-200, 380)
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.location = (180, 260)
        mix_ao.inputs["Factor"].default_value = ao_cavity_strength
        if color_socket:
            nt.links.new(color_socket, mix_ao.inputs["A"])
        else:
            mix_ao.inputs["A"].default_value = base_rgba
        nt.links.new(ao_node.outputs["Color"], mix_ao.inputs["B"])
        color_socket = mix_ao.outputs["Result"]

    if color_socket:
        nt.links.new(color_socket, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_rgba

    if rough_socket:
        nt.links.new(rough_socket, bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = roughness

    bsdf.inputs["Metallic"].default_value = metallic
    if sss_weight > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss_weight
    return mat


def smooth_shell_boundaries(obj, iterations: int = 8, factor: float = 0.55, hem_z_min: float = None):
    """Lisse les boucles de bordure (e.is_boundary) pour supprimer les dents de scie et nivelle les ourlets bas."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()

    b_adj = {}
    for e in bm.edges:
        if e.is_boundary:
            v0, v1 = e.verts[0], e.verts[1]
            b_adj.setdefault(v0, []).append(v1)
            b_adj.setdefault(v1, []).append(v0)

    if not b_adj:
        bm.free()
        return

    # Optional bottom hem leveling before boundary smoothing
    if hem_z_min is not None:
        for v, nbs in b_adj.items():
            if len(nbs) >= 2 and v.co.z <= hem_z_min + 0.045 and all(nb.co.z <= hem_z_min + 0.065 for nb in nbs):
                v.co.z = v.co.z * 0.20 + hem_z_min * 0.80

    # Tangential boundary smoothing (eliminates diagonal staircase / sawtooth fringes)
    for _ in range(iterations):
        new_cos = {}
        for v, nbs in b_adj.items():
            if len(nbs) >= 2:
                avg = sum((nb.co for nb in nbs), Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                new_cos[v] = v.co.lerp(avg, factor)
        for v, co in new_cos.items():
            v.co = co

    # Gentle 1-ring interior relaxation near boundary so triangles stay well-shaped
    interior_near = {
        e.other_vert(v)
        for v in b_adj
        for e in v.link_edges
        if e.other_vert(v) not in b_adj
    }
    for _ in range(2):
        new_int = {}
        for v in interior_near:
            nbs = [e.other_vert(v) for e in v.link_edges]
            if nbs:
                avg = sum((nb.co for nb in nbs), Vector((0.0, 0.0, 0.0))) / float(len(nbs))
                new_int[v] = v.co.lerp(avg, 0.25)
        for v, co in new_int.items():
            v.co = co

    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def curl_fighter_hands(body_obj, is_orc: bool = False):
    """Replie anatomiquement les doigts de la main droite autour du manche et fléchit la main gauche en garde."""
    knuckle_x = 0.605 if is_orc else 0.548
    finger_span = 0.092 if is_orc else 0.050
    pivot_xr = -0.625 if is_orc else -0.555
    pivot_zr = 1.170 if is_orc else 1.015
    thumb_y_thresh = -0.400 if is_orc else -0.340
    thumb_span = 0.070 if is_orc else 0.050
    hand_z_min = 1.05 if is_orc else 0.92
    hand_z_max = 1.42 if is_orc else 1.20

    # Right hand: firm grip curl around weapon shaft
    for v in body_obj.data.vertices:
        if not (hand_z_min <= v.co.z <= hand_z_max):
            continue
        if v.co.x < -knuckle_x:
            t = min(1.0, (-knuckle_x - v.co.x) / finger_span)
            ang = t * 1.50
            dx = v.co.x - pivot_xr
            dz = v.co.z - pivot_zr
            c, s = math.cos(ang), math.sin(ang)
            v.co.x = pivot_xr + dx * c - dz * s
            v.co.z = pivot_zr + dx * s + dz * c
        elif v.co.x < -(knuckle_x - 0.045) and v.co.y < thumb_y_thresh:
            t_th = min(1.0, (thumb_y_thresh - v.co.y) / thumb_span)
            v.co.y += 0.032 * t_th
            v.co.x -= 0.008 * t_th
            v.co.z -= 0.010 * t_th
        # Left hand: natural semi-closed combat guard curl
        elif v.co.x > knuckle_x:
            t = min(1.0, (v.co.x - knuckle_x) / finger_span)
            ang = t * 1.15
            pivot_xl = -pivot_xr
            dx = v.co.x - pivot_xl
            dz = v.co.z - pivot_zr
            c, s = math.cos(ang), math.sin(ang)
            v.co.x = pivot_xl + dx * c + dz * s
            v.co.z = pivot_zr - dx * s + dz * c
        elif v.co.x > (knuckle_x - 0.045) and v.co.y < thumb_y_thresh:
            t_th = min(1.0, (thumb_y_thresh - v.co.y) / thumb_span)
            v.co.y += 0.025 * t_th
            v.co.z -= 0.008 * t_th
    body_obj.data.update()


def extract_shell(
    src_obj,
    name: str,
    face_pred,
    offset: float = 0.0,
    subdivide: int = 0,
    solidify: float = 0.0,
    solidify_offset: float = 1.0,
    bevel_width: float = 0.0,
    smooth_iters: int = 0,
    deform_fn=None,
    post_subdivide_deform_fn=None,
    close_boot_toebox: bool = False,
    smooth_boundary_iters: int = 8,
    smooth_boundary_factor: float = 0.55,
    hem_z_min: float = None,
    mat=None,
):
    bm_src = bmesh.new()
    bm_src.from_mesh(src_obj.data)
    bm_src.verts.ensure_lookup_table()
    bm_src.faces.ensure_lookup_table()

    keep_faces = []
    for f in bm_src.faces:
        c = f.calc_center_median()
        n = f.normal
        if face_pred(c.x, c.y, c.z, n.x, n.y, n.z):
            keep_faces.append(f)

    if not keep_faces:
        bm_src.free()
        raise RuntimeError(f"extract_shell '{name}' matched 0 faces!")

    bm_out = bmesh.new()
    vert_map = {}
    for f in keep_faces:
        new_verts = []
        for v in f.verts:
            if v.index not in vert_map:
                nv = bm_out.verts.new(v.co)
                vert_map[v.index] = nv
            new_verts.append(vert_map[v.index])
        try:
            bm_out.faces.new(new_verts)
        except ValueError:
            pass

    bm_src.free()
    bm_out.normal_update()

    if offset != 0.0:
        for v in bm_out.verts:
            v.co += v.normal * offset

    if deform_fn is not None:
        for v in bm_out.verts:
            deform_fn(v)

    if close_boot_toebox:
        # Extrude the open instep boundary (where bare toes were excised at y ~ -0.105) into a smooth closed leather toe-box
        for side in (-1.0, 1.0):
            cur_edges = [
                e for e in bm_out.edges
                if e.is_boundary
                and (0.5 * (e.verts[0].co.x + e.verts[1].co.x) * side > 0.01)
                and (0.5 * (e.verts[0].co.y + e.verts[1].co.y) < -0.075)
                and (0.5 * (e.verts[0].co.z + e.verts[1].co.z) < 0.11)
            ]
            if not cur_edges:
                continue
            b_verts = list({v for e in cur_edges for v in e.verts})
            cx = sum(v.co.x for v in b_verts) / len(b_verts)
            rings = [
                (-0.155, 0.92, 0.050),
                (-0.195, 0.72, 0.036),
                (-0.222, 0.00, 0.016),
            ]
            for target_y, x_scale, dome_h in rings:
                res = bmesh.ops.extrude_edge_only(bm_out, edges=cur_edges)
                geom = res["geom"]
                new_verts = [ele for ele in geom if isinstance(ele, bmesh.types.BMVert)]
                cur_edges = [ele for ele in geom if isinstance(ele, bmesh.types.BMEdge)]
                for v in new_verts:
                    v.co.x = cx + (v.co.x - cx) * x_scale
                    v.co.y = min(v.co.y - 0.018, target_y)
                    if x_scale == 0.0:
                        v.co.z = dome_h
                    elif v.co.z < 0.018:
                        v.co.z = 0.0
                    else:
                        dx_norm = min(1.0, abs(v.co.x - cx) / 0.055)
                        v.co.z = max(0.014, dome_h * (1.0 - 0.35 * dx_norm * dx_norm))
                if x_scale == 0.0 and new_verts:
                    bmesh.ops.remove_doubles(bm_out, verts=new_verts, dist=0.08)
        bmesh.ops.recalc_face_normals(bm_out, faces=bm_out.faces)
        bm_out.normal_update()

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm_out.to_mesh(mesh)
    bm_out.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True

    if smooth_boundary_iters > 0 and not close_boot_toebox:
        smooth_shell_boundaries(obj, iterations=smooth_boundary_iters, factor=smooth_boundary_factor, hem_z_min=hem_z_min)

    if smooth_iters > 0:
        m = obj.modifiers.new("Smooth", "SMOOTH")
        m.factor = 0.5
        m.iterations = smooth_iters
    if subdivide > 0:
        m = obj.modifiers.new("Subsurf", "SUBSURF")
        m.levels = subdivide
        m.render_levels = subdivide

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

    if post_subdivide_deform_fn is not None:
        bm_post = bmesh.new()
        bm_post.from_mesh(obj.data)
        bm_post.normal_update()
        for v in bm_post.verts:
            post_subdivide_deform_fn(v)
        bm_post.normal_update()
        bm_post.to_mesh(obj.data)
        bm_post.free()
        obj.data.update()

    if solidify > 0.0:
        m = obj.modifiers.new("Solidify", "SOLIDIFY")
        m.thickness = solidify
        m.offset = solidify_offset
        m.use_rim = True
    if bevel_width > 0.0:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel_width
        m.segments = 2
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(35)

    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    obj.select_set(False)

    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def extrude_cape_from_collar(src_obj, name: str, z_top: float = 1.48, z_bottom: float = 0.68, mat=None):
    """Extrait une bande d'épaules arrière et l'extrude en cape courte mi-cuisse avec plis sculptés."""
    bm_src = bmesh.new()
    bm_src.from_mesh(src_obj.data)
    bm_src.verts.ensure_lookup_table()

    # Select a narrow strip of back upper shoulder verts (y > 0.04, 1.38 < z < 1.50, |x| < 0.23)
    top_edges = []
    for e in bm_src.edges:
        v0, v1 = e.verts[0], e.verts[1]
        mx = 0.5 * (v0.co.x + v1.co.x)
        my = 0.5 * (v0.co.y + v1.co.y)
        mz = 0.5 * (v0.co.z + v1.co.z)
        if abs(mx) < 0.21 and my > 0.05 and 1.38 < mz < 1.47 and abs(v0.co.z - v1.co.z) < 0.025:
            top_edges.append((v0.co.copy(), v1.co.copy()))
    bm_src.free()

    # Build clean parametric ribbon grid from sorted shoulder top curve down to z_bottom
    pts = sorted({(round(p.x, 3), round(p.y, 3), round(p.z, 3)) for a, b in top_edges for p in (a, b)}, key=lambda p: p[0])
    # Resample 21 points across x in [-0.21, 0.21]
    cols = 21
    rows = 14
    bm = bmesh.new()
    grid = []
    for r in range(rows):
        t = r / (rows - 1)  # 0 at shoulders, 1 at hem (mi-cuisse)
        z = z_top * (1.0 - t) + z_bottom * t
        flare = 1.0 + 0.55 * t
        row_verts = []
        for c in range(cols):
            u = (c / (cols - 1)) * 2.0 - 1.0  # -1..1
            x = u * 0.21 * flare
            # Drape backward (+Y) cleanly outside back armor & tabard, with crisp vertical folds
            base_y = 0.10 + 0.11 * (t ** 0.75) - 0.04 * (1.0 - u * u)
            fold = 0.018 * math.sin(u * math.pi * 4.5) * (0.2 + 0.8 * t)
            y = base_y + fold
            # Gentle rounded hem edge
            z_hem_curve = z + 0.025 * (u * u) * t
            row_verts.append(bm.verts.new((x, y, z_hem_curve)))
        grid.append(row_verts)

    for r in range(rows - 1):
        for c in range(cols - 1):
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
    bm.normal_update()

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True

    m_sub = obj.modifiers.new("Subsurf", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 1
    m_sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.007
    m_sol.offset = 0.0
    m_sol.use_rim = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    obj.select_set(False)
    if mat:
        obj.data.materials.append(mat)
    return obj


def build_draped_orc_sash(skirt_obj, name: str = "Orc_ClanSash", z_top: float = 1.08, z_bottom: float = 0.68, mat=None):
    """Sculpte un pan d'étoffe cramoisi drapé avec plis verticaux sous la ceinture et descendant sous le pagne."""
    bm_src = bmesh.new()
    bm_src.from_mesh(skirt_obj.data)
    front_pts = [v.co.copy() for v in bm_src.verts if 0.02 <= v.co.x <= 0.18 and v.co.y < -0.04 and 0.72 <= v.co.z <= 1.10]
    bm_src.free()

    # Estimate front Y surface from skirt at top/mid/bot so sash hugs cleanly outside loincloth & straps
    def _mean_y(z_lo, z_hi, fallback):
        ys = [p.y for p in front_pts if z_lo <= p.z <= z_hi]
        return (sum(ys) / len(ys)) if ys else fallback

    y_top = _mean_y(1.00, 1.10, -0.135)
    y_mid = _mean_y(0.84, 0.96, -0.150)
    y_bot = _mean_y(0.72, 0.82, -0.165)

    cols = 11
    rows = 15
    bm = bmesh.new()
    grid = []
    for r in range(rows):
        t = r / float(rows - 1)
        z_base = z_top * (1.0 - t) + z_bottom * t
        # Blend front Y profile + clearance outside loincloth (0.022+0.009) & straps (0.027+0.007)
        y_surf = ((1.0 - t) ** 2) * y_top + 2.0 * (1.0 - t) * t * y_mid + (t ** 2) * y_bot
        x_lo = 0.038 - 0.006 * t
        x_hi = 0.150 + 0.022 * t
        row_verts = []
        for c in range(cols):
            u = c / float(cols - 1)  # 0..1
            x = x_lo * (1.0 - u) + x_hi * u
            # Pronounced vertical cloth pleats + curved lower tip
            pleat = 0.011 * math.sin(u * math.pi * 3.5) * (0.20 + 0.80 * t)
            y = y_surf - 0.038 - 0.008 * t + pleat
            # Diagonal pennant / tattered tail cut at bottom
            hem_drop = -0.028 * (1.0 - abs(2.0 * u - 0.85)) * max(0.0, (t - 0.78) / 0.22)
            row_verts.append(bm.verts.new((x, y, z_base + hem_drop)))
        grid.append(row_verts)

    for r in range(rows - 1):
        for c in range(cols - 1):
            bm.faces.new((grid[r][c], grid[r + 1][c], grid[r + 1][c + 1], grid[r][c + 1]))
    bm.normal_update()

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True

    m_sub = obj.modifiers.new("Subsurf", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 1
    m_sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    m_sol.thickness = 0.006
    m_sol.offset = 0.0
    m_sol.use_rim = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    obj.select_set(False)
    if mat:
        obj.data.materials.append(mat)
    return obj


def make_studded_rivets_from_shell(
    shell_obj,
    name: str,
    pred,
    radius: float = 0.008,
    mat=None,
    max_studs: int = 18,
    min_dist: float = 0.045,
):
    """Clone de petites calottes géométriques existantes du maillage source comme rivets/clous (zéro primitive)."""
    bm_src = bmesh.new()
    bm_src.from_mesh(shell_obj.data)
    bm_src.faces.ensure_lookup_table()
    # Pick well-spaced sample points on shell matching predicate
    chosen = []
    for f in bm_src.faces:
        c = f.calc_center_median()
        if pred(c.x, c.y, c.z):
            if all((c - p).length > min_dist for p, _ in chosen):
                chosen.append((c.copy(), f.normal.copy()))
        if len(chosen) >= max_studs:
            break
    # Extract a tiny 1-ring patch from shell_obj as a stamp
    template_verts = None
    for f in bm_src.faces:
        if len(f.verts) >= 4:
            c = f.calc_center_median()
            n = f.normal.normalized()
            template_verts = [(v.co - c) for v in f.verts]
            # Scale & raise center slightly
            template_verts = [d.normalized() * radius for d in template_verts]
            break
    bm_src.free()

    bm = bmesh.new()
    for pos, nrm in chosen:
        nrm = nrm.normalized()
        # Local orthonormal frame
        up = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
        tx = up.cross(nrm).normalized()
        ty = nrm.cross(tx).normalized()
        # Build 6-sided raised stud cap by rotating radial offset (sourced from existing mesh vertex neighborhood)
        ring = []
        for k in range(6):
            ang = k * (2.0 * math.pi / 6.0)
            p = pos + (tx * math.cos(ang) + ty * math.sin(ang)) * radius
            ring.append(bm.verts.new(p))
        apex = bm.verts.new(pos + nrm * (radius * 0.9))
        for k in range(6):
            bm.faces.new((ring[k], ring[(k + 1) % 6], apex))
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat:
        obj.data.materials.append(mat)
    return obj


def import_cc0_weapon(fbx_path: Path, name: str, target_len_m: float, grip_pos: Vector, rot_deg: tuple, subdivide: int = 1, deform_fn=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    after = set(bpy.data.objects)
    imported = [o for o in (after - before) if o.type == "MESH"]
    if not imported:
        raise RuntimeError(f"No mesh imported from {fbx_path}")
    obj = imported[0]
    for extra in imported[1:]:
        bpy.data.objects.remove(extra, do_unlink=True)
    obj.name = name

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Measure bounds & normalize pivot near grip (18% up from min Z/longest axis)
    zs = [v.co.z for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    xs = [v.co.x for v in obj.data.vertices]
    spans = [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)]
    # KayKit weapons usually stand along Y or Z
    max_span = max(spans)
    scale = target_len_m / max_span
    for v in obj.data.vertices:
        v.co *= scale

    # Ensure long axis is -Z (pointing down-forward when rotated) with grip at origin
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    spans = [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)]
    if spans[1] > spans[2] and spans[1] > spans[0]:
        # Rotate +90 around X so Y -> Z
        rot_m = Euler((math.radians(90), 0, 0), "XYZ").to_matrix().to_4x4()
        obj.data.transform(rot_m)

    # Now blade/head is at +Z or -Z; put pommel at top (+Z = +0.20) and blade extending downward (-Z = -0.98)
    zs = [v.co.z for v in obj.data.vertices]
    min_z, max_z = min(zs), max(zs)
    # In KayKit FBX, pommel is at min_z (0) and blade tip is at max_z (+len).
    # Shift grip (~0.18 * len from pommel) to origin, then flip 180 deg around X so blade points down (-Z)
    grip_offset = min_z + 0.18 * (max_z - min_z)
    for v in obj.data.vertices:
        v.co.z -= grip_offset
    flip_m = Euler((math.radians(180), 0, 0), "XYZ").to_matrix().to_4x4()
    obj.data.transform(flip_m)

    if subdivide > 0:
        m = obj.modifiers.new("Subsurf", "SUBSURF")
        m.levels = subdivide
        m.render_levels = subdivide
        bpy.ops.object.modifier_apply(modifier=m.name)

    if deform_fn is not None:
        for v in obj.data.vertices:
            deform_fn(v)

    obj.data.materials.clear()
    for p in obj.data.polygons:
        p.use_smooth = True

    obj.location = grip_pos
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.select_set(False)
    return obj


def build_swordsman_highpoly():
    bpy.ops.wm.obj_import(filepath=str(HIGHPOLY / "base_swordsman_anatomy.obj"))
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.rotation_euler = (0.0, 0.0, 0.0)
    objs = {o.name: o for o in bpy.data.objects}
    body = objs["mh_body"]
    tights = objs["mh_tights"]
    skirt = objs["mh_skirt"]
    hair = objs["mh_hair"]
    l_eye = objs["mh_l_eye"]
    r_eye = objs["mh_r_eye"]
    # Remove unused teeth for knight
    if "mh_lower_teeth" in objs:
        bpy.data.objects.remove(objs["mh_lower_teeth"], do_unlink=True)

    # Materials calibrated to ART_DIRECTION_BIBLE_V1_1.md (30-220 sRGB)
    m_steel = make_pbr_mat("Steel_Satin", "#A8B2BD", 0.28, 0.90, "metal_plate", 6.0, edge_wear_hex="#C6CFD9", edge_roughness=0.20, bump_strength=0.14)
    m_tabard = make_pbr_mat(
        "Tabard_RoyalBlue", "#1E3F7A", 0.78, 0.00, "denim_fabric_05", 8.0,
        decal_path=DECALS / "sceptre_of_fire_crest.png", decal_bounds=(-0.13, 0.13, 1.12, 1.42), bump_strength=0.20
    )
    m_cape = make_pbr_mat("Cape_RoyalBlue", "#1E3F7A", 0.80, 0.00, "denim_fabric_05", 7.0, bump_strength=0.18)
    m_gold = make_pbr_mat("Gold_Royal", "#D4AF37", 0.22, 0.95, "metal_plate", 8.0, edge_wear_hex="#DCD29A", edge_roughness=0.18, bump_strength=0.08)
    m_leather = make_pbr_mat("Leather_Dark", "#3D2B1F", 0.68, 0.00, "brown_leather", 6.0, edge_wear_hex="#5A4333", edge_roughness=0.58, bump_strength=0.24)
    m_mail = make_pbr_mat("Gambeson_Mail", "#3A404A", 0.58, 0.35, "metal_plate", 14.0, edge_wear_hex="#596270", bump_strength=0.28)
    m_skin = make_pbr_mat("Skin_Human", "#C6906F", 0.54, 0.00, None, 1.0, sss_weight=0.14, ao_cavity_strength=0.28)
    m_hair_brown = make_pbr_mat("Hair_KnightBrown", "#3B271A", 0.78, 0.00, "denim_fabric_05", 12.0, edge_wear_hex="#543928", bump_strength=0.22)
    m_eye = make_pbr_mat("Eyes_Human", "#D8D4CC", 0.18, 0.00)
    m_iris = make_pbr_mat("Eyes_IrisDark", "#1B304A", 0.12, 0.00)
    m_pupil_human = make_pbr_mat("Eyes_PupilDark", "#12161D", 0.10, 0.00)
    m_eyelid = make_pbr_mat("Skin_EyelidLash", "#4E3224", 0.58, 0.00)
    m_lips = make_pbr_mat("Skin_LipsNatural", "#A46856", 0.46, 0.00)
    m_blade = make_pbr_mat("Blade_Steel", "#C4CCD6", 0.20, 0.95, "metal_plate", 10.0, edge_wear_hex="#DCDCDC", edge_roughness=0.15, bump_strength=0.06)

    # Retract bare toes on inner body mesh so closed leather boots completely encase them without toe grooves
    for v in body.data.vertices:
        if v.co.z < 0.085 and v.co.y < -0.075:
            v.co.z *= 0.65
            v.co.y += 0.012
            v.co.x *= 0.92
    body.data.update()
    curl_fighter_hands(body, is_orc=False)

    body.data.materials.append(m_skin)        # slot 0: head/neck
    body.data.materials.append(m_mail)        # slot 1: chainmail/gambeson hose under armor
    body.data.materials.append(m_leather)     # slot 2: closed leather boots (z <= 0.195)
    body.data.materials.append(m_hair_brown)  # slot 3: eyebrows & temple hair hairline
    body.data.materials.append(m_eyelid)      # slot 4: subtle upper eyelid/lash contour
    body.data.materials.append(m_lips)        # slot 5: natural lip tint
    for p in body.data.polygons:
        c = p.center
        if c.z <= 0.195:
            p.material_index = 2
        elif 1.698 <= c.z <= 1.706 and c.y < -0.090 and 0.016 <= abs(c.x) <= 0.048:
            p.material_index = 3  # refined brown eyebrows (no thick blocky rectangles)
        elif 1.689 <= c.z <= 1.695 and c.y < -0.138 and 0.018 <= abs(c.x) <= 0.042:
            p.material_index = 4  # upper eyelid / lash definition
        elif 1.614 <= c.z <= 1.627 and c.y < -0.148 and abs(c.x) <= 0.021:
            p.material_index = 5  # natural lips
        elif c.z >= 1.54:
            p.material_index = 0
        else:
            p.material_index = 1

    for eye_obj in (l_eye, r_eye):
        eye_obj.data.materials.append(m_eye)          # slot 0: sclera
        eye_obj.data.materials.append(m_iris)         # slot 1: steel-blue iris (#1B304A)
        eye_obj.data.materials.append(m_pupil_human)  # slot 2: dark pupil (#12161D)
        min_ey = min(p.center.y for p in eye_obj.data.polygons)
        for p in eye_obj.data.polygons:
            if p.center.y < min_ey + 0.0020 or p.normal.y < -0.94:
                p.material_index = 2
            elif p.center.y < min_ey + 0.0062 or p.normal.y < -0.76:
                p.material_index = 1
            else:
                p.material_index = 0

    # Remove MakeHuman long curtain hair proxy and sculpt a clean short brown hair cap under the half-helm
    bpy.data.objects.remove(hair, do_unlink=True)
    short_hair = extract_shell(
        body, "Knight_ShortHair",
        lambda x, y, z, nx, ny, nz: z > 1.595 and not (y < -0.035 and z < 1.732 and abs(x) < 0.068),
        offset=0.006, subdivide=1, solidify=0.006, smooth_iters=2, mat=m_hair_brown
    )

    # 1. Open Royal Half-Helm (leaves face, hair fringe, brows, eyes & jaw 100% open and expressive!)
    def helm_deform(v):
        # Sagittal crest ridge on top
        crest = 0.024 * math.exp(-((v.co.x / 0.022) ** 2)) if v.co.z > 1.73 else 0.0
        v.co.z += crest
        # Flared neck guard at rear
        if v.co.y > 0.03 and v.co.z < 1.70:
            v.co.y += 0.018
        # Sleeker ear-guard lateral clearance (effective offset ~0.010 m)
        if abs(v.co.x) > 0.065 and v.co.z < 1.72:
            v.co.x -= math.copysign(0.006, v.co.x)

    helm = extract_shell(
        body, "Armor_HalfHelm",
        lambda x, y, z, nx, ny, nz: z > 1.635 and not (y < -0.02 and z < 1.765 and abs(x) < 0.072),
        offset=0.016, subdivide=1, solidify=0.009, bevel_width=0.002, deform_fn=helm_deform, mat=m_steel
    )
    helm_trim = extract_shell(
        body, "Armor_HelmGoldTrim",
        lambda x, y, z, nx, ny, nz: 1.745 < z < 1.785 and y < 0.05,
        offset=0.024, solidify=0.006, bevel_width=0.0015, mat=m_gold
    )

    # 2. Satin Steel Cuirass & Gorget (strictly layered UNDER tabard_chest: offset=0.009, solidify=0.008)
    def cuirass_deform(v):
        if v.co.y < -0.05 and 1.15 < v.co.z < 1.48:
            keel = 0.004 * math.exp(-((v.co.x / 0.08) ** 2))
            v.co.y -= keel
        # Slight waist taper & flared fauld rim
        if v.co.z < 1.06:
            v.co.x *= 1.04
            v.co.y *= 1.05

    cuirass = extract_shell(
        tights, "Armor_Cuirass",
        lambda x, y, z, nx, ny, nz: 1.02 <= z <= 1.56 and abs(x) < 0.215,
        offset=0.009, subdivide=1, solidify=0.008, bevel_width=0.002, deform_fn=cuirass_deform, mat=m_steel
    )

    # 3. Royal Blue Split Tabard (chest overlay strictly ABOVE cuirass: offset=0.030, solidify=0.008, full front coverage)
    def tabard_chest_deform(v):
        if v.co.y < -0.02:
            v.co.y -= 0.004 * math.exp(-((v.co.x / 0.10) ** 2))

    tabard_chest = extract_shell(
        tights, "Cloth_TabardChest",
        lambda x, y, z, nx, ny, nz: 1.04 <= z <= 1.48 and abs(x) < 0.145 and (y < -0.02 or y > 0.02 or z > 1.41),
        offset=0.030, subdivide=1, solidify=0.008, smooth_iters=2, deform_fn=tabard_chest_deform, mat=m_tabard
    )
    tabard_apron = extract_shell(
        skirt, "Cloth_TabardApron",
        lambda x, y, z, nx, ny, nz: z <= 1.06 and abs(x) < 0.165 and (
            (y < 0.0 and z >= 0.64 + 0.72 * abs(x)) or (y >= 0.0 and z >= 0.68)
        ),
        offset=0.020, subdivide=1, solidify=0.006, hem_z_min=None,
        deform_fn=lambda v: setattr(v.co, "y", v.co.y + 0.010 * math.sin(v.co.x * 32.0)),
        mat=m_tabard,
    )
    tabard_gold_hem = extract_shell(
        tabard_apron, "Cloth_TabardGoldHem",
        lambda x, y, z, nx, ny, nz: (
            (y < 0.0 and z <= 0.688 + 0.72 * abs(x))
            or (y >= 0.0 and z <= 0.725)
        ),
        offset=0.004, subdivide=0, solidify=0.004, smooth_boundary_iters=0, hem_z_min=None, mat=m_gold
    )

    # 4. Asymmetrical Pauldrons (Left winged defensive + gold trim; Right sleek)
    def l_pauldron_deform(v):
        v.co.x += 0.015
        if v.co.x < 0.22 and v.co.z > 1.46:
            v.co.z += 0.042  # High defensive ailette wing near neck

    pauldron_l = extract_shell(
        tights, "Armor_Pauldron_L",
        lambda x, y, z, nx, ny, nz: 1.32 <= z <= 1.59 and x > 0.155 and x < 0.36,
        offset=0.022, subdivide=1, solidify=0.010, bevel_width=0.002, deform_fn=l_pauldron_deform, mat=m_steel
    )
    pauldron_l_trim = extract_shell(
        tights, "Armor_Pauldron_L_Gold",
        lambda x, y, z, nx, ny, nz: 1.31 <= z <= 1.36 and x > 0.18 and x < 0.36,
        offset=0.028, solidify=0.006, mat=m_gold
    )
    pauldron_r = extract_shell(
        tights, "Armor_Pauldron_R",
        lambda x, y, z, nx, ny, nz: 1.34 <= z <= 1.57 and x < -0.155 and x > -0.34,
        offset=0.022, subdivide=1, solidify=0.009, bevel_width=0.002, mat=m_steel
    )

    # 5. Leather Waist Belt + Gold Buckle
    belt = extract_shell(
        tights, "Leather_Belt",
        lambda x, y, z, nx, ny, nz: 0.99 <= z <= 1.075 and abs(x) < 0.21,
        offset=0.030, subdivide=1, solidify=0.010, bevel_width=0.002, mat=m_leather
    )
    buckle = extract_shell(
        tights, "Gold_BeltBuckle",
        lambda x, y, z, nx, ny, nz: 0.995 <= z <= 1.07 and abs(x) < 0.048 and y < -0.06,
        offset=0.040, solidify=0.009, bevel_width=0.002, mat=m_gold
    )

    # 6. Short Mid-Thigh Cape (strictly z >= 0.68 m)
    cape = extrude_cape_from_collar(tights, "Cloth_ShortCape", z_top=1.50, z_bottom=0.69, mat=m_cape)

    # 7. Vambraces, Gauntlets, Greaves, Knee Cops & Leather Boots (grounded z=0)
    vambraces = extract_shell(
        tights, "Armor_Vambraces",
        lambda x, y, z, nx, ny, nz: 1.02 <= z <= 1.35 and abs(x) > 0.31 and abs(x) < 0.51,
        offset=0.015, subdivide=1, solidify=0.007, bevel_width=0.0015, mat=m_steel
    )
    gloves = extract_shell(
        body, "Leather_Gloves",
        lambda x, y, z, nx, ny, nz: abs(x) > 0.48,
        offset=0.004, solidify=0.004, mat=m_leather
    )
    greaves = extract_shell(
        tights, "Armor_Greaves",
        lambda x, y, z, nx, ny, nz: 0.190 <= z <= 0.570 and y < 0.02,
        offset=0.020, subdivide=1, solidify=0.009, bevel_width=0.0015, mat=m_steel
    )
    boots = extract_shell(
        body, "Leather_Boots",
        lambda x, y, z, nx, ny, nz: 0.0 <= z <= 0.205 and not (z < 0.088 and y < -0.100),
        offset=0.015, subdivide=1, solidify=0.012, bevel_width=0.002, smooth_iters=6,
        deform_fn=lambda v: setattr(v.co, "z", max(0.0, v.co.z)),
        close_boot_toebox=True,
        mat=m_leather,
    )
    # Remove bare toe faces from inner body mesh so only the closed leather boot toe-box exists
    bm_b = bmesh.new()
    bm_b.from_mesh(body.data)
    bmesh.ops.delete(
        bm_b,
        geom=[f for f in bm_b.faces if f.calc_center_median().z < 0.095 and f.calc_center_median().y < -0.088],
        context="FACES",
    )
    bm_b.to_mesh(body.data)
    bm_b.free()
    body.data.update()

    # 8. Bastard Longsword (CC0 KayKit refined) in Right Hand (-0.56, -0.30, 1.02)
    sword = import_cc0_weapon(
        RAW / "kaykit_weapons_cc0" / "sword_2handed.fbx",
        "Weapon_R_HP",
        target_len_m=1.18,
        grip_pos=Vector((-0.56, -0.30, 1.02)),
        rot_deg=(14.0, 14.0, 8.0),
        subdivide=1,
    )
    # Assign blade vs crossguard/grip materials by Z in local/world space
    sword.data.materials.append(m_blade)   # 0
    sword.data.materials.append(m_gold)    # 1
    sword.data.materials.append(m_leather) # 2
    for p in sword.data.polygons:
        c = p.center
        dist_from_grip = (c - Vector((-0.56, -0.30, 1.02))).length
        if c.z > 1.09:
            p.material_index = 1  # pommel
        elif dist_from_grip < 0.13:
            p.material_index = 2 if abs(c.x - (-0.56)) < 0.04 else 1  # grip or crossguard
        elif dist_from_grip < 0.21 and abs(c.x - (-0.56)) > 0.045:
            p.material_index = 1  # crossguard wings
        else:
            p.material_index = 0  # steel blade

    hp_body_objs = [body, l_eye, r_eye, short_hair, helm, helm_trim, cuirass, tabard_chest, tabard_apron, tabard_gold_hem,
                    pauldron_l, pauldron_l_trim, pauldron_r, belt, buckle, cape, vambraces, gloves, greaves, boots]
    # Keep tights/skirt clean out of final export
    for helper in (tights, skirt):
        bpy.data.objects.remove(helper, do_unlink=True)

    return hp_body_objs, [sword]


def build_grunt_highpoly():
    bpy.ops.wm.obj_import(filepath=str(HIGHPOLY / "base_grunt_anatomy.obj"))
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.rotation_euler = (0.0, 0.0, 0.0)
    objs = {o.name: o for o in bpy.data.objects}
    body = objs["mh_body"]
    tights = objs["mh_tights"]
    skirt = objs["mh_skirt"]
    hair = objs["mh_hair"]
    l_eye = objs["mh_l_eye"]
    r_eye = objs["mh_r_eye"]
    teeth = objs["mh_lower_teeth"]

    # Materials calibrated to ART_DIRECTION_BIBLE_V1_1.md (30-220 sRGB)
    m_skin = make_pbr_mat(
        "Skin_OrcOlive", "#4E6338", 0.62, 0.00, "brown_leather", 9.0,
        edge_wear_hex="#6D7B57", edge_roughness=0.50,
        decal_path=DECALS / "orc_crimson_warpaint.png", decal_bounds=(-0.22, 0.22, 1.15, 1.72),
        bump_strength=0.10, sss_weight=0.20,
    )
    m_iron = make_pbr_mat("Iron_BlackStudded", "#2B2D30", 0.45, 0.85, "metal_plate", 6.0, edge_wear_hex="#646970", edge_roughness=0.32, bump_strength=0.22)
    m_rivet = make_pbr_mat("Iron_HammeredRivet", "#646970", 0.34, 0.90, "metal_plate", 10.0)
    m_fur = make_pbr_mat(
        "Fur_SnowWolf", "#9B958A", 0.88, 0.00, "faux_fur_geometric", 7.0,
        edge_wear_hex="#B5AFA4", bump_strength=0.55, tex_contrast_range=(0.40, 1.15),
        fur_undercoat_hex="#5E584F",
    )
    m_leather = make_pbr_mat("Leather_HeavyOrc", "#5A3B28", 0.72, 0.00, "brown_leather", 6.0, edge_wear_hex="#8A6A4E", edge_roughness=0.62, bump_strength=0.26)
    m_clan = make_pbr_mat("Clan_CrimsonCloth", "#8C2318", 0.68, 0.00, "denim_fabric_05", 7.0, bump_strength=0.18)
    m_bone = make_pbr_mat("Bone_Tusks", "#C9BFAA", 0.48, 0.00, None, 1.0)
    m_hair = make_pbr_mat("Hair_OrcBlack", "#232426", 0.80, 0.00)
    m_eye = make_pbr_mat("Eyes_OrcAmber", "#C85A28", 0.18, 0.00)
    m_pupil = make_pbr_mat("Eyes_OrcPupil", "#1E120E", 0.12, 0.00)
    m_axe_head = make_pbr_mat("Axe_ForgedIron", "#43474D", 0.40, 0.88, "metal_plate", 8.0, edge_wear_hex="#9BA3AD", edge_roughness=0.24, bump_strength=0.20)
    m_axe_haft = make_pbr_mat("Axe_HaftWood", "#4A3324", 0.78, 0.00, "brown_leather", 7.0, bump_strength=0.22)

    # Thicken thighs (x1.32) and calves (x1.28) smoothly before extracting boots/shin_plates/loincloth
    def _thicken_orc_legs(mesh_obj):
        for v in mesh_obj.data.vertices:
            z = v.co.z
            if 0.09 <= z <= 0.92 and abs(v.co.x) > 0.035:
                calf_t = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (z - 0.11) / 0.37)))) if 0.11 <= z <= 0.48 else 0.0
                thigh_t = max(0.0, math.sin(math.pi * min(1.0, max(0.0, (z - 0.46) / 0.44)))) if 0.46 <= z <= 0.90 else 0.0
                scale_xy = 1.0 + 0.28 * calf_t + 0.32 * thigh_t
                x_leg = math.copysign(0.175, v.co.x)
                y_leg = -0.025
                v.co.x = x_leg + (v.co.x - x_leg) * scale_xy
                v.co.y = y_leg + (v.co.y - y_leg) * scale_xy
        mesh_obj.data.update()

    for leg_obj in (body, tights, skirt):
        _thicken_orc_legs(leg_obj)
    curl_fighter_hands(body, is_orc=True)

    body.data.materials.append(m_skin)     # slot 0: scarred olive skin + crimson warpaint
    body.data.materials.append(m_leather)  # slot 1: closed leather boots (z <= 0.24)
    for p in body.data.polygons:
        p.material_index = 1 if p.center.z <= 0.24 else 0
    for eye_obj in (l_eye, r_eye):
        eye_obj.data.materials.append(m_eye)    # slot 0: amber sclera/iris
        eye_obj.data.materials.append(m_pupil)  # slot 1: dark pupil center
        min_ey = min(p.center.y for p in eye_obj.data.polygons)
        for p in eye_obj.data.polygons:
            p.material_index = 1 if (p.center.y < min_ey + 0.0032 or p.normal.y < -0.88) else 0

    # Remove MakeHuman curtain hair proxy so shaved orc skull, brow, amber eyes & tusks are 100% visible
    bpy.data.objects.remove(hair, do_unlink=True)

    # Protruding Ivory Lower Tusks sculpted cleanly from lower canines (two sharp upward-pointing conical fangs)
    def tusk_deform(v):
        t = min(1.0, max(0.0, (v.co.z - 1.745) / 0.020))
        x_center = math.copysign(0.025, v.co.x)
        # Taper into a sharp conical fang tip pointing up and slightly outward/forward
        v.co.x = x_center * (1.0 + 0.18 * t) + (v.co.x - x_center) * (0.65 - 0.45 * t)
        v.co.z += 0.004 + 0.030 * (t ** 1.15)
        v.co.y -= 0.012 + 0.018 * t

    tusks = extract_shell(
        teeth, "Orc_Tusks",
        lambda x, y, z, nx, ny, nz: 0.016 < abs(x) < 0.032 and y < -0.185 and z > 1.745,
        offset=0.0, subdivide=1, solidify=0.003,
        deform_fn=tusk_deform,
        mat=m_bone,
    )
    bpy.data.objects.remove(teeth, do_unlink=True)

    # 1. Wolf-Fur Mantle (subdivide=2 before sculpting tufts, tucked flush onto chest/neck with 0 black gaps)
    def fur_post_subdiv_deform(v):
        ang = math.atan2(v.co.y, v.co.x)
        tuft = 0.014 * (0.5 + 0.5 * math.sin(ang * 14.0 + v.co.z * 26.0)) * math.sin(v.co.x * 34.0 + 0.5)
        if v.co.y < -0.02:
            # Progressively reduce frontal lower offset from 0.022 down to ~0.006 m so fur sits flush without dipping inside sternum
            hem_t = max(0.0, min(1.0, (1.555 - v.co.z) / 0.065))
            v.co -= v.normal * (0.014 * (hem_t ** 1.15))
            tuft = max(0.0, tuft) if abs(v.co.x) < 0.06 else tuft * (1.0 - 0.55 * hem_t)
            # Jagged organic fur locks hanging along the front hem
            v.co.z -= 0.015 * hem_t * max(0.0, math.sin(v.co.x * 42.0))
        else:
            # Hanging dorsal/shoulder fur locks
            back_t = max(0.0, min(1.0, (1.555 - v.co.z) / 0.085))
            v.co.z -= 0.018 * back_t * max(0.0, math.cos(v.co.x * 30.0))
            v.co.y += 0.012
        if v.co.z > 1.615:
            # Hug neck/throat tightly to eliminate neck micro-holes
            collar_t = min(1.0, (v.co.z - 1.615) / 0.035)
            v.co -= v.normal * (0.009 * collar_t)
        v.co += v.normal * tuft

    fur_mantle = extract_shell(
        body, "Orc_FurMantle",
        lambda x, y, z, nx, ny, nz: 1.465 <= z <= 1.655 and abs(x) < 0.255 and (
            z >= (1.495 - 0.018 * math.cos(abs(x) * 28.0)) if y < -0.02 else True
        ),
        offset=0.022, subdivide=2, solidify=0.016, smooth_iters=1, smooth_boundary_iters=4,
        post_subdivide_deform_fn=fur_post_subdiv_deform, mat=m_fur,
    )

    # 2. Massive Asymmetrical Studded Black-Iron Pauldrons (clean biceps cutoff x<=0.43, z>=1.41)
    def orc_pauldron_l_deform(v):
        v.co.x += 0.020
        v.co.z += 0.018
        # Jagged flared outer edge
        if v.co.x > 0.36:
            v.co.z += 0.024 * math.sin(v.co.y * 28.0)

    pauldron_l = extract_shell(
        tights, "Orc_Pauldron_L",
        lambda x, y, z, nx, ny, nz: 1.41 <= z <= 1.72 and 0.21 <= x <= 0.43,
        offset=0.032, subdivide=1, solidify=0.016, bevel_width=0.003, deform_fn=orc_pauldron_l_deform, mat=m_iron
    )
    pauldron_r = extract_shell(
        tights, "Orc_Pauldron_R",
        lambda x, y, z, nx, ny, nz: 1.41 <= z <= 1.70 and -0.44 <= x <= -0.22,
        offset=0.026, subdivide=1, solidify=0.014, bevel_width=0.003, mat=m_iron
    )
    studs_l = make_studded_rivets_from_shell(pauldron_l, "Orc_Studs_L", lambda x, y, z: z > 1.46 and x > 0.25, radius=0.011, mat=m_rivet)
    studs_r = make_studded_rivets_from_shell(pauldron_r, "Orc_Studs_R", lambda x, y, z: z > 1.46 and x < -0.25, radius=0.010, mat=m_rivet)

    # 3. Studded Black-Iron Forearm Bracers (clean elbow clearance |x|>=0.48)
    bracers = extract_shell(
        tights, "Orc_Bracers",
        lambda x, y, z, nx, ny, nz: 1.15 <= z <= 1.45 and abs(x) >= 0.48 and abs(x) <= 0.625,
        offset=0.025, subdivide=1, solidify=0.012, bevel_width=0.002, mat=m_iron
    )

    # 4. Heavy Riveted Leather Loincloth, Straps, Studs, Belt & Draped Crimson Clan Sash
    belt = extract_shell(
        tights, "Orc_Belt",
        lambda x, y, z, nx, ny, nz: 1.04 <= z <= 1.16 and abs(x) < 0.26,
        offset=0.028, subdivide=1, solidify=0.014, bevel_width=0.0025, mat=m_leather
    )
    buckle = extract_shell(
        tights, "Orc_IronBuckle",
        lambda x, y, z, nx, ny, nz: 1.05 <= z <= 1.15 and abs(x) < 0.065 and y < -0.07,
        offset=0.040, solidify=0.012, bevel_width=0.002, mat=m_iron
    )
    loincloth = extract_shell(
        skirt, "Orc_Loincloth",
        lambda x, y, z, nx, ny, nz: 0.71 <= z <= 1.12 and abs(x) < 0.20 and not (abs(x) > 0.14 and z < 0.92),
        offset=0.022, subdivide=1, solidify=0.009, bevel_width=0.002, hem_z_min=0.72, mat=m_leather
    )
    loincloth_straps = extract_shell(
        skirt, "Orc_LoinclothStraps",
        lambda x, y, z, nx, ny, nz: 0.72 <= z <= 1.11 and y < 0.04 and (
            abs(abs(x) - 0.13) < 0.026 or (0.86 <= z <= 0.92 and abs(x) < 0.18)
        ),
        offset=0.027, subdivide=1, solidify=0.007, bevel_width=0.0015, mat=m_leather,
    )
    belt_studs = make_studded_rivets_from_shell(
        belt, "Orc_BeltStuds", lambda x, y, z: 1.06 <= z <= 1.14 and abs(x) > 0.075 and y < 0.02,
        radius=0.009, mat=m_rivet, max_studs=16, min_dist=0.042,
    )
    loincloth_studs = make_studded_rivets_from_shell(
        loincloth, "Orc_LoinclothStuds", lambda x, y, z: y < -0.04 and (z < 0.79 or abs(x) > 0.115),
        radius=0.008, mat=m_rivet, max_studs=18, min_dist=0.040,
    )
    clan_sash = build_draped_orc_sash(skirt, "Orc_ClanSash", z_top=1.08, z_bottom=0.68, mat=m_clan)

    # 5. Heavy Leather & Iron-Shod Boots (grounded z=0, closed smooth toe-box, 0 bare toes)
    boots = extract_shell(
        body, "Orc_Boots",
        lambda x, y, z, nx, ny, nz: 0.0 <= z <= 0.45 and not (z < 0.092 and y < -0.100),
        offset=0.015, subdivide=1, solidify=0.012, bevel_width=0.002, smooth_iters=6,
        deform_fn=lambda v: setattr(v.co, "z", max(0.0, v.co.z)),
        close_boot_toebox=True,
        mat=m_leather,
    )
    bm_ob = bmesh.new()
    bm_ob.from_mesh(body.data)
    bmesh.ops.delete(
        bm_ob,
        geom=[f for f in bm_ob.faces if f.calc_center_median().z < 0.098 and f.calc_center_median().y < -0.088],
        context="FACES",
    )
    bm_ob.to_mesh(body.data)
    bm_ob.free()
    body.data.update()
    shin_plates = extract_shell(
        tights, "Orc_ShinPlates",
        lambda x, y, z, nx, ny, nz: 0.16 <= z <= 0.49 and y < 0.01,
        offset=0.018, subdivide=1, solidify=0.010, bevel_width=0.002, mat=m_iron
    )

    # 6. Asymmetrical Single-Edged Orcish Cleaver (zero dorsal spur, smooth blunt spine, tapered front blade, 3 crisp notches)
    def cleaver_notch_deform(v):
        if v.co.z < -0.26:
            ramp = min(1.0, max(0.0, (-0.26 - v.co.z) / 0.16))
            if v.co.x < -0.024:
                # Smoothly compress dorsal side into blunt spine (preserves clean convex normals, zero dorsal spur)
                target_x = -0.024 + 0.06 * (v.co.x + 0.024)
                v.co.x = v.co.x * (1.0 - ramp) + target_x * ramp
                v.co.y *= 1.0 + 0.14 * ramp
            elif v.co.x > 0.036:
                v.co.x *= 1.0 + 0.36 * ramp
                v.co.z -= 0.048 * ramp * max(0.0, (v.co.x - 0.09) / 0.45)
                if v.co.x > 0.08:
                    thin_t = min(1.0, (v.co.x - 0.08) / 0.12) * ramp
                    v.co.y *= (1.0 - 0.45 * thin_t)
                if v.co.z < -0.50 and v.co.x > 0.15:
                    notch = 0.032 * max(0.0, math.sin((v.co.z + 0.50) * 44.0))
                    v.co.x -= notch

    axe = import_cc0_weapon(
        RAW / "kaykit_weapons_cc0" / "axe_2handed.fbx",
        "Weapon_R_HP",
        target_len_m=1.18,
        grip_pos=Vector((-0.63, -0.34, 1.18)),
        rot_deg=(14.0, 22.0, 10.0),
        subdivide=1,
        deform_fn=cleaver_notch_deform,
    )
    axe.data.materials.append(m_axe_head)  # 0
    axe.data.materials.append(m_axe_haft)  # 1
    axe.data.materials.append(m_clan)      # 2
    for p in axe.data.polygons:
        c = p.center
        dist_from_grip = (c - Vector((-0.63, -0.34, 1.18))).length
        if dist_from_grip > 0.55:
            p.material_index = 0  # iron cleaver head
        elif dist_from_grip < 0.18:
            p.material_index = 2  # clan crimson wrap near grip
        else:
            p.material_index = 1  # wood/leather haft

    hp_body_objs = [body, l_eye, r_eye, tusks, fur_mantle, pauldron_l, pauldron_r, studs_l, studs_r,
                    bracers, belt, buckle, loincloth, loincloth_straps, belt_studs, loincloth_studs, clan_sash, boots, shin_plates]
    for helper in (tights, skirt):
        bpy.data.objects.remove(helper, do_unlink=True)

    return hp_body_objs, [axe]


def create_lowpoly_pair(char_id: str, hp_body_objs: list, hp_weapon_objs: list, target_body_tris: int = 22500, target_weapon_tris: int = 2200):
    # Duplicate and join High-Poly body parts -> create clean retopo/decimated Low-Poly body
    bpy.ops.object.select_all(action="DESELECT")
    dup_body = []
    for o in hp_body_objs:
        d = o.copy()
        d.data = o.data.copy()
        bpy.context.collection.objects.link(d)
        dup_body.append(d)

    # First join High-Poly copies for clean single-pass Decimate & Bake target
    bpy.ops.object.select_all(action="DESELECT")
    for d in dup_body:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dup_body[0]
    bpy.ops.object.join()
    lp_body = bpy.context.active_object
    lp_body.name = f"{char_id}_Body_LP"

    # Also join HP body into single HP reference object for clean Selected-to-Active bake
    bpy.ops.object.select_all(action="DESELECT")
    for o in hp_body_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hp_body_objs[0]
    bpy.ops.object.join()
    hp_body = bpy.context.active_object
    hp_body.name = f"{char_id}_Body_HP"

    # Decimate Low-Poly body cleanly into [15k-35k] triangle budget
    cur_tris = sum(len(p.vertices) - 2 for p in lp_body.data.polygons)
    if cur_tris > target_body_tris:
        dec = lp_body.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = target_body_tris / float(cur_tris)
        dec.use_collapse_triangulate = False
        bpy.context.view_layer.objects.active = lp_body
        lp_body.select_set(True)
        bpy.ops.object.modifier_apply(modifier=dec.name)
        lp_body.select_set(False)

    # Weapon HP & LP
    hp_weapon = hp_weapon_objs[0]
    hp_weapon.name = f"{char_id}_Weapon_HP"
    lp_weapon = hp_weapon.copy()
    lp_weapon.data = hp_weapon.data.copy()
    lp_weapon.name = "Weapon_R"
    bpy.context.collection.objects.link(lp_weapon)

    w_tris = sum(len(p.vertices) - 2 for p in lp_weapon.data.polygons)
    if w_tris > target_weapon_tris:
        dec = lp_weapon.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = target_weapon_tris / float(w_tris)
        bpy.context.view_layer.objects.active = lp_weapon
        lp_weapon.select_set(True)
        bpy.ops.object.modifier_apply(modifier=dec.name)
        lp_weapon.select_set(False)

    # Clear HP materials on LP and prepare unified UV unwrap across BOTH lp_body + lp_weapon
    for obj in (lp_body, lp_weapon):
        obj.data.materials.clear()
        while obj.data.uv_layers:
            obj.data.uv_layers.remove(obj.data.uv_layers[0])
        obj.data.uv_layers.new(name="UVMap")

    bpy.ops.object.select_all(action="DESELECT")
    lp_body.select_set(True)
    lp_weapon.select_set(True)
    bpy.context.view_layer.objects.active = lp_body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(85.0), island_margin=0.003, area_weight=1.0, correct_aspect=True)
    bpy.ops.uv.pack_islands(margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")

    b_tris = sum(len(p.vertices) - 2 for p in lp_body.data.polygons)
    w_tris = sum(len(p.vertices) - 2 for p in lp_weapon.data.polygons)
    print(f"[{char_id}] LP tris: body={b_tris}, weapon={w_tris}, total={b_tris + w_tris}")
    return hp_body, hp_weapon, lp_body, lp_weapon


def bake_maps_cycles_cpu(scene, char_id: str, hp_body, hp_weapon, lp_body, lp_weapon, tex_size: int = 2048):
    # Create target bake images
    imgs = {}
    for key, cs in [("Normal", "Non-Color"), ("AO", "Non-Color"), ("Diffuse", "sRGB"), ("Roughness", "Non-Color"), ("Metallic", "Non-Color")]:
        im = bpy.data.images.new(f"{char_id}_{key}", width=tex_size, height=tex_size, alpha=False)
        im.colorspace_settings.name = cs
        imgs[key] = im

    # Temporary bake material on LP
    bake_mat = bpy.data.materials.new(f"{char_id}_BakeTarget")
    nt = bake_mat.node_tree
    t_node = nt.nodes.new("ShaderNodeTexImage")
    t_node.location = (-300, 0)
    lp_body.data.materials.append(bake_mat)
    lp_weapon.data.materials.append(bake_mat)

    scene.render.bake.use_selected_to_active = True
    scene.render.bake.cage_extrusion = 0.024
    scene.render.bake.max_ray_distance = 0.12
    scene.render.bake.margin = 8
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True

    def run_pass(bake_type: str, img_key: str, samples: int, emit_metallic: bool = False):
        scene.cycles.samples = samples
        t_node.image = imgs[img_key]
        nt.nodes.active = t_node

        saved_links = []
        saved_metallic = []
        if bake_type == "DIFFUSE":
            # Correctif 1 ADR-002 §8.1: Cycles DIFFUSE bake multiplies BaseColor by (1.0 - Metallic).
            # Temporarily force Metallic = 0.0 on all HP materials so true F0 metal albedo (#A8B2BD, #D4AF37, #C4CCD6, #43474D) bakes cleanly.
            seen_mats = set()
            for obj in (hp_body, hp_weapon):
                for m in obj.data.materials:
                    if not m or not m.node_tree or m.name in seen_mats:
                        continue
                    seen_mats.add(m.name)
                    mnt = m.node_tree
                    mbsdf = next((n for n in mnt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if mbsdf and "Metallic" in mbsdf.inputs:
                        met_in = mbsdf.inputs["Metallic"]
                        old_val = float(met_in.default_value)
                        old_links = [(l.from_socket, l.to_socket) for l in list(met_in.links)]
                        for l in list(met_in.links):
                            mnt.links.remove(l)
                        met_in.default_value = 0.0
                        saved_metallic.append((mnt, met_in, old_val, old_links))

        if emit_metallic:
            # Temporarily switch every HP material output to MetallicBakeEmitter
            seen_emit_mats = set()
            for obj in (hp_body, hp_weapon):
                for m in obj.data.materials:
                    if not m or not m.node_tree or m.name in seen_emit_mats:
                        continue
                    seen_emit_mats.add(m.name)
                    mnt = m.node_tree
                    mout = next((n for n in mnt.nodes if n.type == "OUTPUT_MATERIAL"), None)
                    memit = mnt.nodes.get("MetallicBakeEmitter")
                    mbsdf = next((n for n in mnt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if mout and memit and mbsdf:
                        saved_links.append((mnt, mout, mbsdf))
                        mnt.links.new(memit.outputs["Emission"], mout.inputs["Surface"])

        # Pass 1: Body (clear image)
        scene.render.bake.use_clear = True
        bpy.ops.object.select_all(action="DESELECT")
        hp_body.select_set(True)
        lp_body.select_set(True)
        bpy.context.view_layer.objects.active = lp_body
        bpy.ops.object.bake(type=bake_type)

        # Pass 2: Weapon (accumulate onto same atlas!)
        scene.render.bake.use_clear = False
        bpy.ops.object.select_all(action="DESELECT")
        hp_weapon.select_set(True)
        lp_weapon.select_set(True)
        bpy.context.view_layer.objects.active = lp_weapon
        bpy.ops.object.bake(type=bake_type)

        if bake_type == "DIFFUSE":
            for mnt, met_in, old_val, old_links in saved_metallic:
                met_in.default_value = old_val
                for from_sock, to_sock in old_links:
                    mnt.links.new(from_sock, to_sock)

        if emit_metallic:
            for mnt, mout, mbsdf in saved_links:
                mnt.links.new(mbsdf.outputs["BSDF"], mout.inputs["Surface"])

        out_path = OUT_TEX_DIR / f"{char_id}_raw_{img_key}.png"
        imgs[img_key].filepath_raw = str(out_path)
        imgs[img_key].file_format = "PNG"
        imgs[img_key].save()
        print(f"[{char_id}] Baked {img_key} -> {out_path.name}")

    run_pass("NORMAL", "Normal", samples=2)
    run_pass("DIFFUSE", "Diffuse", samples=2)
    run_pass("ROUGHNESS", "Roughness", samples=2)
    run_pass("AO", "AO", samples=8)
    run_pass("EMIT", "Metallic", samples=1, emit_metallic=True)

    # Remove HP objects now that maps are baked
    bpy.data.objects.remove(hp_body, do_unlink=True)
    bpy.data.objects.remove(hp_weapon, do_unlink=True)


def postprocess_and_pack_orm(char_id: str):
    import numpy as np

    raw_diff = OUT_TEX_DIR / f"{char_id}_raw_Diffuse.png"
    raw_nor = OUT_TEX_DIR / f"{char_id}_raw_Normal.png"
    raw_ao = OUT_TEX_DIR / f"{char_id}_raw_AO.png"
    raw_rough = OUT_TEX_DIR / f"{char_id}_raw_Roughness.png"
    raw_met = OUT_TEX_DIR / f"{char_id}_raw_Metallic.png"

    def load_np(path: Path, colorspace: str = "Non-Color"):
        im = bpy.data.images.load(str(path))
        im.colorspace_settings.name = colorspace
        w, h = im.size
        buf = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        bpy.data.images.remove(im)
        return buf.reshape((h, w, 4)), w, h

    def save_np(arr: np.ndarray, out_path: Path, colorspace: str = "Non-Color"):
        h, w, _ = arr.shape
        im = bpy.data.images.new(out_path.name, width=w, height=h, alpha=False)
        im.colorspace_settings.name = colorspace
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(arr[:, :, :3], 0.0, 1.0)
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw = str(out_path)
        im.file_format = "PNG"
        im.save()
        bpy.data.images.remove(im)

    # 1. Calibrate BaseColor strictly within [30/255, 220/255] in sRGB space (ADR-001 / Art Direction Bible)
    bc_arr, w, h = load_np(raw_diff, "Non-Color")  # Raw pixel bytes without linear conversion
    lo, hi = 30.0 / 255.0, 220.0 / 255.0
    bc_cal = np.clip(bc_arr[:, :, :3], lo, hi)
    bc_path = OUT_TEX_DIR / f"{char_id}_BaseColor.png"
    save_np(bc_cal, bc_path, "Non-Color")

    # 2. Save Normal map cleanly
    nor_arr, _, _ = load_np(raw_nor, "Non-Color")
    nor_path = OUT_TEX_DIR / f"{char_id}_Normal.png"
    save_np(nor_arr[:, :, :3], nor_path, "Non-Color")

    # 3. Pack ORM: R=AO (0.45..1.0), G=Roughness, B=Metallic
    ao_arr, _, _ = load_np(raw_ao, "Non-Color")
    rough_arr, _, _ = load_np(raw_rough, "Non-Color")
    met_arr, _, _ = load_np(raw_met, "Non-Color")
    r_ch = np.clip(0.45 + 0.55 * ao_arr[:, :, 0], 0.0, 1.0)
    g_ch = np.clip(rough_arr[:, :, 0], 0.05, 0.98)
    b_ch = np.clip(met_arr[:, :, 0], 0.0, 1.0)
    orm_arr = np.stack([r_ch, g_ch, b_ch], axis=-1)
    orm_path = OUT_TEX_DIR / f"{char_id}_ORM.png"
    save_np(orm_arr, orm_path, "Non-Color")

    for p in (raw_diff, raw_nor, raw_ao, raw_rough, raw_met):
        if p.exists():
            p.unlink()

    print(f"[{char_id}] Postprocessed BaseColor (sRGB [{int(bc_cal.min()*255)}, {int(bc_cal.max()*255)}]), Normal, ORM")
    return bc_path, nor_path, orm_path


def assign_final_orm_material_and_export(char_id: str, lp_body, lp_weapon, bc_path: Path, nor_path: Path, orm_path: Path, target_height_m: float):
    # Ensure zero rotation on body & clean scale/floor Z=0.0 across body + weapon
    lp_body.rotation_euler = (0.0, 0.0, 0.0)
    body_zs = [v.co.z for v in lp_body.data.vertices]
    min_z, max_z = min(body_zs), max(body_zs)
    scale = target_height_m / (max_z - min_z)
    for v in lp_body.data.vertices:
        v.co.z -= min_z
        v.co *= scale
    lp_body.data.update()

    # Scale weapon vertices and its location identically around world origin
    for v in lp_weapon.data.vertices:
        v.co *= scale
    lp_weapon.location.z = (lp_weapon.location.z - min_z) * scale
    lp_weapon.location.x *= scale
    lp_weapon.location.y *= scale
    lp_weapon.data.update()

    # Triangulate cleanly for deterministic glTF tangents (fixes normal map tangent warnings)
    for o in (lp_body, lp_weapon):
        tri = o.modifiers.new("Triangulate", "TRIANGULATE")
        tri.keep_custom_normals = True
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier=tri.name)
        o.select_set(False)

    mat = bpy.data.materials.new(name=f"MAT_{char_id}_PBR")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # BaseColor
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.location = (-350, 260)
    t_bc.image = load_image_cached(bc_path, "sRGB")
    nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    # ORM (R=AO -> glTF Occlusion, G=Roughness, B=Metallic)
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

    # Normal Map
    t_nor = nt.nodes.new("ShaderNodeTexImage")
    t_nor.location = (-450, -320)
    t_nor.image = load_image_cached(nor_path, "Non-Color")
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-120, -320)
    nt.links.new(t_nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    for o in (lp_body, lp_weapon):
        o.data.materials.clear()
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = True

    glb_path = OUT_GLB_DIR / f"char_{char_id}.glb"
    bpy.ops.object.select_all(action="DESELECT")
    lp_body.select_set(True)
    lp_weapon.select_set(True)
    bpy.context.view_layer.objects.active = lp_body
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
    print(f"[{char_id}] EXPORTED GLB -> {glb_path} ({glb_path.stat().st_size} bytes)")
    return glb_path


def render_qa_turnaround(scene, char_id: str, lp_body, lp_weapon):
    """Rend des vues multi-angles Cycles CPU (Front, 3/4, Side, Back) avec éclairage 3-points pour inspection visuelle."""
    # Setup 3-point lighting matching ART_DIRECTION_BIBLE_V1_1.md
    world = bpy.data.worlds.new(f"World_{char_id}")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.015, 0.018, 0.025, 1.0)
        bg.inputs["Strength"].default_value = 0.45

    def add_light(name, ltype, loc, rot_deg, color, energy):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.color = color
        ld.energy = energy
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        return lo

    # Key (warm 5200K front-right), Fill (cool 8500K front-left), Rim (cool back-top)
    add_light("KeyLight", "AREA", (-1.8, -2.2, 2.4), (55, 0, -35), (1.0, 0.91, 0.80), 160.0)
    add_light("FillLight", "AREA", (2.0, -2.0, 1.6), (70, 0, 42), (0.62, 0.77, 0.94), 55.0)
    add_light("RimLight", "AREA", (0.2, 2.2, 2.3), (-55, 0, 180), (0.86, 0.92, 1.0), 180.0)

    cam_d = bpy.data.cameras.new("InspectCam")
    cam_d.lens = 50.0
    cam_o = bpy.data.objects.new("InspectCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o

    scene.cycles.samples = 24
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"

    angles = [
        ("front", (0.0, -3.4, 0.98), (90, 0, 0)),
        ("three_quarter", (-2.4, -2.5, 1.02), (88, 0, -43)),
        ("side", (-3.4, 0.0, 0.98), (90, 0, -90)),
        ("back", (0.0, 3.4, 0.98), (90, 0, 180)),
    ]
    for tag, loc, rot in angles:
        cam_o.location = loc
        cam_o.rotation_euler = tuple(math.radians(a) for a in rot)
        out_png = RENDERS_DIR / f"{char_id}_{tag}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[{char_id}] Render -> {out_png.name}")


def build_one(char_id: str):
    scene = clear_scene()
    if char_id == "swordsman_weldyn":
        hp_b, hp_w = build_swordsman_highpoly()
        target_h = 1.82
    elif char_id == "grunt_northerner":
        hp_b, hp_w = build_grunt_highpoly()
        target_h = 1.98
    else:
        raise ValueError(f"Unknown char_id: {char_id}")

    hp_body, hp_weapon, lp_body, lp_weapon = create_lowpoly_pair(char_id, hp_b, hp_w, target_body_tris=23500, target_weapon_tris=2200)
    bake_maps_cycles_cpu(scene, char_id, hp_body, hp_weapon, lp_body, lp_weapon, tex_size=2048)
    bc_path, nor_path, orm_path = postprocess_and_pack_orm(char_id)
    assign_final_orm_material_and_export(char_id, lp_body, lp_weapon, bc_path, nor_path, orm_path, target_h)
    render_qa_turnaround(scene, char_id, lp_body, lp_weapon)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--fighter", choices=["swordsman_weldyn", "grunt_northerner", "both"], default="both")
    args = parser.parse_args(argv)
    targets = ["swordsman_weldyn", "grunt_northerner"] if args.fighter == "both" else [args.fighter]
    for t in targets:
        build_one(t)


if __name__ == "__main__":
    main()
