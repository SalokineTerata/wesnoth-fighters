#!/usr/bin/env python3
"""
Vérification métrologique et visuelle des combattants .glb Game-Ready :
- Polycount exact (trimesh)
- Hauteur canonique, pieds à Y=0, orientation +Z
- Plages PBR BaseColor (30-220 sRGB) et ORM (R=AO, G=Roughness, B=Metallic)
- Planche contact multi-angles + Value Check niveaux de gris
"""
from pathlib import Path
import numpy as np
import trimesh
from PIL import Image, ImageDraw

ROOT = Path(r"D:\dev\wesnoth-fighters")
GLB_DIR = ROOT / "assets_pipeline" / "game_ready_glb"
TEX_DIR = GLB_DIR / "textures"
RENDERS_DIR = ROOT / "assets_pipeline" / "sculpted_highpoly" / "renders"


def inspect_character(char_id: str):
    glb_path = GLB_DIR / f"char_{char_id}.glb"
    scene = trimesh.load(str(glb_path))
    total_tris = 0
    total_verts = 0
    g_mins = []
    g_maxs = []
    node_stats = []
    for name, geom in scene.geometry.items():
        tris = len(geom.faces)
        verts = len(geom.vertices)
        total_tris += tris
        total_verts += verts
        b = geom.bounds
        g_mins.append(b[0])
        g_maxs.append(b[1])
        node_stats.append((name, tris, verts, b.round(3).tolist()))

    bmin = np.min(g_mins, axis=0)
    bmax = np.max(g_maxs, axis=0)
    print(f"=== {char_id} ({glb_path.stat().st_size} bytes) ===")
    print(f"  Total tris: {total_tris}, Total verts: {total_verts}")
    print(f"  Bounds (X, Y_up, Z_fwd): min={bmin.round(4).tolist()}, max={bmax.round(4).tolist()}")
    print(f"  Height (Y): {bmax[1] - bmin[1]:.4f} m | Floor Y_min: {bmin[1]:.4f}")
    for n, t, v, b in node_stats:
        print(f"    Node '{n}': tris={t}, verts={v}, bounds={b}")

    # Check textures
    for suffix in ("BaseColor", "Normal", "ORM"):
        tp = TEX_DIR / f"{char_id}_{suffix}.png"
        arr = np.array(Image.open(tp))
        print(f"  Texture {tp.name}: shape={arr.shape}, min={arr.min(axis=(0,1)).tolist()}, max={arr.max(axis=(0,1)).tolist()}, mean={arr.mean(axis=(0,1)).round(1).tolist()}")

    # Build multi-angle + grayscale contact sheet
    angles = ["front", "three_quarter", "side", "back"]
    imgs = []
    for a in angles:
        p = RENDERS_DIR / f"{char_id}_{a}.png"
        if p.exists():
            imgs.append((a, Image.open(p).convert("RGB")))
    if imgs:
        w, h = imgs[0][1].size
        sheet = Image.new("RGB", (w * (len(imgs) + 1), h), (20, 22, 26))
        draw = ImageDraw.Draw(sheet)
        for i, (label, im) in enumerate(imgs):
            sheet.paste(im, (i * w, 0))
            draw.text((i * w + 20, 20), label.upper(), fill=(235, 235, 235))
        # Append grayscale Value Check of 3/4 or front
        gray = imgs[min(1, len(imgs) - 1)][1].convert("L").convert("RGB")
        sheet.paste(gray, (len(imgs) * w, 0))
        draw.text((len(imgs) * w + 20, 20), "GRAYSCALE VALUE CHECK", fill=(235, 235, 235))
        out_sheet = RENDERS_DIR / f"{char_id}_turnaround_sheet.png"
        sheet.save(out_sheet)
        print(f"  Contact sheet saved -> {out_sheet}")


if __name__ == "__main__":
    for cid in ("swordsman_weldyn", "grunt_northerner"):
        if (GLB_DIR / f"char_{cid}.glb").exists():
            inspect_character(cid)
