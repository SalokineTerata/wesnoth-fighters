#!/usr/bin/env python3
"""
Génère les masques héraldiques (Sceptre de Feu de Weldyn) et peintures claniques/cicatrices
pour projection PBR propre dans Blender Cycles.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(r"D:\dev\wesnoth-fighters\assets_pipeline\sculpted_highpoly\decals")
OUT.mkdir(parents=True, exist_ok=True)


def make_sceptre_crest():
    # Transparent RGBA emblem for chest/tabard front projection (512x512)
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    gold = (212, 175, 55, 255)
    ruby = (166, 28, 36, 255)
    dark_gold = (158, 124, 34, 255)

    cx, cy = 256, 256
    # Outer diamond/shield heraldic frame
    d.polygon([(cx, 48), (416, 170), (356, 420), (cx, 476), (156, 420), (96, 170)], outline=gold, width=16)
    # Royal Crown top (3 spikes)
    d.polygon([(176, 130), (192, 76), (226, 114), (256, 58), (286, 114), (320, 76), (336, 130)], fill=gold, outline=dark_gold)
    # Sceptre shaft
    d.rectangle([cx - 10, 145, cx + 10, 425], fill=gold, outline=dark_gold)
    # Sceptre cross-wings / flame rays
    for angle_pts in [
        [(cx, 178), (cx - 95, 145), (cx - 65, 200)],
        [(cx, 178), (cx + 95, 145), (cx + 65, 200)],
        [(cx, 222), (cx - 72, 215), (cx - 48, 252)],
        [(cx, 222), (cx + 72, 215), (cx + 48, 252)],
    ]:
        d.polygon(angle_pts, fill=gold)
    # Ruby gem of Fire at center of sceptre
    d.polygon([(cx, 142), (cx + 34, 186), (cx, 232), (cx - 34, 186)], fill=ruby, outline=gold)
    # Pommel base
    d.polygon([(cx, 405), (cx + 26, 434), (cx, 456), (cx - 26, 434)], fill=gold)
    im.save(OUT / "sceptre_of_fire_crest.png")
    print("Saved:", OUT / "sceptre_of_fire_crest.png")


def make_orc_warpaint():
    # Crimson warpaint stripes + pale scar lines (512x512 RGBA)
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    crimson = (140, 35, 24, 240)
    # Bold jagged diagonal clan stripes across chest/shoulder
    d.polygon([(60, 120), (240, 210), (225, 248), (45, 158)], fill=crimson)
    d.polygon([(80, 195), (275, 295), (260, 330), (65, 230)], fill=crimson)
    d.polygon([(310, 95), (455, 175), (440, 212), (295, 132)], fill=crimson)
    # Hand/claw slash marks
    for dx in (0, 28, 56):
        d.polygon([(140 + dx, 310), (195 + dx, 435), (178 + dx, 442), (123 + dx, 317)], fill=crimson)
    im = im.filter(ImageFilter.GaussianBlur(radius=1.2))
    im.save(OUT / "orc_crimson_warpaint.png")
    print("Saved:", OUT / "orc_crimson_warpaint.png")


if __name__ == "__main__":
    make_sceptre_crest()
    make_orc_warpaint()
