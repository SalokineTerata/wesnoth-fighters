"""Blender 5.2 headless builder for stage_weldyn_courtyard.glb.

Constructs the 3-plane FGC Courtyard of the Citadel of Weldyn (ADR-001 / ADR-004)
using pure architectural profile lofts, lathes, sweeps, and explicit bmesh vertices/faces.
Zero procedural primitive calls (Invariant 4).
"""

import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(r"d:\dev\wesnoth-fighters")
TEX_DIR = ROOT / "assets_pipeline" / "textures" / "stage_weldyn_courtyard"
OUT_GLB = ROOT / "assets_pipeline" / "game_ready_glb" / "stage_weldyn_courtyard.glb"


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_gltf_output_group() -> bpy.types.NodeTree:
    grp_name = "glTF Material Output"
    if grp_name in bpy.data.node_groups:
        return bpy.data.node_groups[grp_name]
    ng = bpy.data.node_groups.new(grp_name, "ShaderNodeTree")
    ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return ng


def make_pbr_material(
    name: str,
    tex_prefix: str,
    roughness_fallback: float = 0.85,
    emission_strength: float = 0.0,
    emission_color: tuple = (0.91, 0.48, 0.14, 1.0),
    double_sided: bool = False,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    bsdf.inputs["Roughness"].default_value = roughness_fallback
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-800, 0)

    # BaseColor
    bc_path = TEX_DIR / f"{tex_prefix}_BaseColor.png"
    tex_bc = nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-450, 300)
    tex_bc.image = bpy.data.images.load(str(bc_path), check_existing=True)
    tex_bc.image.colorspace_settings.name = "sRGB"
    links.new(tex_coord.outputs["UV"], tex_bc.inputs["Vector"])
    links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if emission_strength > 0.0:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
        links.new(tex_bc.outputs["Color"], bsdf.inputs["Emission Color"])

    # ORM (R=AO, G=Roughness, B=Metallic)
    orm_path = TEX_DIR / f"{tex_prefix}_ORM.png"
    tex_orm = nodes.new("ShaderNodeTexImage")
    tex_orm.location = (-450, 0)
    tex_orm.image = bpy.data.images.load(str(orm_path), check_existing=True)
    tex_orm.image.colorspace_settings.name = "Non-Color"
    links.new(tex_coord.outputs["UV"], tex_orm.inputs["Vector"])

    sep = nodes.new("ShaderNodeSeparateColor")
    sep.location = (-120, 0)
    sep.mode = "RGB"
    links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
    links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_grp = ensure_gltf_output_group()
    gltf_node = nodes.new("ShaderNodeGroup")
    gltf_node.node_tree = gltf_grp
    gltf_node.location = (250, -320)
    links.new(sep.outputs["Red"], gltf_node.inputs["Occlusion"])

    # Normal Map
    nor_path = TEX_DIR / f"{tex_prefix}_Normal.png"
    tex_nor = nodes.new("ShaderNodeTexImage")
    tex_nor.location = (-450, -320)
    tex_nor.image = bpy.data.images.load(str(nor_path), check_existing=True)
    tex_nor.image.colorspace_settings.name = "Non-Color"
    links.new(tex_coord.outputs["UV"], tex_nor.inputs["Vector"])

    nor_map = nodes.new("ShaderNodeNormalMap")
    nor_map.location = (-120, -320)
    nor_map.inputs["Strength"].default_value = 1.0
    links.new(tex_nor.outputs["Color"], nor_map.inputs["Color"])
    links.new(nor_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_mesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    smooth: bool = False,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_box_section(
    bm: bmesh.types.BMesh,
    uv_layer,
    x0: float, x1: float,
    y0: float, y1: float,
    z0: float, z1: float,
    uv_scale: float = 0.25,
    uv_offset: tuple = (0.0, 0.0),
    uv_v_clamp: tuple | None = None,
    bevel: float = 0.0,
) -> None:
    """Explicit chamfered architectural block via 8 or 16-ring profile vertices."""
    if bevel <= 0.0:
        pts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        vs = [bm.verts.new(p) for p in pts]
        quads = [
            (3, 2, 1, 0),  # bottom
            (4, 5, 6, 7),  # top
            (0, 1, 5, 4),  # front (-Y)
            (1, 2, 6, 5),  # right (+X)
            (2, 3, 7, 6),  # back (+Y)
            (3, 0, 4, 7),  # left (-X)
        ]
        for q in quads:
            f = bm.faces.new([vs[i] for i in q])
            _assign_planar_uv(f, uv_layer, uv_scale, uv_offset, uv_v_clamp)
    else:
        # Build beveled 3-ring prism (bottom inset, mid full, top inset)
        b = min(bevel, (x1 - x0) * 0.25, (y1 - y0) * 0.25, (z1 - z0) * 0.25)
        rings = [
            [(x0 + b, y0 + b, z0), (x1 - b, y0 + b, z0), (x1 - b, y1 - b, z0), (x0 + b, y1 - b, z0)],
            [(x0, y0, z0 + b), (x1, y0, z0 + b), (x1, y1, z0 + b), (x0, y1, z0 + b)],
            [(x0, y0, z1 - b), (x1, y0, z1 - b), (x1, y1, z1 - b), (x0, y1, z1 - b)],
            [(x0 + b, y0 + b, z1), (x1 - b, y0 + b, z1), (x1 - b, y1 - b, z1), (x0 + b, y1 - b, z1)],
        ]
        v_rings = [[bm.verts.new(p) for p in r] for r in rings]
        f_bot = bm.faces.new(list(reversed(v_rings[0])))
        _assign_planar_uv(f_bot, uv_layer, uv_scale, uv_offset, uv_v_clamp)
        f_top = bm.faces.new(v_rings[-1])
        _assign_planar_uv(f_top, uv_layer, uv_scale, uv_offset, uv_v_clamp)
        for r_idx in range(len(v_rings) - 1):
            r0 = v_rings[r_idx]
            r1 = v_rings[r_idx + 1]
            for i in range(4):
                ni = (i + 1) % 4
                f = bm.faces.new([r0[i], r0[ni], r1[ni], r1[i]])
                _assign_planar_uv(f, uv_layer, uv_scale, uv_offset, uv_v_clamp)


def _assign_planar_uv(face, uv_layer, uv_scale: float, uv_offset: tuple, uv_v_clamp: tuple | None) -> None:
    face.normal_update()
    n = face.normal
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    for loop in face.loops:
        co = loop.vert.co
        if az >= ax and az >= ay:
            u, v = co.x * uv_scale, co.y * uv_scale
        elif ay >= ax:
            u, v = co.x * uv_scale, co.z * uv_scale
        else:
            u, v = co.y * uv_scale, co.z * uv_scale
        u += uv_offset[0]
        v += uv_offset[1]
        if uv_v_clamp is not None:
            v0, v1 = uv_v_clamp
            v = v0 + (v % 1.0) * (v1 - v0)
        loop[uv_layer].uv = (u, v)


def add_lathe_profile(
    bm: bmesh.types.BMesh,
    uv_layer,
    center: tuple,
    profile_rz: list,
    segments: int = 16,
    phase_deg: float = 0.0,
    uv_v_clamp: tuple | None = None,
    cap_bottom: bool = True,
    cap_top: bool = True,
) -> None:
    """Revolve an architectural (radius, z) profile around vertical axis at center=(cx, cy, cz)."""
    cx, cy, cz = center
    phase = math.radians(phase_deg)
    rings = []
    # Compute cumulative arc length for clean V mapping
    arc = [0.0]
    for i in range(1, len(profile_rz)):
        dr = profile_rz[i][0] - profile_rz[i - 1][0]
        dz = profile_rz[i][1] - profile_rz[i - 1][1]
        arc.append(arc[-1] + math.hypot(dr, dz))
    total_arc = max(arc[-1], 1e-4)

    for r, z in profile_rz:
        ring = []
        for s in range(segments):
            ang = phase + (2.0 * math.pi * s) / segments
            vx = cx + r * math.cos(ang)
            vy = cy + r * math.sin(ang)
            vz = cz + z
            ring.append(bm.verts.new((vx, vy, vz)))
        rings.append(ring)

    for r_idx in range(len(rings) - 1):
        r0 = rings[r_idx]
        r1 = rings[r_idx + 1]
        v0 = arc[r_idx] / total_arc
        v1 = arc[r_idx + 1] / total_arc
        if uv_v_clamp is not None:
            vc0, vc1 = uv_v_clamp
            v0 = vc0 + v0 * (vc1 - vc0)
            v1 = vc0 + v1 * (vc1 - vc0)
        for s in range(segments):
            ns = (s + 1) % segments
            f = bm.faces.new([r0[s], r0[ns], r1[ns], r1[s]])
            u0 = s / segments
            u1 = (s + 1) / segments
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    if cap_bottom and profile_rz[0][0] > 1e-4:
        f = bm.faces.new(list(reversed(rings[0])))
        _assign_planar_uv(f, uv_layer, 0.5, (0.0, 0.0), uv_v_clamp)
    if cap_top and profile_rz[-1][0] > 1e-4:
        f = bm.faces.new(rings[-1])
        _assign_planar_uv(f, uv_layer, 0.5, (0.0, 0.0), uv_v_clamp)


def add_curved_flame_tongue(
    bm: bmesh.types.BMesh,
    uv_layer,
    base_center: tuple,
    height: float,
    base_radius: float,
    lean_angle: float,
    s_amp: float,
    twist_rad: float,
    rings_count: int = 8,
    segments: int = 12,
) -> None:
    """Build an organic S-curved flame tongue mapped vertically UV.y in [0, 1]."""
    bx, by, bz = base_center
    cos_l = math.cos(lean_angle)
    sin_l = math.sin(lean_angle)
    rings = []
    for r_idx in range(rings_count):
        t = r_idx / float(rings_count - 1)
        swell = 1.0 + 0.18 * math.sin(t * math.pi * 0.72)
        rad = max(0.006, base_radius * swell * ((1.0 - t) ** 1.12))
        # S-curve lateral sway + secondary perpendicular flicker
        s_main = s_amp * math.sin(t * math.pi * 1.45) * (0.20 + 0.80 * t)
        s_perp = s_amp * 0.42 * math.sin(t * math.pi * 2.15 + 0.7) * t
        cx = bx + cos_l * s_main - sin_l * s_perp
        cy = by + sin_l * s_main + cos_l * s_perp
        cz = bz + t * height
        rot = lean_angle + twist_rad * t
        cos_r = math.cos(rot)
        sin_r = math.sin(rot)
        ring = []
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            lx = rad * math.cos(ang)
            ly = rad * 0.65 * math.sin(ang)
            wx = cx + lx * cos_r - ly * sin_r
            wy = cy + lx * sin_r + ly * cos_r
            ring.append(bm.verts.new((wx, wy, cz)))
        rings.append((t, ring))

    for r_idx in range(len(rings) - 1):
        v0, r0 = rings[r_idx]
        v1, r1 = rings[r_idx + 1]
        for s in range(segments):
            ns = (s + 1) % segments
            f = bm.faces.new([r0[s], r0[ns], r1[ns], r1[s]])
            u0 = s / segments
            u1 = (s + 1) / segments
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    # Cap base and tapered tip
    f_bot = bm.faces.new(list(reversed(rings[0][1])))
    for loop in f_bot.loops:
        loop[uv_layer].uv = (0.5, 0.0)
    f_top = bm.faces.new(rings[-1][1])
    for loop in f_top.loops:
        loop[uv_layer].uv = (0.5, 1.0)


def add_gothic_pointed_arch(
    bm: bmesh.types.BMesh,
    uv_layer,
    cx: float,
    cy: float,
    z_spring: float,
    span_half: float,
    arch_height: float,
    depth: float,
    ring_thickness: float,
    steps: int = 10,
    uv_scale: float = 0.25,
) -> None:
    """Build a pointed Gothic stone arch + spandrel masonry above z_spring."""
    y0 = cy - depth * 0.5
    y1 = cy + depth * 0.5
    top_z = z_spring + arch_height + ring_thickness * 1.4

    def arch_pt(side: int, t: float, offset: float = 0.0) -> tuple:
        # side: -1 left, +1 right; t in [0..1] from springer to apex
        ang = t * (math.pi * 0.38)
        r = span_half * 1.35
        x_pivot = cx - side * (r - span_half)
        px = x_pivot + side * (r - offset) * math.cos(ang)
        pz = z_spring + (arch_height / math.sin(math.pi * 0.38)) * math.sin(ang) + offset * 0.35
        return px, pz

    for side in (-1, 1):
        for i in range(steps):
            t0 = i / steps
            t1 = (i + 1) / steps
            ix0, iz0 = arch_pt(side, t0, 0.0)
            ix1, iz1 = arch_pt(side, t1, 0.0)
            ox0, oz0 = arch_pt(side, t0, -ring_thickness)
            ox1, oz1 = arch_pt(side, t1, -ring_thickness)

            # Voussoir wedge segment
            pts_f = [(ix0, y0, iz0), (ix1, y0, iz1), (ox1, y0, oz1), (ox0, y0, oz0)]
            pts_b = [(ix0, y1, iz0), (ix1, y1, iz1), (ox1, y1, oz1), (ox0, y1, oz0)]
            if side == -1:
                vf = [bm.verts.new(p) for p in pts_f]
                vb = [bm.verts.new(p) for p in pts_b]
            else:
                vf = [bm.verts.new(p) for p in reversed(pts_f)]
                vb = [bm.verts.new(p) for p in reversed(pts_b)]

            f_front = bm.faces.new(vf)
            f_back = bm.faces.new(list(reversed(vb)))
            _assign_planar_uv(f_front, uv_layer, uv_scale, (0.0, 0.0), None)
            _assign_planar_uv(f_back, uv_layer, uv_scale, (0.0, 0.0), None)
            for k in range(4):
                nk = (k + 1) % 4
                f_side = bm.faces.new([vf[k], vb[k], vb[nk], vf[nk]])
                _assign_planar_uv(f_side, uv_layer, uv_scale, (0.0, 0.0), None)

            # Spandrel fill up to horizontal lintel top_z
            sp_f = [(ox0, y0, oz0), (ox1, y0, oz1), (ox1, y0, top_z), (ox0, y0, top_z)]
            sp_b = [(ox0, y1, oz0), (ox1, y1, oz1), (ox1, y1, top_z), (ox0, y1, top_z)]
            if side == -1:
                svf = [bm.verts.new(p) for p in sp_f]
                svb = [bm.verts.new(p) for p in sp_b]
            else:
                svf = [bm.verts.new(p) for p in reversed(sp_f)]
                svb = [bm.verts.new(p) for p in reversed(sp_b)]
            for f in (bm.faces.new(svf), bm.faces.new(list(reversed(svb)))):
                _assign_planar_uv(f, uv_layer, uv_scale, (0.0, 0.0), None)
            # Top cap of spandrel
            f_top = bm.faces.new([svf[2], svf[3], svb[3], svb[2]])
            _assign_planar_uv(f_top, uv_layer, uv_scale, (0.0, 0.0), None)


def build_plan0_combat_floor(mat_floor: bpy.types.Material, mat_metal_gold: bpy.types.Material) -> None:
    """Plan 0: Perfectly flat Z=0.0 limestone floor (X in [-14, 14], Y_blender in [-4, 4])."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    # Main 28m x 8m flat slab (subdivided cleanly into 7x2 quads for crisp lighting/UVs, exact Z=0.0 top)
    nx, ny = 14, 4
    xs = [-14.0 + i * (28.0 / nx) for i in range(nx + 1)]
    ys = [-4.0 + j * (8.0 / ny) for j in range(ny + 1)]
    top_grid = [[bm.verts.new((x, y, 0.0)) for x in xs] for y in ys]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new([top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]])
            for loop in f.loops:
                co = loop.vert.co
                loop[uv].uv = (co.x * 0.25, co.y * 0.25)

    # Thick stone plinth sides & bottom (Z=-0.35 to 0.0)
    add_box_section(bm, uv, -14.0, 14.0, -4.0, 4.0, -0.35, -0.002, uv_scale=0.25)
    # Outer curb frame (Y_blender = 4.0..4.55 and -4.55..-4.0, X = +-14.0..+-14.6)
    add_box_section(bm, uv, -14.6, 14.6, 4.0, 4.55, -0.35, 0.03, uv_scale=0.25, bevel=0.015)
    add_box_section(bm, uv, -14.6, 14.6, -4.55, -4.0, -0.35, 0.03, uv_scale=0.25, bevel=0.015)
    add_box_section(bm, uv, -14.6, -14.0, -4.0, 4.0, -0.35, 0.03, uv_scale=0.25, bevel=0.015)
    add_box_section(bm, uv, 14.0, 14.6, -4.0, 4.0, -0.35, 0.03, uv_scale=0.25, bevel=0.015)
    create_mesh_object("Plan0_Combat_Floor", bm, mat_floor, smooth=False)

    # Subtle flush gold footsies border trim & spacing markers (UV mapped to gold top band V in [0.78, 0.96])
    bm_gold = bmesh.new()
    uv_g = bm_gold.loops.layers.uv.new("UVMap")
    # Longitudinal gold trim lines at Y_blender = +-3.75 (never interfering with fighter feet at Y~0)
    for y_strip in (-3.75, 3.75):
        add_box_section(
            bm_gold, uv_g, -13.8, 13.8, y_strip - 0.04, y_strip + 0.04,
            -0.01, 0.0015, uv_scale=0.5, uv_v_clamp=(0.78, 0.96)
        )
    # Subtle spacing ticks along the back & front trims (X = 0, +-3, +-6, +-9, +-12)
    for tx in (-12.0, -9.0, -6.0, -3.0, 0.0, 3.0, 6.0, 9.0, 12.0):
        w = 0.07 if tx == 0.0 else 0.045
        for y_tick in (-3.60, 3.60):
            add_box_section(
                bm_gold, uv_g, tx - w, tx + w, y_tick - 0.16, y_tick + 0.16,
                -0.01, 0.0015, uv_scale=0.5, uv_v_clamp=(0.78, 0.96)
            )
    create_mesh_object("Plan0_Floor_Gold_Inlay", bm_gold, mat_metal_gold, smooth=False)


def build_plan1_midground(
    mat_mid: bpy.types.Material,
    mat_metal_gold: bpy.types.Material,
    mat_banner: bpy.types.Material,
    mat_embers: bpy.types.Material,
) -> None:
    """Plan 1 (Z_gltf = -4.5 to -8.0 => Y_blender = 4.5 to 8.0): Balustrade, columns, braziers, banners."""
    bm_stone = bmesh.new()
    uv_s = bm_stone.loops.layers.uv.new("UVMap")

    # 1. Balustrade base plinth (Y_blender = 4.55..5.25, X = -14.6..14.6)
    add_box_section(bm_stone, uv_s, -14.6, 14.6, 4.55, 5.25, -0.35, 0.24, uv_scale=0.25, bevel=0.02)

    # Pedestals along balustrade aligned with inner (X = +-2.65) and outer (X = +-5.6) braziers/banners
    pedestal_xs = [-13.6, -10.2, -5.6, -2.65, 2.65, 5.6, 10.2, 13.6]
    for px in pedestal_xs:
        add_box_section(bm_stone, uv_s, px - 0.42, px + 0.42, 4.58, 5.22, 0.24, 0.36, uv_scale=0.3, bevel=0.02)
        add_box_section(bm_stone, uv_s, px - 0.34, px + 0.34, 4.66, 5.14, 0.36, 0.96, uv_scale=0.3, bevel=0.015)
        add_box_section(bm_stone, uv_s, px - 0.44, px + 0.44, 4.56, 5.24, 0.96, 1.10, uv_scale=0.3, bevel=0.02)

    # Continuous top coping rail segments between pedestals
    spans = [
        (-13.6, -10.2), (-10.2, -5.6), (-5.6, -2.65),
        (-2.65, 2.65),
        (2.65, 5.6), (5.6, 10.2), (10.2, 13.6),
    ]
    baluster_profile = [
        (0.12, 0.00), (0.12, 0.08), (0.07, 0.14), (0.115, 0.28),
        (0.105, 0.40), (0.06, 0.52), (0.095, 0.59), (0.115, 0.66), (0.115, 0.70)
    ]
    for x_a, x_b in spans:
        add_box_section(bm_stone, uv_s, x_a + 0.34, x_b - 0.34, 4.72, 5.08, 0.94, 1.06, uv_scale=0.3, bevel=0.02)
        count = max(3, int((x_b - x_a - 0.9) / 0.62))
        step = (x_b - x_a - 1.0) / max(1, count - 1)
        for idx in range(count):
            bx = x_a + 0.50 + idx * step
            add_lathe_profile(bm_stone, uv_s, (bx, 4.90, 0.24), baluster_profile, segments=10, phase_deg=18.0)

    # 2. Lateral Gothic Columns & Arches (X = +-5.6, +-9.6, +-13.6 at Y_blender = 7.0)
    col_xs = [-13.6, -9.6, -5.6, 5.6, 9.6, 13.6]
    col_profile = [
        (0.56, 0.00), (0.56, 0.28), (0.46, 0.42), (0.40, 0.55),
        (0.36, 0.68), (0.34, 4.20), (0.38, 4.35), (0.48, 4.60),
        (0.54, 4.80), (0.60, 5.05)
    ]
    for cx in col_xs:
        add_box_section(bm_stone, uv_s, cx - 0.64, cx + 0.64, 6.36, 7.64, -0.35, 0.35, uv_scale=0.25, bevel=0.03)
        add_lathe_profile(bm_stone, uv_s, (cx, 7.0, 0.35), col_profile, segments=16, phase_deg=11.25)
        add_box_section(bm_stone, uv_s, cx - 0.64, cx + 0.64, 6.36, 7.64, 5.40, 5.75, uv_scale=0.25, bevel=0.03)

    # Pointed Gothic arches spanning outer bays (keeping center X in [-5.6, +5.6] completely open!)
    for x_left, x_right in [(-13.6, -9.6), (-9.6, -5.6), (5.6, 9.6), (9.6, 13.6)]:
        mid_x = 0.5 * (x_left + x_right)
        add_gothic_pointed_arch(
            bm_stone, uv_s, cx=mid_x, cy=7.0, z_spring=5.75,
            span_half=1.65, arch_height=1.55, depth=0.88, ring_thickness=0.35, steps=8, uv_scale=0.25
        )
        # Upper entablature cornice
        add_box_section(bm_stone, uv_s, x_left - 0.65, x_right + 0.65, 6.45, 7.55, 7.65, 8.05, uv_scale=0.25, bevel=0.03)

    # 3. Stone plinths for the four Grand Braziers at X = +-2.65 and +-5.6, Y_blender = 5.45
    brazier_xs = (-5.6, -2.65, 2.65, 5.6)
    for bx in brazier_xs:
        is_inner = abs(bx) < 4.0
        ped_h = 0.42 if is_inner else 0.72
        add_box_section(bm_stone, uv_s, bx - 0.54, bx + 0.54, 5.05, 5.95, -0.35, 0.26, uv_scale=0.3, bevel=0.025)
        add_lathe_profile(
            bm_stone, uv_s, (bx, 5.48, 0.26),
            [(0.46, 0.0), (0.42, 0.12), (0.36, 0.20), (0.35, ped_h - 0.12), (0.44, ped_h - 0.04), (0.46, ped_h)],
            segments=8, phase_deg=22.5
        )

    # Stone bases for Royal Banner Standards at X = +-2.65 and +-5.6 (Y_blender = 6.32)
    banner_xs = [-5.6, -2.65, 2.65, 5.6]
    for ban_x in banner_xs:
        add_box_section(bm_stone, uv_s, ban_x - 0.36, ban_x + 0.36, 6.02, 6.62, -0.35, 0.45, uv_scale=0.3, bevel=0.02)

    create_mesh_object("Plan1_Midground_Stonework", bm_stone, mat_mid, smooth=True)

    # 4. Grand Wrought-Iron & Gold Braziers (X = +-2.65 and +-5.6) + Banner Standards & Crossbars
    bm_iron = bmesh.new()
    uv_i = bm_iron.loops.layers.uv.new("UVMap")
    bm_embers = bmesh.new()
    uv_e = bm_embers.loops.layers.uv.new("UVMap")

    bowl_profile = [
        (0.16, 0.00), (0.28, 0.06), (0.22, 0.18), (0.42, 0.32),
        (0.54, 0.46), (0.56, 0.54), (0.48, 0.56), (0.40, 0.42), (0.05, 0.36)
    ]
    for bx in brazier_xs:
        is_inner = abs(bx) < 4.0
        by = 5.48
        bz = 0.68 if is_inner else 0.98
        add_lathe_profile(bm_iron, uv_i, (bx, by, bz), bowl_profile, segments=16, uv_v_clamp=(0.05, 0.70))
        # Gold trim ring around brazier rim (UV V in [0.78, 0.96])
        add_lathe_profile(
            bm_iron, uv_i, (bx, by, bz + 0.48),
            [(0.555, 0.0), (0.58, 0.025), (0.58, 0.07), (0.555, 0.09)],
            segments=16, uv_v_clamp=(0.78, 0.96)
        )
        # 4 sculpted forged-iron support claws/ribs around the bowl
        for k in range(4):
            ang = math.radians(45.0 + k * 90.0)
            rx = bx + math.cos(ang) * 0.40
            ry = by + math.sin(ang) * 0.40
            add_box_section(
                bm_iron, uv_i, rx - 0.045, rx + 0.045, ry - 0.045, ry + 0.045,
                bz + 0.02, bz + 0.54, uv_scale=0.4, uv_v_clamp=(0.05, 0.70), bevel=0.012
            )
        # Sculpted glowing ember dome & organic S-curved flame tongues visible in neutral 2.5D camera
        ember_profile = [
            (0.02, 0.16), (0.18, 0.15), (0.34, 0.09), (0.46, 0.02), (0.46, -0.02), (0.02, -0.02)
        ]
        add_lathe_profile(bm_embers, uv_e, (bx, by, bz + 0.44), ember_profile, segments=16, uv_v_clamp=(0.0, 0.16))
        # Bouquet of 8 asymmetric S-curved flame tongues (7 outer + 1 tall central tongue)
        for f_idx in range(7):
            ang = math.radians(f_idx * (360.0 / 7.0) + 12.0)
            ring_r = 0.15 + 0.05 * ((f_idx % 2) - 0.5)
            fx = bx + math.cos(ang) * ring_r
            fy = by + math.sin(ang) * ring_r
            h_scale = 0.48 if f_idx % 2 == 0 else 0.36
            add_curved_flame_tongue(
                bm_embers, uv_e, (fx, fy, bz + 0.49),
                height=h_scale, base_radius=0.095 if f_idx % 2 == 0 else 0.078,
                lean_angle=ang + 0.35, s_amp=0.075, twist_rad=0.95,
                rings_count=8, segments=12,
            )
        add_curved_flame_tongue(
            bm_embers, uv_e, (bx, by, bz + 0.50),
            height=0.62, base_radius=0.135,
            lean_angle=0.45, s_amp=0.095, twist_rad=1.25,
            rings_count=8, segments=14,
        )

    # Wrought-iron & gold vertical standards + crossbars for the 4 Royal Banners (X = +-2.65 and +-5.6, Z = 1.15..3.25)
    for ban_x in banner_xs:
        # Vertical banner mast behind banner cloth
        add_box_section(
            bm_iron, uv_i, ban_x - 0.055, ban_x + 0.055, 6.28, 6.38,
            0.45, 3.48, uv_scale=0.4, uv_v_clamp=(0.05, 0.70), bevel=0.01
        )
        # Golden spear-finial crest on top of mast
        add_lathe_profile(
            bm_iron, uv_i, (ban_x, 6.33, 3.48),
            [(0.09, 0.0), (0.12, 0.06), (0.06, 0.16), (0.01, 0.28)],
            segments=8, uv_v_clamp=(0.78, 0.96)
        )
        # Horizontal banner crossbar at Z = 3.25..3.32
        add_box_section(
            bm_iron, uv_i, ban_x - 0.76, ban_x + 0.76, 6.21, 6.29,
            3.25, 3.32, uv_scale=0.4, uv_v_clamp=(0.05, 0.70), bevel=0.01
        )
        # Gold finial tips on crossbar ends
        for side_x in (-0.80, 0.80):
            add_box_section(
                bm_iron, uv_i, ban_x + side_x - 0.06, ban_x + side_x + 0.06, 6.19, 6.31,
                3.23, 3.34, uv_scale=0.5, uv_v_clamp=(0.78, 0.96), bevel=0.015
            )

    create_mesh_object("Plan1_Braziers_Iron_Gold", bm_iron, mat_metal_gold, smooth=True)
    flames_obj = create_mesh_object("Plan1_Brazier_Flames", bm_embers, mat_embers, smooth=True)
    sub_f = flames_obj.modifiers.new("Subsurf", "SUBSURF")
    sub_f.levels = 1
    sub_f.render_levels = 1
    bpy.context.view_layer.objects.active = flames_obj
    flames_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=sub_f.name)
    flames_obj.select_set(False)
    for poly in flames_obj.data.polygons:
        poly.use_smooth = True

    # 5. Hanging Royal Banners of Weldyn (Blue #1E3F7A & Gold #D4AF37 Scepter of Fire)
    # Positioned at X = +-2.65m and +-5.6m, Z_vertical = 1.15m to 3.25m to frame Konradin & Grashnak in 2.5D camera!
    bm_ban = bmesh.new()
    uv_b = bm_ban.loops.layers.uv.new("UVMap")
    for ban_x in banner_xs:
        cols_u = 8
        rows_v = 12
        w_half = 0.64
        z_top = 3.25
        z_bot = 1.15
        grid = []
        for r in range(rows_v + 1):
            tv = r / rows_v  # 0 at top, 1 at bottom
            row_verts = []
            for c in range(cols_u + 1):
                tu = c / cols_u  # 0 left, 1 right
                x = ban_x - w_half + tu * (2.0 * w_half)
                # Gentle natural cloth billow + swallowtail cut at bottom edge
                billow = math.sin(tv * math.pi * 1.5 + ban_x) * 0.06 * tv + math.sin(tu * math.pi * 3.0) * 0.02 * tv
                swallowtail = (1.0 - abs(2.0 * tu - 1.0)) * 0.26 if tv > 0.85 else 0.0
                z = z_top - tv * (z_top - z_bot) + swallowtail * ((tv - 0.85) / 0.15)
                y = 6.22 + billow
                row_verts.append(bm_ban.verts.new((x, y, z)))
            grid.append(row_verts)
        for r in range(rows_v):
            for c in range(cols_u):
                # Winding oriented toward -Y Blender (+Z glTF, facing camera)
                f = bm_ban.faces.new([grid[r][c], grid[r + 1][c], grid[r + 1][c + 1], grid[r][c + 1]])
                # UV V=1 at top of image, V=0 at bottom
                uvs = [
                    (c / cols_u, 1.0 - r / rows_v),
                    (c / cols_u, 1.0 - (r + 1) / rows_v),
                    ((c + 1) / cols_u, 1.0 - (r + 1) / rows_v),
                    ((c + 1) / cols_u, 1.0 - r / rows_v),
                ]
                for loop, coord in zip(f.loops, uvs):
                    loop[uv_b].uv = coord

    bm_ban.normal_update()
    avg_ny = sum(f.normal.y for f in bm_ban.faces) / max(1, len(bm_ban.faces))
    if avg_ny > 0.0:
        bmesh.ops.reverse_faces(bm_ban, faces=bm_ban.faces)
        bm_ban.normal_update()
        avg_ny = sum(f.normal.y for f in bm_ban.faces) / max(1, len(bm_ban.faces))
    print(f"[Plan1_Royal_Banners] avg normal Y_blender={avg_ny:.4f} (expected < 0 => +Z glTF)")

    banners_obj = create_mesh_object("Plan1_Royal_Banners", bm_ban, mat_banner, smooth=True, recalc_normals=False)
    sol_b = banners_obj.modifiers.new("Solidify", "SOLIDIFY")
    sol_b.thickness = 0.014
    sol_b.offset = 0.0
    sol_b.use_rim = True
    bpy.context.view_layer.objects.active = banners_obj
    banners_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=sol_b.name)
    banners_obj.select_set(False)
    for poly in banners_obj.data.polygons:
        poly.use_smooth = True


def build_plan2_citadel_background(mat_bg: bpy.types.Material) -> None:
    """Plan 2 (Z_gltf = -10 to -28 => Y_blender = 10 to 28): Open central courtyard arch revealing twilight sky, low central crenellated rampart (h=2.6m), and flanking Citadel Watchtowers at X=+-8.5m."""
    bm_bg = bmesh.new()
    uv = bm_bg.loops.layers.uv.new("UVMap")

    # 1. Outer courtyard terrace floor (Y_blender = 7.6 to 22.5, Z = -0.45 to -0.10)
    add_box_section(bm_bg, uv, -26.0, 26.0, 7.6, 22.5, -0.45, -0.10, uv_scale=0.12)
    # Broad ceremonial stairs rising toward the Citadel Courtyard Wall (Y_blender = 14.5 to 17.5)
    for step_idx in range(3):
        sy0 = 14.5 + step_idx * 0.85
        sz1 = 0.05 + step_idx * 0.12
        add_box_section(bm_bg, uv, -7.5, 7.5, sy0, 18.8, -0.15, sz1, uv_scale=0.14)

    # 2. Low Central Crenellated Rampart & Courtyard Arch (X = -4.5 to +4.5, height = 2.6m)
    # Leaves the entire central sky above Z = 2.6m wide open between X = -4.5m and +4.5m!
    add_box_section(bm_bg, uv, -4.6, -1.8, 18.8, 20.6, -0.10, 2.25, uv_scale=0.14, bevel=0.04)
    add_box_section(bm_bg, uv, 1.8, 4.6, 18.8, 20.6, -0.10, 2.25, uv_scale=0.14, bevel=0.04)
    # Low Gothic archway spanning X = -1.8 to +1.8 capped at Z = 2.30m
    add_gothic_pointed_arch(
        bm_bg, uv, cx=0.0, cy=19.7, z_spring=1.15,
        span_half=1.8, arch_height=0.82, depth=1.6, ring_thickness=0.28, steps=8, uv_scale=0.16
    )
    add_box_section(bm_bg, uv, -4.6, 4.6, 18.75, 20.65, 2.18, 2.35, uv_scale=0.14, bevel=0.03)
    # Low central crenellated merlons (topping at exact Z = 2.60m)
    for mx in [-4.0, -2.8, -1.6, -0.55, 0.55, 1.6, 2.8, 4.0]:
        add_box_section(bm_bg, uv, mx - 0.36, mx + 0.36, 18.7, 19.35, 2.35, 2.60, uv_scale=0.15, bevel=0.02)

    # Recessed Iron Portcullis Grille inside the low central courtyard gate (Z = 0.25 to 2.15m)
    for px in [-1.4, -0.95, -0.5, 0.0, 0.5, 0.95, 1.4]:
        add_box_section(bm_bg, uv, px - 0.045, px + 0.045, 19.62, 19.78, 0.25, 2.15, uv_scale=0.25)
    for pz in [0.65, 1.25, 1.80]:
        add_box_section(bm_bg, uv, -1.75, 1.75, 19.60, 19.80, pz - 0.045, pz + 0.045, uv_scale=0.25)

    # 3. Stepped Flanking Gatehouse Buttresses (X = -6.8..-4.5 and +4.5..+6.8, rising from 4.2m to 6.4m)
    for side in (-1, 1):
        x_in = side * 4.5
        x_mid = side * 5.65
        x_out = side * 6.8
        add_box_section(
            bm_bg, uv, min(x_in, x_mid), max(x_in, x_mid),
            18.8, 21.2, -0.10, 4.35, uv_scale=0.12, bevel=0.04
        )
        add_box_section(
            bm_bg, uv, min(x_mid, x_out), max(x_mid, x_out),
            18.8, 21.4, -0.10, 6.20, uv_scale=0.12, bevel=0.04
        )
        # Merlons on stepped flanking buttresses
        for b_mx, b_z in [(side * 5.05, 4.35), (side * 6.20, 6.20)]:
            add_box_section(
                bm_bg, uv, b_mx - 0.42, b_mx + 0.42,
                18.75, 19.45, b_z, b_z + 0.65, uv_scale=0.15, bevel=0.025
            )

    # 4. Grand Flanking Citadel Watchtowers at X = -8.5m and +8.5m (Y_blender = 20.8)
    main_tower_profile = [
        (2.55, 0.0), (2.40, 0.8), (2.25, 10.6), (2.65, 11.1),
        (2.65, 12.2), (2.75, 12.3), (0.12, 16.8)
    ]
    for tx in (-8.5, 8.5):
        add_lathe_profile(bm_bg, uv, (tx, 20.8, -0.10), main_tower_profile, segments=12, phase_deg=15.0)

    # 5. Outer Crenellated Rampart Curtain Walls (X = -26..-10.6 and +10.6..+26) & Distant Outer Towers (X = +-17.5)
    for x_start, x_end in [(-26.0, -10.6), (10.6, 26.0)]:
        add_box_section(bm_bg, uv, x_start, x_end, 19.6, 21.6, -0.10, 7.2, uv_scale=0.10, bevel=0.04)
        bx = x_start + 1.5
        while bx < x_end - 1.0:
            add_box_section(bm_bg, uv, bx - 0.48, bx + 0.48, 19.1, 19.7, -0.10, 6.9, uv_scale=0.12, bevel=0.03)
            bx += 4.5
        mx = x_start + 0.8
        while mx < x_end - 0.5:
            add_box_section(bm_bg, uv, mx - 0.52, mx + 0.52, 19.55, 20.35, 7.2, 8.05, uv_scale=0.14, bevel=0.025)
            mx += 1.9

    outer_tower_profile = [
        (2.85, 0.0), (2.70, 0.8), (2.50, 12.8), (2.95, 13.3),
        (2.95, 14.5), (3.05, 14.6), (0.15, 19.6)
    ]
    for tx in (-17.5, 17.5):
        add_lathe_profile(bm_bg, uv, (tx, 22.0, -0.10), outer_tower_profile, segments=12, phase_deg=15.0)

    create_mesh_object("Plan2_Citadel_Ramparts_Gatehouse", bm_bg, mat_bg, smooth=False)


def main() -> None:
    clear_scene()
    mat_floor = make_pbr_material("Mat_Weldyn_Floor_Limestone", "floor_limestone", roughness_fallback=0.82)
    mat_mid = make_pbr_material("Mat_Weldyn_Mid_Stone", "mid_stone_carved", roughness_fallback=0.85)
    mat_metal_gold = make_pbr_material("Mat_Weldyn_Iron_Gold", "wrought_iron_gold", roughness_fallback=0.45)
    mat_banner = make_pbr_material("Mat_Weldyn_Royal_Banner", "royal_banner", roughness_fallback=0.78, double_sided=True)
    mat_bg = make_pbr_material("Mat_Weldyn_BG_Citadel", "bg_citadel_ramparts", roughness_fallback=0.90)
    mat_embers = make_pbr_material("Mat_Weldyn_Brazier_Embers", "brazier_embers", roughness_fallback=0.75, emission_strength=1.80)

    build_plan0_combat_floor(mat_floor, mat_metal_gold)
    build_plan1_midground(mat_mid, mat_metal_gold, mat_banner, mat_embers)
    build_plan2_citadel_background(mat_bg)

    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_apply=True,
    )
    print(f"Exported stage GLB to {OUT_GLB}")


if __name__ == "__main__":
    main()
