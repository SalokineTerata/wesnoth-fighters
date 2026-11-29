"""Verify exported stage_weldyn_courtyard.glb geometry, bounds, polycount, and embedded textures."""

from pathlib import Path
import struct
import json
import trimesh

GLB_PATH = Path(r"d:\dev\wesnoth-fighters\assets_pipeline\game_ready_glb\stage_weldyn_courtyard.glb")


def inspect_glb(path: Path) -> None:
    raw = path.read_bytes()
    magic, version, length = struct.unpack("<4sII", raw[:12])
    assert magic == b"glTF", f"Invalid magic: {magic}"
    chunk_len, chunk_type = struct.unpack("<I4s", raw[12:20])
    assert chunk_type == b"JSON"
    gltf = json.loads(raw[20:20 + chunk_len].decode("utf-8"))

    print(f"GLB size: {path.stat().st_size / (1024*1024):.2f} MB | glTF v{version}")
    print(f"Meshes: {len(gltf.get('meshes', []))} | Materials: {len(gltf.get('materials', []))} | Images: {len(gltf.get('images', []))}")
    for idx, mat in enumerate(gltf.get("materials", [])):
        pbr = mat.get("pbrMetallicRoughness", {})
        has_bc = "baseColorTexture" in pbr
        has_mr = "metallicRoughnessTexture" in pbr
        has_nor = "normalTexture" in mat
        has_occ = "occlusionTexture" in mat
        has_em = "emissiveTexture" in mat or "emissiveFactor" in mat
        print(f"  Mat[{idx}] {mat.get('name')}: BC={has_bc} MR={has_mr} NOR={has_nor} OCC={has_occ} EM={has_em}")

    scene = trimesh.load(str(path), force="scene")
    total_tris = 0
    total_verts = 0
    for name, geom in scene.geometry.items():
        tris = len(geom.faces)
        verts = len(geom.vertices)
        total_tris += tris
        total_verts += verts
        bmin, bmax = geom.bounds
        print(f"  Geom {name}: tris={tris}, verts={verts}, min={bmin.round(3)}, max={bmax.round(3)}")
    bmin, bmax = scene.bounds
    print(f"TOTAL: tris={total_tris}, verts={total_verts}")
    print(f"SCENE BOUNDS (Y-up): X=[{bmin[0]:.2f}, {bmax[0]:.2f}], Y=[{bmin[1]:.2f}, {bmax[1]:.2f}], Z=[{bmin[2]:.2f}, {bmax[2]:.2f}]")


if __name__ == "__main__":
    inspect_glb(GLB_PATH)
