#!/usr/bin/env python3
"""
Prépare les socles anatomiques CC0 MakeHuman (hm08) avec morph targets CC0
pour Sir Konradin (1.82m) et Grashnak (1.98m).
Zéro primitive BMesh : 100% géométrie anatomique CC0 sourcée + morphing paramétrique.
"""
from pathlib import Path
import numpy as np

ROOT = Path(r"D:\dev\wesnoth-fighters")
RAW = ROOT / "assets_pipeline" / "raw_sources"
OUT = ROOT / "assets_pipeline" / "sculpted_highpoly"
OUT.mkdir(parents=True, exist_ok=True)

WANTED_GROUPS = {
    "g body": "body",
    "g helper-tights": "tights",
    "g helper-skirt": "skirt",
    "g helper-hair": "hair",
    "g helper-l-eye": "l_eye",
    "g helper-r-eye": "r_eye",
    "g helper-lower-teeth": "lower_teeth",
}


def parse_mh_obj(path: Path):
    verts = []
    uvs = []
    groups = {}
    cur_group = None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("v "):
            verts.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("vt "):
            uvs.append([float(x) for x in line.split()[1:3]])
        elif line.startswith("g "):
            gname = line.strip()
            cur_group = WANTED_GROUPS.get(gname)
            if cur_group:
                groups.setdefault(cur_group, [])
        elif line.startswith("f ") and cur_group:
            face = []
            for tok in line.split()[1:]:
                parts = tok.split("/")
                vi = int(parts[0]) - 1
                ti = int(parts[1]) - 1 if len(parts) > 1 and parts[1] else -1
                face.append((vi, ti))
            groups[cur_group].append(face)
    return np.array(verts, dtype=np.float64), np.array(uvs, dtype=np.float64), groups


def apply_target(verts: np.ndarray, target_name: str, weight: float = 1.0):
    tpath = RAW / "mh_targets" / target_name
    if not tpath.exists():
        raise FileNotFoundError(tpath)
    for line in tpath.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        p = s.split()
        idx = int(p[0])
        if idx < len(verts):
            verts[idx, 0] += weight * float(p[1])
            verts[idx, 1] += weight * float(p[2])
            verts[idx, 2] += weight * float(p[3])


def transform_and_write_obj(out_path: Path, verts: np.ndarray, uvs: np.ndarray, groups: dict, target_body_height_m: float, orc_sculpt: bool = False):
    # Compute body bounds in MakeHuman coords (Y=up, Z=forward)
    body_vis = sorted({vi for face in groups["body"] for vi, _ in face})
    bmin_y = verts[body_vis, 1].min()
    bmax_y = verts[body_vis, 1].max()
    cur_h = bmax_y - bmin_y
    scale = target_body_height_m / cur_h

    # Convert MakeHuman (x, y_up, z_fwd) -> Blender (x, -z_fwd, y_up - bmin_y) * scale
    bl_verts = np.zeros_like(verts)
    bl_verts[:, 0] = verts[:, 0] * scale
    bl_verts[:, 1] = -verts[:, 2] * scale
    bl_verts[:, 2] = (verts[:, 1] - bmin_y) * scale

    if orc_sculpt:
        # Broad heroic-brutal silhouette: wider shoulders/arms, hunched upper back, protruding heavy jaw/brow
        z = bl_verts[:, 2]
        x = bl_verts[:, 0]
        y = bl_verts[:, 1]
        # Hunched forward upper torso/neck/head above chest (z > 1.25m)
        upper_mask = np.clip((z - 1.15) / 0.65, 0.0, 1.0)
        bl_verts[:, 1] -= 0.075 * (upper_mask ** 1.4)  # lean forward toward -Y (glTF +Z)
        bl_verts[:, 2] -= 0.035 * (upper_mask ** 1.8)  # slight hunch drop at crown
        # Broaden shoulders & deltoids/arms horizontally
        shoulder_band = np.exp(-((z - 1.48) / 0.22) ** 2)
        bl_verts[:, 0] *= (1.0 + 0.14 * shoulder_band + 0.08 * np.clip((z - 0.85) / 0.8, 0.0, 1.0))
        # Thicken limbs/forearms/calves subtly for heavy brawler silhouette
        limb_mask = (np.abs(x) > 0.22) & (z > 0.75)
        bl_verts[limb_mask, 1] *= 1.12
        # Heavy orc brow & prognathic jaw
        head_z = z > 1.62
        brow_mask = head_z & (y < -0.06) & (z > 1.72) & (z < 1.80)
        bl_verts[brow_mask, 1] -= 0.018
        jaw_mask = head_z & (y < -0.05) & (z > 1.58) & (z < 1.69)
        bl_verts[jaw_mask, 1] -= 0.024
        bl_verts[jaw_mask, 0] *= 1.10

        # Re-ground body strictly at Z=0
        min_z = bl_verts[body_vis, 2].min()
        bl_verts[:, 2] -= min_z
        # Re-scale strictly to target_body_height_m
        max_z = bl_verts[body_vis, 2].max()
        bl_verts *= (target_body_height_m / max_z)

    # Compact only referenced vertices & uvs
    used_v = sorted({vi for faces in groups.values() for f in faces for vi, _ in f})
    v_map = {old: i + 1 for i, old in enumerate(used_v)}
    used_t = sorted({ti for faces in groups.values() for f in faces for _, ti in f if ti >= 0})
    t_map = {old: i + 1 for i, old in enumerate(used_t)}

    lines = ["# MakeHuman CC0 morphed anatomical base (Wesnoth Fighters Pipeline)"]
    for vi in used_v:
        vx, vy, vz = bl_verts[vi]
        lines.append(f"v {vx:.6f} {vy:.6f} {vz:.6f}")
    for ti in used_t:
        u, v = uvs[ti]
        lines.append(f"vt {u:.6f} {v:.6f}")

    for gname, faces in groups.items():
        lines.append(f"o mh_{gname}")
        lines.append(f"g {gname}")
        for f in faces:
            toks = []
            for vi, ti in f:
                if ti >= 0:
                    toks.append(f"{v_map[vi]}/{t_map[ti]}")
                else:
                    toks.append(f"{v_map[vi]}")
            lines.append("f " + " ".join(toks))

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    b_max_z = bl_verts[body_vis, 2].max()
    b_min_z = bl_verts[body_vis, 2].min()
    print(f"Wrote {out_path.name}: verts={len(used_v)}, height={b_max_z - b_min_z:.4f}m, z=[{b_min_z:.4f}, {b_max_z:.4f}]")


def main():
    base_v, uvs, groups = parse_mh_obj(RAW / "makehuman_base_cc0.obj")

    # 1. Sir Konradin d'Elensefar (7.8 heads heroic athletic knight, ~1.80m body -> 1.82m with helmet/boots)
    v_knight = base_v.copy()
    apply_target(v_knight, "caucasian-male-young.target", 1.0)
    apply_target(v_knight, "torso-vshape-incr.target", 0.45)
    apply_target(v_knight, "torso-muscle-pectoral-incr.target", 0.40)
    apply_target(v_knight, "l-upperarm-shoulder-muscle-incr.target", 0.35)
    apply_target(v_knight, "r-upperarm-shoulder-muscle-incr.target", 0.35)
    transform_and_write_obj(OUT / "base_swordsman_anatomy.obj", v_knight, uvs, groups, 1.80, orc_sculpt=False)

    # 2. Grashnak Brise-Crane (massive muscular hunched orc, ~1.96m body -> 1.98m with fur/boots)
    v_orc = base_v.copy()
    apply_target(v_orc, "caucasian-male-young.target", 0.85)
    apply_target(v_orc, "male-young-maxmuscle-maxweight-maxheight.target", 0.70)
    apply_target(v_orc, "torso-vshape-incr.target", 1.00)
    apply_target(v_orc, "torso-muscle-pectoral-incr.target", 0.90)
    apply_target(v_orc, "torso-muscle-dorsi-incr.target", 1.00)
    apply_target(v_orc, "torso-scale-depth-incr.target", 0.75)
    apply_target(v_orc, "torso-scale-horiz-incr.target", 0.85)
    apply_target(v_orc, "l-upperarm-shoulder-muscle-incr.target", 0.90)
    apply_target(v_orc, "r-upperarm-shoulder-muscle-incr.target", 0.90)
    apply_target(v_orc, "l-ear-shape-pointed.target", 1.00)
    apply_target(v_orc, "r-ear-shape-pointed.target", 1.00)
    apply_target(v_orc, "chin-jaw-drop-incr.target", 0.65)
    transform_and_write_obj(OUT / "base_grunt_anatomy.obj", v_orc, uvs, groups, 1.95, orc_sculpt=True)


if __name__ == "__main__":
    main()
