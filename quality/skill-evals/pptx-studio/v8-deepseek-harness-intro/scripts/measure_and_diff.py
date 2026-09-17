#!/usr/bin/env python3
"""Measure still ink boxes and diff proofs vs stills."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops

ROOT = Path(__file__).resolve().parents[1]
STILL = ROOT / "style-gen" / "out"
PROOF = ROOT / "out" / "proofs"
OUT = ROOT / "out" / "qa"

FILES = [
    "style-1920-cover.png",
    "style-1920-toc.png",
    "style-1920-ch01.png",
    "style-1920-architecture.png",
    "style-1920-p05.png",
    "style-1920-p06.png",
    "style-1920-p07.png",
    "style-1920-p08.png",
    "style-1920-p09.png",
    "style-1920-p10.png",
    "style-1920-p11.png",
    "style-1920-p12.png",
    "style-1920-p13.png",
    "style-1920-p14.png",
    "style-1920-p15.png",
]

CANVAS = np.array([0xF7, 0xF8, 0xFA], dtype=np.int16)
NAVY = np.array([0x27, 0x3B, 0x78], dtype=np.int16)
BLUE = np.array([0x4D, 0x6B, 0xFE], dtype=np.int16)


def load1920(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.Resampling.LANCZOS)
    return im


def ink_mask(arr, canvas_thr=18, navy_thr=28):
    d_c = np.abs(arr.astype(np.int16) - CANVAS).max(axis=2)
    d_n = np.abs(arr.astype(np.int16) - NAVY).max(axis=2)
    d_b = np.abs(arr.astype(np.int16) - BLUE).max(axis=2)
    return (d_c > canvas_thr) & (d_n > navy_thr) & (d_b > 40)


def row_ranges(mask, min_h=8, gap=6):
    rows = mask.any(axis=1)
    ranges = []
    start = None
    empty = 0
    for i, v in enumerate(rows):
        if v:
            if start is None:
                start = i
            empty = 0
        elif start is not None:
            empty += 1
            if empty >= gap:
                if i - empty - start >= min_h:
                    ranges.append((start, i - empty))
                start = None
                empty = 0
    if start is not None:
        ranges.append((start, len(rows)))
    return ranges


def bbox_in(mask, y0, y1, x0=0, x1=None):
    sl = mask[y0:y1, x0:x1]
    ys, xs = np.where(sl)
    if len(xs) == 0:
        return None
    return (int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0))


def measure(page: int, im: Image.Image):
    arr = np.array(im)
    mask = ink_mask(arr)
    # region of interest: skip full navy blade by using non-navy columns
    navy = np.abs(arr.astype(np.int16) - NAVY).max(axis=2) < 18
    canvasish = np.abs(arr.astype(np.int16) - CANVAS).max(axis=2) < 18
    # left canvas ink
    left_w = 1180 if page in (1, 2, 15) else 1920
    if page in (3, 6, 12):
        # right canvas
        roi = mask.copy()
        roi[:, :720] = False
        roi[1024:, :] = False
        roi[:8, :] = False
    elif page in (4, 5, 7, 8, 9, 10, 11, 13, 14):
        roi = mask.copy()
        roi[:58, :] = False
        roi[1024:, :] = False
    else:
        roi = mask.copy()
        roi[:, left_w:] = False
        roi[1024:, :] = False

    boxes = []
    for y0, y1 in row_ranges(roi, min_h=6, gap=8):
        b = bbox_in(roi, y0, y1)
        if b:
            boxes.append(b)
    return boxes


def diff_score(a: Image.Image, b: Image.Image):
    aa = np.array(a).astype(np.int16)
    bb = np.array(b).astype(np.int16)
    d = np.abs(aa - bb).max(axis=2)
    return float((d > 28).mean()), float(d.mean())


def heat(a: Image.Image, b: Image.Image) -> Image.Image:
    aa = np.array(a).astype(np.int16)
    bb = np.array(b).astype(np.int16)
    d = np.abs(aa - bb).max(axis=2)
    heat = np.zeros_like(aa)
    heat[..., 0] = np.clip(d * 3, 0, 255)
    heat[..., 1] = np.clip(80 - d, 0, 255)
    heat[..., 2] = np.clip(d * 2, 0, 255)
    return Image.fromarray(heat.astype(np.uint8))


def side_by_side(a, b, c, label_a, label_b, title):
    w, h = 1920, 1080
    canvas = Image.new("RGB", (w, h), (20, 24, 32))
    def fit(im):
        return im.resize((620, 349), Image.Resampling.LANCZOS)
    canvas.paste(fit(a), (20, 70))
    canvas.paste(fit(b), (650, 70))
    canvas.paste(fit(c), (1280, 70))
    canvas.paste(fit(a), (20, 460))
    canvas.paste(fit(b), (650, 460))
    canvas.paste(fit(c), (1280, 460))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 22)
        small = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 16)
    except Exception:
        font = ImageFont.load_default()
        small = font
    d.text((20, 16), title, fill=(255, 255, 255), font=font)
    d.text((20, 430), label_a, fill=(200, 210, 230), font=small)
    d.text((650, 430), label_b, fill=(200, 210, 230), font=small)
    d.text((1280, 430), "diff heat", fill=(200, 210, 230), font=small)
    return canvas


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("page pct_diff mean_abs boxes_still")
    for i, name in enumerate(FILES, 1):
        still = load1920(STILL / name)
        proof = load1920(PROOF / f"slide-{i:02d}.png")
        pct, mean = diff_score(still, proof)
        boxes = measure(i, still)
        print(f"P{i:02d} {pct*100:6.2f}% mean={mean:5.1f} nbox={len(boxes)}")
        for b in boxes:
            print(f"     ink {b[0]:4d},{b[1]:4d} {b[2]-b[0]:4d}x{b[3]-b[1]:3d}")
        ht = heat(still, proof)
        grid = Image.new("RGB", (1920, 400), (16, 18, 24))
        sa = still.resize((620, 349), Image.Resampling.LANCZOS)
        pb = proof.resize((620, 349), Image.Resampling.LANCZOS)
        hc = ht.resize((620, 349), Image.Resampling.LANCZOS)
        grid.paste(sa, (20, 30))
        grid.paste(pb, (650, 30))
        grid.paste(hc, (1280, 30))
        d = ImageDraw.Draw(grid)
        d.text((20, 6), f"P{i:02d} still", fill=(230, 230, 230))
        d.text((650, 6), f"P{i:02d} proof", fill=(230, 230, 230))
        d.text((1280, 6), f"diff {pct*100:.1f}%", fill=(255, 160, 160))
        grid.save(OUT / f"cmp-{i:02d}.png")
        # annotated still
        marked = still.copy()
        dr = ImageDraw.Draw(marked)
        for b in boxes:
            dr.rectangle(b, outline=(255, 40, 40), width=2)
        marked.save(OUT / f"ink-{i:02d}.png")


if __name__ == "__main__":
    main()
