#!/usr/bin/env python3
"""
Génération High-Poly IA-to-3D via Microsoft TRELLIS.2 (MIT, Cloud HF ZeroGPU).
Conforme ADR-002 (0 Go VRAM locale, caches redirigés sur D:).
"""
import os
import shutil
from pathlib import Path
from PIL import Image

CACHE_ROOT = Path(r"D:\dev\wesnoth-fighters\.cache")
os.environ["HF_HOME"] = str(CACHE_ROOT / "hf")
os.environ["TEMP"] = str(CACHE_ROOT / "tmp")
os.environ["TMP"] = str(CACHE_ROOT / "tmp")
(CACHE_ROOT / "hf").mkdir(parents=True, exist_ok=True)
(CACHE_ROOT / "tmp").mkdir(parents=True, exist_ok=True)

from gradio_client import Client, handle_file

ROOT = Path(r"D:\dev\wesnoth-fighters")
CONCEPTS_DIR = ROOT / "assets_pipeline" / "concepts"
HIGHPOLY_DIR = ROOT / "assets_pipeline" / "sculpted_highpoly"
HIGHPOLY_DIR.mkdir(parents=True, exist_ok=True)

TARGETS = [
    {
        "name": "swordsman_weldyn",
        "concept": CONCEPTS_DIR / "CONCEPT_2D_SWORDSMAN_WELDYN_APOSE.png",
        "crop": (40, 20, 760, 1060),
        "out_glb": HIGHPOLY_DIR / "trellis2_swordsman_weldyn_highpoly.glb",
        "seed": 42,
    },
    {
        "name": "grunt_northerner",
        "concept": CONCEPTS_DIR / "CONCEPT_2D_GRUNT_NORTHERNER_APOSE.png",
        "crop": (30, 20, 750, 1060),
        "out_glb": HIGHPOLY_DIR / "trellis2_grunt_northerner_highpoly.glb",
        "seed": 77,
    },
]


def main():
    client = Client("https://microsoft-trellis-2.hf.space", verbose=True)
    for item in TARGETS:
        crop_path = HIGHPOLY_DIR / f"{item['name']}_front_raw.png"
        im = Image.open(item["concept"]).crop(item["crop"])
        im.save(crop_path)
        print(f"[{item['name']}] Calling /start_session + /preprocess_image...")
        client.predict(api_name="/start_session")
        prep = client.predict(input=handle_file(str(crop_path)), api_name="/preprocess_image")
        prep_path = prep["path"] if isinstance(prep, dict) else str(prep)
        print(f"[{item['name']}] Preprocessed -> {prep_path}")
        shutil.copy2(prep_path, HIGHPOLY_DIR / f"{item['name']}_preprocessed.png")

        print(f"[{item['name']}] Calling /image_to_3d (1024)...")
        client.predict(
            image=handle_file(prep_path),
            seed=item["seed"],
            resolution="1024",
            ss_guidance_strength=7.5,
            ss_guidance_rescale=0.7,
            ss_sampling_steps=12,
            ss_rescale_t=5.0,
            shape_slat_guidance_strength=7.5,
            shape_slat_guidance_rescale=0.5,
            shape_slat_sampling_steps=12,
            shape_slat_rescale_t=3.0,
            tex_slat_guidance_strength=1.0,
            tex_slat_guidance_rescale=0.0,
            tex_slat_sampling_steps=12,
            tex_slat_rescale_t=3.0,
            api_name="/image_to_3d",
        )
        print(f"[{item['name']}] Calling /extract_glb (120000 tris, 2048px)...")
        extracted, downloaded = client.predict(
            decimation_target=120000,
            texture_size=2048,
            api_name="/extract_glb",
        )
        glb_src = downloaded if isinstance(downloaded, str) and Path(downloaded).exists() else extracted
        shutil.copy2(glb_src, item["out_glb"])
        print(f"[{item['name']}] SAVED -> {item['out_glb']} ({item['out_glb'].stat().st_size} bytes)")


if __name__ == "__main__":
    main()
