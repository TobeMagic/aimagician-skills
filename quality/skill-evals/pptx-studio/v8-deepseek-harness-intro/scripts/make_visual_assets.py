#!/usr/bin/env python3
"""Crop stage illustrations and draw a consistent 2px linear icon family."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
STILLS = ROOT / "style-gen" / "out"
OUT_ICONS = ROOT / "assets" / "icons"
OUT_ART = ROOT / "assets" / "illustrations"
CANVAS = np.array([0xF7, 0xF8, 0xFA], dtype=float)

CROPS = {
    "ch01": ("style-1920-ch01.png", (8, 430, 740, 1008)),
    "ch02": ("style-1920-p06.png", (8, 430, 740, 1008)),
    "ch03": ("style-1920-p12.png", (8, 420, 760, 1008)),
    "toc-nodes": ("style-1920-toc.png", (1140, 160, 1900, 990)),
    "close-hub": ("style-1920-p15.png", (1220, 140, 1900, 980)),
}


def cutout(src: Path, box: tuple[int, int, int, int], dest: Path) -> None:
    im = Image.open(src).convert("RGBA").crop(box)
    arr = np.array(im)
    rgb = arr[:, :, :3].astype(float)
    dist = np.linalg.norm(rgb - CANVAS, axis=2)
    alpha = np.clip((dist - 10) * 8, 0, 255).astype(np.uint8)
    arr[:, :, 3] = np.minimum(arr[:, :, 3], alpha)
    Image.fromarray(arr, "RGBA").save(dest)


def crop_wordmark() -> None:
    im = Image.open(ROOT / "assets" / "brand-wordmark.png").convert("RGBA")
    a = np.array(im)
    rgb = a[:, :, :3].astype(float)
    # punch out paper/gray padding so the lockup sits on the canvas
    gray = np.array([249, 250, 251], dtype=float)
    dist = np.linalg.norm(rgb - gray, axis=2)
    paper = np.linalg.norm(rgb - np.array([247, 248, 250], dtype=float), axis=2)
    a[:, :, 3] = np.where((dist < 18) | (paper < 14), 0, a[:, :, 3])
    ys, xs = np.where(a[:, :, 3] > 12)
    pad = 2
    box = (
        max(0, int(xs.min()) - pad),
        max(0, int(ys.min()) - pad),
        min(im.width, int(xs.max()) + 1 + pad),
        min(im.height, int(ys.max()) + 1 + pad),
    )
    dest = ROOT / "assets" / "brand-wordmark-tight.png"
    Image.fromarray(a, "RGBA").crop(box).save(dest)
    print("wordmark", box, dest)


def stroke_icon(draw: ImageDraw.ImageDraw, color, w: int = 7) -> dict:
    return {"fill": None, "outline": color, "width": w}


def draw_icon(name: str, color: tuple[int, int, int, int]) -> Image.Image:
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, w = color, 7
    # inset frame
    m = 22

    def line(*pts):
        xy = list(pts) if pts and not isinstance(pts[0], (int, float)) else [pts]
        if len(pts) == 1 and isinstance(pts[0], tuple) and len(pts[0]) > 2 and not isinstance(pts[0][0], tuple):
            flat = pts[0]
            xy = [(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]
        d.line(xy, fill=c, width=w, joint="curve")

    def oval(box):
        d.ellipse(box, outline=c, width=w)

    def rect(box, r=12):
        d.rounded_rectangle(box, radius=r, outline=c, width=w)

    if name == "chip":
        rect((36, 36, 92, 92), 10)
        line((36, 64, 22, 64))
        line((92, 64, 106, 64))
        line((64, 36, 64, 22))
        line((64, 92, 64, 106))
        rect((48, 48, 80, 80), 4)
    elif name == "wrench":
        oval((28, 28, 58, 58))
        line((52, 52, 98, 98))
        line((88, 88, 104, 72))
        line((72, 104, 88, 104))
    elif name == "puzzle":
        rect((34, 46, 94, 98), 8)
        oval((52, 22, 76, 50))
        oval((86, 56, 110, 80))
    elif name == "folder":
        d.polygon([(24, 48), (24, 100), (104, 100), (104, 52), (70, 52), (62, 36), (24, 36)], outline=c, width=w)
    elif name == "cube":
        d.polygon([(64, 24), (104, 46), (64, 68), (24, 46)], outline=c, width=w)
        line((24, 46, 24, 86, 64, 108))
        line((104, 46, 104, 86, 64, 108))
        line((64, 68, 64, 108))
    elif name == "database":
        oval((30, 28, 98, 52))
        line((30, 40, 30, 88))
        line((98, 40, 98, 88))
        oval((30, 76, 98, 100))
        d.arc((30, 50, 98, 74), 0, 180, fill=c, width=w)
    elif name == "monitor":
        rect((24, 28, 104, 84), 8)
        line((48, 84, 48, 100, 80, 100, 80, 84))
        line((40, 108, 88, 108))
    elif name == "chat":
        rect((24, 28, 104, 84), 16)
        d.polygon([(44, 84), (36, 108), (64, 84)], outline=c, width=w)
    elif name == "loop":
        d.arc((28, 28, 100, 100), 30, 300, fill=c, width=w)
        d.polygon([(96, 28), (108, 48), (84, 48)], fill=c)
    elif name == "clock":
        oval((24, 24, 104, 104))
        line((64, 64, 64, 42))
        line((64, 64, 86, 64))
    elif name == "check":
        oval((22, 22, 106, 106))
        line((40, 66, 56, 84, 90, 46))
    elif name == "terminal":
        rect((24, 32, 104, 96), 8)
        line((40, 52, 56, 64, 40, 76))
        line((64, 80, 88, 80))
    elif name == "layers":
        d.polygon([(64, 24), (104, 44), (64, 64), (24, 44)], outline=c, width=w)
        d.polygon([(24, 56), (64, 76), (104, 56)], outline=c, width=w)
        d.polygon([(24, 72), (64, 92), (104, 72), (104, 88), (64, 108), (24, 88)], outline=c, width=w)
    elif name == "globe":
        oval((24, 24, 104, 104))
        d.arc((40, 24, 88, 104), 270, 90, fill=c, width=w)
        d.arc((40, 24, 88, 104), 90, 270, fill=c, width=w)
        line((24, 64, 104, 64))
    elif name == "shield":
        d.polygon([(64, 20), (104, 36), (96, 84), (64, 108), (32, 84), (24, 36)], outline=c, width=w)
        line((52, 66, 62, 80, 84, 48))
    elif name == "warning":
        d.polygon([(64, 22), (108, 104), (20, 104)], outline=c, width=w)
        line((64, 46, 64, 74))
        oval((60, 84, 68, 92))
    elif name == "play":
        oval((22, 22, 106, 106))
        d.polygon([(52, 42), (92, 64), (52, 86)], outline=c, width=w)
    elif name == "gear":
        oval((44, 44, 84, 84))
        for ang in range(0, 360, 45):
            import math
            r0, r1 = 28, 52
            x0 = 64 + r0 * math.cos(math.radians(ang))
            y0 = 64 + r0 * math.sin(math.radians(ang))
            x1 = 64 + r1 * math.cos(math.radians(ang))
            y1 = 64 + r1 * math.sin(math.radians(ang))
            line((x0, y0, x1, y1))
    elif name == "doc":
        d.polygon([(40, 20), (84, 20), (104, 40), (104, 108), (40, 108)], outline=c, width=w)
        line((84, 20, 84, 40, 104, 40))
        line((52, 60, 92, 60))
        line((52, 76, 92, 76))
        line((52, 92, 80, 92))
    elif name == "eye":
        d.arc((20, 40, 108, 88), 0, 180, fill=c, width=w)
        d.arc((20, 40, 108, 88), 180, 360, fill=c, width=w)
        oval((52, 50, 76, 74))
    elif name == "user":
        oval((44, 24, 84, 64))
        d.arc((28, 64, 100, 116), 200, 340, fill=c, width=w)
    elif name == "cloud":
        oval((28, 48, 72, 88))
        oval((52, 36, 100, 84))
        line((36, 88, 92, 88))
    elif name == "tag":
        d.polygon([(24, 44), (72, 24), (108, 60), (72, 96), (24, 76)], outline=c, width=w)
        oval((40, 48, 56, 64))
    elif name == "arrows":
        d.arc((28, 28, 100, 100), 40, 200, fill=c, width=w)
        d.arc((28, 28, 100, 100), 220, 20, fill=c, width=w)
        d.polygon([(96, 28), (112, 40), (88, 48)], fill=c)
        d.polygon([(32, 100), (16, 88), (40, 80)], fill=c)
    elif name == "notebook":
        rect((36, 24, 100, 104), 8)
        line((36, 24, 36, 104))
        line((52, 24, 52, 104))
        line((56, 48, 88, 48))
        line((56, 68, 88, 68))
    elif name == "package":
        rect((32, 44, 96, 104), 6)
        d.polygon([(32, 44), (64, 24), (96, 44)], outline=c, width=w)
        line((64, 24, 64, 104))
    elif name == "link":
        d.arc((24, 44, 72, 84), 90, 270, fill=c, width=w)
        d.arc((56, 44, 104, 84), 270, 90, fill=c, width=w)
        line((52, 64, 76, 64))
    elif name == "code":
        line((48, 40, 28, 64, 48, 88))
        line((80, 40, 100, 64, 80, 88))
    else:
        oval((28, 28, 100, 100))
    return im


def make_icons() -> None:
    OUT_ICONS.mkdir(parents=True, exist_ok=True)
    names = [
        "chip", "wrench", "puzzle", "folder", "cube", "database", "monitor",
        "chat", "loop", "clock", "check", "terminal", "layers", "globe",
        "shield", "warning", "play", "gear", "doc", "eye", "user", "cloud",
        "tag", "arrows", "notebook", "package", "link", "code",
    ]
    for name in names:
        for suffix, color in (("white", (255, 255, 255, 255)), ("navy", (0x27, 0x3B, 0x78, 255)), ("blue", (0x4D, 0x6B, 0xFE, 255)), ("gold", (0x9A, 0x6A, 0x16, 255))):
            draw_icon(name, color).save(OUT_ICONS / f"{name}-{suffix}.png")
    print("icons", len(list(OUT_ICONS.glob("*.png"))))


def make_crops() -> None:
    OUT_ART.mkdir(parents=True, exist_ok=True)
    for key, (name, box) in CROPS.items():
        dest = OUT_ART / f"{key}.png"
        cutout(STILLS / name, box, dest)
        print("crop", key, dest, Image.open(dest).size)


if __name__ == "__main__":
    crop_wordmark()
    make_icons()
    make_crops()
