"""Generate 2048x2048 stylized PBR textures (BaseColor, Normal, ORM) for stage_weldyn_courtyard.

Combines CC0 Poly Haven micro-surface maps with stylized Wesnoth architectural
patterns, strict 30-220 sRGB clamping, and FGC Value Blocking (ADR-001 / ADR-004).
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"d:\dev\wesnoth-fighters")
RAW_DIR = ROOT / "assets_pipeline" / "raw_sources" / "polyhaven"
OUT_DIR = ROOT / "assets_pipeline" / "textures" / "stage_weldyn_courtyard"
SIZE = 2048


def load_gray(path: Path, blur: float = 0.0) -> np.ndarray:
    img = Image.open(path).convert("L").resize((SIZE, SIZE), Image.Resampling.BILINEAR)
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur))
    return np.asarray(img, dtype=np.float32) / 255.0


def load_normal(path: Path, strength: float = 0.35, blur: float = 0.8) -> np.ndarray:
    img = Image.open(path).convert("RGB").resize((SIZE, SIZE), Image.Resampling.BILINEAR)
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur))
    arr = np.asarray(img, dtype=np.float32) / 255.0 * 2.0 - 1.0
    arr[..., 0] *= strength
    arr[..., 1] *= strength
    arr[..., 2] = np.clip(arr[..., 2], 0.1, 1.0)
    norm = np.linalg.norm(arr, axis=-1, keepdims=True)
    return arr / np.maximum(norm, 1e-6)


def height_to_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    # OpenGL tangent space: +X right, +Y up (image y goes down -> flip dy)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(height)
    vec = np.stack([nx, ny, nz], axis=-1)
    norm = np.linalg.norm(vec, axis=-1, keepdims=True)
    return vec / np.maximum(norm, 1e-6)


def blend_normals(n1: np.ndarray, n2: np.ndarray) -> np.ndarray:
    # Whiteout normal blend
    vec = np.stack([n1[..., 0] + n2[..., 0], n1[..., 1] + n2[..., 1], n1[..., 2] * n2[..., 2]], axis=-1)
    norm = np.linalg.norm(vec, axis=-1, keepdims=True)
    return vec / np.maximum(norm, 1e-6)


def save_pbr_set(name: str, base_rgb: np.ndarray, normal_vec: np.ndarray, ao: np.ndarray, rough: np.ndarray, metal: np.ndarray) -> None:
    # Enforce 30-220 sRGB clamp on BaseColor per Art Direction Bible v1.1
    albedo = np.clip(base_rgb, 30.0, 220.0).astype(np.uint8)
    Image.fromarray(albedo, mode="RGB").save(OUT_DIR / f"{name}_BaseColor.png", compress_level=9)

    nor_u8 = np.clip((normal_vec * 0.5 + 0.5) * 255.0, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(nor_u8, mode="RGB").save(OUT_DIR / f"{name}_Normal.png", compress_level=9)

    orm = np.stack([
        np.clip(ao * 255.0, 0.0, 255.0),
        np.clip(rough * 255.0, 0.0, 255.0),
        np.clip(metal * 255.0, 0.0, 255.0),
    ], axis=-1).astype(np.uint8)
    Image.fromarray(orm, mode="RGB").save(OUT_DIR / f"{name}_ORM.png", compress_level=9)
    print(f"Saved {name} 2048x2048 PBR set.")


def hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], dtype=np.float32)


def build_floor_limestone() -> None:
    """Plan 0: Royal Weldyn limestone flagstones (#8C8881, <= +/-8% joint contrast)."""
    ph_diff = load_gray(RAW_DIR / "stone_tiles_02_Diffuse_2k.jpg", blur=2.0)
    ph_rough = load_gray(RAW_DIR / "stone_tiles_02_Rough_2k.jpg", blur=2.0)
    ph_ao = load_gray(RAW_DIR / "stone_tiles_02_AO_2k.jpg", blur=1.5)
    ph_nor = load_normal(RAW_DIR / "stone_tiles_02_nor_gl_2k.png", strength=0.22, blur=1.2)

    # Create clean 4x4 ashlar staggered limestone blocks + subtle inner bevels
    h_img = Image.new("L", (SIZE, SIZE), 235)
    val_img = Image.new("L", (SIZE, SIZE), 128)
    draw_h = ImageDraw.Draw(h_img)
    draw_v = ImageDraw.Draw(val_img)

    rows = 4
    cols = 4
    row_h = SIZE // rows
    col_w = SIZE // cols
    rng = np.random.default_rng(42)

    for r in range(rows):
        offset = (col_w // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * col_w + offset
            y0 = r * row_h
            x1 = x0 + col_w
            y1 = y0 + row_h
            slab_tone = int(128 + rng.integers(-8, 9))
            draw_v.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], fill=slab_tone)
            # Mortar groove
            draw_h.rectangle([x0, y0, x1, y1], outline=120, width=8)
            # Inner engraved royal border line inside each slab
            draw_h.rectangle([x0 + 26, y0 + 26, x1 - 26, y1 - 26], outline=195, width=3)

    h_arr = np.asarray(h_img.filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32) / 255.0
    v_arr = (np.asarray(val_img.filter(ImageFilter.GaussianBlur(2.0)), dtype=np.float32) - 128.0) / 128.0

    base = hex_rgb("#8C8881")  # (140, 136, 129)
    # Subtle micro-grain from Poly Haven without noisy speckles
    grain = (ph_diff - ph_diff.mean()) * 14.0
    mortar_mask = np.clip((h_arr - 0.55) / 0.37, 0.0, 1.0)
    rgb = base[None, None, :] * (0.91 + 0.09 * mortar_mask[..., None])
    rgb += v_arr[..., None] * 6.0 + grain[..., None]

    # Subtle warm/cool mineral tint
    rgb[..., 0] += v_arr * 1.5
    rgb[..., 2] -= v_arr * 1.5

    nor_arch = height_to_normal(h_arr, strength=2.6)
    nor = blend_normals(nor_arch, ph_nor)

    ao = np.clip(0.84 + 0.16 * mortar_mask * (0.85 + 0.15 * ph_ao), 0.72, 1.0)
    rough = np.clip(0.79 + 0.06 * ph_rough + 0.04 * (1.0 - mortar_mask), 0.78, 0.86)
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("floor_limestone", rgb, nor, ao, rough, metal)


def build_mid_stone_carved() -> None:
    """Plan 1: Carved masonry for balustrade, columns & gothic arches (#696763)."""
    ph_diff = load_gray(RAW_DIR / "castle_brick_01_Diffuse_2k.jpg", blur=2.2)
    ph_rough = load_gray(RAW_DIR / "castle_brick_01_Rough_2k.jpg", blur=2.0)
    ph_ao = load_gray(RAW_DIR / "castle_brick_01_AO_2k.jpg", blur=1.5)
    ph_nor = load_normal(RAW_DIR / "castle_brick_01_nor_gl_2k.png", strength=0.28, blur=1.2)

    h_img = Image.new("L", (SIZE, SIZE), 230)
    draw_h = ImageDraw.Draw(h_img)
    # Architectural courses + vertical fluting bands
    for y in range(0, SIZE, 256):
        draw_h.line([(0, y), (SIZE, y)], fill=130, width=8)
    for y in range(0, SIZE, 512):
        for x in range(0, SIZE, 512):
            draw_h.rectangle([x + 24, y + 24, x + 488, y + 232], outline=185, width=4)
            draw_h.rectangle([x + 280, y + 280, x + 488, y + 488], outline=185, width=4)

    h_arr = np.asarray(h_img.filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32) / 255.0
    base = hex_rgb("#696763")
    grain = (ph_diff - ph_diff.mean()) * 16.0
    mortar = np.clip((h_arr - 0.55) / 0.35, 0.0, 1.0)
    rgb = base[None, None, :] * (0.84 + 0.16 * mortar[..., None]) + grain[..., None]

    nor = blend_normals(height_to_normal(h_arr, strength=2.8), ph_nor)
    ao = np.clip(0.78 + 0.22 * mortar * (0.75 + 0.25 * ph_ao), 0.65, 1.0)
    rough = np.clip(0.82 + 0.06 * ph_rough, 0.80, 0.90)
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("mid_stone_carved", rgb, nor, ao, rough, metal)


def build_wrought_iron_gold() -> None:
    """Plan 1 & Inlay Trim: Forged iron (#2B2D30/#32353A) lower 75% + Royal Gold (#D4AF37) upper 25%."""
    ph_diff = load_gray(RAW_DIR / "metal_plate_Diffuse_2k.jpg", blur=1.5)
    ph_rough = load_gray(RAW_DIR / "metal_plate_Rough_2k.jpg", blur=1.5)
    ph_ao = load_gray(RAW_DIR / "metal_plate_AO_2k.jpg", blur=1.2)
    ph_nor = load_normal(RAW_DIR / "metal_plate_nor_gl_2k.png", strength=0.32, blur=1.0)

    # UV V=0..0.75 (bottom of image: y in [512, 2048]) = Forged Iron
    # UV V=0.75..1.0 (top of image: y in [0, 512]) = Royal Gold trim
    iron_col = hex_rgb("#32353A")
    gold_col = hex_rgb("#D4AF37")

    rgb = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    rough = np.zeros((SIZE, SIZE), dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)

    split_y = SIZE // 4  # top 25% is V in [0.75, 1.0]
    grain = (ph_diff - ph_diff.mean()) * 18.0

    # Gold band (top)
    rgb[:split_y] = gold_col[None, None, :] + grain[:split_y, :, None] * 0.5
    rough[:split_y] = np.clip(0.22 + 0.06 * ph_rough[:split_y], 0.18, 0.30)
    metal[:split_y] = 0.94

    # Wrought iron band (bottom)
    rgb[split_y:] = iron_col[None, None, :] + grain[split_y:, :, None] * 0.65
    rough[split_y:] = np.clip(0.45 + 0.08 * ph_rough[split_y:], 0.38, 0.55)
    metal[split_y:] = 0.86

    # Rivet & hammered trim relief height
    h_img = Image.new("L", (SIZE, SIZE), 180)
    draw_h = ImageDraw.Draw(h_img)
    for x in range(64, SIZE, 128):
        draw_h.ellipse([x - 14, split_y + 40, x + 14, split_y + 68], fill=240)
        draw_h.ellipse([x - 14, SIZE - 68, x + 14, SIZE - 40], fill=240)
    draw_h.rectangle([0, 220, SIZE, 270], fill=235)
    h_arr = np.asarray(h_img.filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32) / 255.0

    nor = blend_normals(height_to_normal(h_arr, strength=2.4), ph_nor)
    ao = np.clip(0.82 + 0.18 * ph_ao, 0.70, 1.0)
    save_pbr_set("wrought_iron_gold", rgb, nor, ao, rough, metal)


def build_royal_banner() -> None:
    """Plan 1: Royal Weldyn Banner (#1E3F7A blue cloth + #D4AF37 gold Scepter/Crown crest)."""
    ph_rough = load_gray(RAW_DIR / "rough_linen_Rough_2k.jpg", blur=1.5)
    ph_ao = load_gray(RAW_DIR / "rough_linen_AO_2k.jpg", blur=1.2)
    ph_nor = load_normal(RAW_DIR / "rough_linen_nor_gl_2k.png", strength=0.30, blur=1.0)

    blue = hex_rgb("#1E3F7A")
    gold = hex_rgb("#D4AF37")
    crimson = hex_rgb("#8C2318")

    # Draw crisp heraldic banner mask
    cloth_img = Image.new("RGB", (SIZE, SIZE), tuple(blue.astype(int)))
    gold_mask_img = Image.new("L", (SIZE, SIZE), 0)
    h_img = Image.new("L", (SIZE, SIZE), 128)

    dc = ImageDraw.Draw(cloth_img)
    dg = ImageDraw.Draw(gold_mask_img)
    dh = ImageDraw.Draw(h_img)

    # Vertical fold shading in heightfield
    xs = np.linspace(0, 6 * np.pi, SIZE)
    fold = (np.sin(xs) * 0.5 + 0.5) * 35.0
    h_arr_base = np.tile(fold[None, :], (SIZE, 1)) + 115.0
    h_img = Image.fromarray(np.clip(h_arr_base, 0, 255).astype(np.uint8), mode="L")
    dh = ImageDraw.Draw(h_img)

    # Gold outer border & trim bars
    for pad, w in [(48, 36), (112, 14)]:
        dc.rectangle([pad, pad, SIZE - pad, SIZE - pad], outline=tuple(gold.astype(int)), width=w)
        dg.rectangle([pad, pad, SIZE - pad, SIZE - pad], outline=255, width=w)
        dh.rectangle([pad, pad, SIZE - pad, SIZE - pad], outline=220, width=w)

    # Stylized Wesnoth Crown + Scepter of Fire emblem in center
    cx, cy = SIZE // 2, int(SIZE * 0.44)
    # Shield / medallion backing
    dc.polygon([(cx, cy - 340), (cx + 260, cy - 160), (cx + 210, cy + 200), (cx, cy + 380), (cx - 210, cy + 200), (cx - 260, cy - 160)],
               fill=(22, 46, 92), outline=tuple(gold.astype(int)))
    dg.polygon([(cx, cy - 340), (cx + 260, cy - 160), (cx + 210, cy + 200), (cx, cy + 380), (cx - 210, cy + 200), (cx - 260, cy - 160)],
               outline=255, width=22)
    dc.polygon([(cx, cy - 340), (cx + 260, cy - 160), (cx + 210, cy + 200), (cx, cy + 380), (cx - 210, cy + 200), (cx - 260, cy - 160)],
               outline=tuple(gold.astype(int)), width=22)

    # Crown silhouette (3 peaks)
    crown_pts = [
        (cx - 170, cy - 170), (cx - 190, cy - 290), (cx - 85, cy - 220),
        (cx, cy - 330), (cx + 85, cy - 220), (cx + 190, cy - 290),
        (cx + 170, cy - 170)
    ]
    dc.polygon(crown_pts, fill=tuple(gold.astype(int)))
    dg.polygon(crown_pts, fill=255)
    dh.polygon(crown_pts, fill=235)

    # Scepter shaft + flaming head
    dc.rectangle([cx - 18, cy - 130, cx + 18, cy + 310], fill=tuple(gold.astype(int)))
    dg.rectangle([cx - 18, cy - 130, cx + 18, cy + 310], fill=255)
    dh.rectangle([cx - 18, cy - 130, cx + 18, cy + 310], fill=235)

    # Scepter of Fire ruby core
    dc.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=tuple(crimson.astype(int)), outline=tuple(gold.astype(int)), width=14)
    dg.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], outline=255, width=14)
    dh.ellipse([cx - 64, cy - 64, cx + 64, cy + 64], fill=245)

    # Ray spikes
    for ang_deg in range(0, 360, 45):
        ang = np.deg2rad(ang_deg)
        x2 = int(cx + np.cos(ang) * 140)
        y2 = int(cy + np.sin(ang) * 140)
        dc.line([(cx, cy), (x2, y2)], fill=tuple(gold.astype(int)), width=12)
        dg.line([(cx, cy), (x2, y2)], fill=255, width=12)

    rgb = np.asarray(cloth_img, dtype=np.float32)
    gold_m = np.asarray(gold_mask_img.filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32) / 255.0
    h_arr = np.asarray(h_img.filter(ImageFilter.GaussianBlur(1.8)), dtype=np.float32) / 255.0

    nor = blend_normals(height_to_normal(h_arr, strength=2.0), ph_nor)
    ao = np.clip(0.80 + 0.20 * ph_ao * (0.7 + 0.3 * h_arr), 0.65, 1.0)
    rough = np.clip(0.78 * (1.0 - gold_m) + 0.28 * gold_m + 0.04 * (ph_rough - 0.5), 0.22, 0.86)
    metal = np.clip(gold_m * 0.90, 0.0, 0.92)
    save_pbr_set("royal_banner", rgb, nor, ao, rough, metal)


def build_bg_citadel_ramparts() -> None:
    """Plan 2: Desaturated dusk citadel stone (#3B4454 to #525C6E) for FGC silhouette pop."""
    ph_diff = load_gray(RAW_DIR / "castle_brick_01_Diffuse_2k.jpg", blur=4.5)
    ph_ao = load_gray(RAW_DIR / "castle_brick_01_AO_2k.jpg", blur=4.0)
    ph_nor = load_normal(RAW_DIR / "castle_brick_01_nor_gl_2k.png", strength=0.14, blur=2.5)

    h_img = Image.new("L", (SIZE, SIZE), 210)
    draw_h = ImageDraw.Draw(h_img)
    for r in range(8):
        y = r * 256
        draw_h.line([(0, y), (SIZE, y)], fill=150, width=6)
        off = 128 if r % 2 else 0
        for x in range(off, SIZE, 256):
            draw_h.line([(x, y), (x, y + 256)], fill=150, width=6)

    h_arr = np.asarray(h_img.filter(ImageFilter.GaussianBlur(2.5)), dtype=np.float32) / 255.0
    dark_slate = hex_rgb("#3B4454")
    mid_slate = hex_rgb("#525C6E")
    # Compressed tonal range + desaturated value blocking
    blend_t = np.clip(0.35 + 0.30 * (ph_diff - 0.5) + 0.25 * (h_arr - 0.5), 0.0, 1.0)
    rgb = dark_slate[None, None, :] * (1.0 - blend_t[..., None]) + mid_slate[None, None, :] * blend_t[..., None]

    nor = blend_normals(height_to_normal(h_arr, strength=1.2), ph_nor)
    ao = np.clip(0.82 + 0.18 * ph_ao, 0.72, 1.0)
    rough = np.full((SIZE, SIZE), 0.90, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("bg_citadel_ramparts", rgb, nor, ao, rough, metal)


def build_brazier_embers() -> None:
    """Plan 1: Glowing ember coal bed & vertical flame gradient (#FF6A00 -> #FF9A1F -> #FFD86B)."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
    # UV.y (V = 1.0 - yy): 0.0 at base (bottom of texture) -> 1.0 at tip (top of texture)
    v_uv = 1.0 - yy
    wisp = 0.055 * np.sin(xx * 28.0 + np.cos(yy * 18.0) * 2.2) * np.sin(v_uv * np.pi)
    t_grad = np.clip(v_uv + wisp, 0.0, 1.0)

    base_amber = hex_rgb("#FF6A00")
    mid_orange = hex_rgb("#FF9A1F")
    tip_gold = hex_rgb("#FFD86B")

    t_low = np.clip(t_grad / 0.50, 0.0, 1.0)[..., None]
    t_high = np.clip((t_grad - 0.50) / 0.50, 0.0, 1.0)[..., None]
    rgb = np.where(
        t_grad[..., None] < 0.50,
        base_amber[None, None, :] * (1.0 - t_low) + mid_orange[None, None, :] * t_low,
        mid_orange[None, None, :] * (1.0 - t_high) + tip_gold[None, None, :] * t_high,
    )

    wave = 0.5 + 0.5 * np.sin(xx * 24.0 + np.cos(yy * 20.0) * 2.4) * np.cos(yy * 22.0)
    nor = height_to_normal(wave, strength=1.2)
    ao = np.clip(0.75 + 0.25 * t_grad, 0.70, 1.0)
    rough = np.full((SIZE, SIZE), 0.75, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)
    save_pbr_set("brazier_embers", rgb, nor, ao, rough, metal)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_floor_limestone()
    build_mid_stone_carved()
    build_wrought_iron_gold()
    build_royal_banner()
    build_bg_citadel_ramparts()
    build_brazier_embers()
    print("All 6 PBR 2048x2048 texture sets generated in", OUT_DIR)


if __name__ == "__main__":
    main()
