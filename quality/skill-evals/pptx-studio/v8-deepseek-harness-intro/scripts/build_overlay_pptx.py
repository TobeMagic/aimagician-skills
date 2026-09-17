#!/usr/bin/env python3
"""Stage still-art + native type; evidence pages are native shapes. Zero baked-in copy."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pptx_kit as kit
from pptx_kit import (
    ASSETS,
    BLUE,
    DANGER,
    GOLD,
    H,
    INK,
    MONO,
    MUTED,
    NAVY,
    PALE,
    ROOT,
    W,
    WHITE,
    canvas,
    conclusion_bar,
    connector,
    gold_disc,
    icon,
    interlock_chevron,
    left_blade,
    no_shadow,
    oval,
    picture,
    rect,
    runs,
    set_text_alpha,
)

STILLS = ROOT / "style-gen" / "out"
OUT = ROOT / "out"
PLATES = OUT / "plates"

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

C_CANVAS = (0xF7, 0xF8, 0xFA)
C_NAVY = (0x27, 0x3B, 0x78)
STAGE_RIGHT = {1, 2, 15}
STAGE_LEFT = {3, 6, 12}
EVIDENCE = {4, 5, 7, 8, 9, 10, 11, 13, 14}
CHAPTER_ART_Y0 = {3: 410, 6: 520, 12: 430}
FOOTER_COPY = "独立技术解读 · 基于公开仓库与文档 · Developer Preview · "
FOOTER_URL = "deepseek.com/harness"

_orig_write = kit.write_tf


def write_tf(tf, paragraphs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, spacing=1.12, wrap=True):
    _orig_write(tf, paragraphs, align=align, anchor=anchor, spacing=spacing, wrap=wrap)
    try:
        for k in ("lIns", "rIns", "tIns", "bIns"):
            tf._txBody.bodyPr.set(k, "0")
    except Exception:
        pass


kit.write_tf = write_tf


def textbox(slide, x, y, w, h, paragraphs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, spacing=1.12, wrap=True):
    box = slide.shapes.add_textbox(*kit.px(x, y, w, h))
    no_shadow(box)
    if isinstance(paragraphs, str):
        paragraphs = [runs(paragraphs, 14)]
    elif paragraphs and isinstance(paragraphs[0], dict):
        paragraphs = [paragraphs]
    write_tf(box.text_frame, paragraphs, align=align, anchor=anchor, spacing=spacing, wrap=wrap)
    return box


def label(slide, x, y, w, h, text, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, font=kit.FONT, wrap=True):
    return textbox(slide, x, y, w, h, [runs(text, size, color, bold, font)], align=align, anchor=anchor, wrap=wrap)


def luma(arr: np.ndarray) -> np.ndarray:
    return 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]


def luma_row(row: np.ndarray) -> np.ndarray:
    return 0.299 * row[:, 0] + 0.587 * row[:, 1] + 0.114 * row[:, 2]


def footer_top_from_bottom(arr: np.ndarray) -> int:
    L = luma(arr)
    y = 1079
    while y > 880:
        if L[y].mean() < 130 or (L[y] < 90).mean() > 0.55:
            y -= 1
        else:
            break
    return y + 1


def header_end(arr: np.ndarray) -> int:
    L = luma(arr)
    y = 0
    while y < 200 and (L[y] < 90).mean() > 0.7:
        y += 1
    return y


def sample_dark(arr: np.ndarray, y0: int, y1: int) -> tuple[int, int, int]:
    y0 = max(0, y0)
    y1 = min(1080, max(y0 + 1, y1))
    band = arr[y0:y1, 80:1840]
    dark = band[luma(band) < 80]
    if dark.size < 80:
        return C_NAVY
    med = np.median(dark.reshape(-1, 3), axis=0)
    return tuple(int(v) for v in med)


def rgb(color: tuple[int, int, int]) -> RGBColor:
    return RGBColor(color[0], color[1], color[2])


def fill_gaps(dark: np.ndarray, max_gap: int = 90) -> np.ndarray:
    out = dark.copy()
    n = len(dark)
    i = 0
    while i < n:
        if not dark[i]:
            j = i
            while j < n and not dark[j]:
                j += 1
            if 0 < i and j < n and (j - i) <= max_gap:
                out[i:j] = True
            i = j
        else:
            i += 1
    return out


def right_blade_x(arr: np.ndarray, y: int, min_x: int = 900) -> int:
    dark = fill_gaps(luma_row(arr[y]) < 125, 70)
    if dark[1820:].mean() < 0.55:
        return 1920
    x = 1919
    gap = 0
    while x > min_x:
        if dark[x]:
            gap = 0
        else:
            gap += 1
            if gap > 12:
                return x + 12
        x -= 1
    return min_x


def left_blade_x(arr: np.ndarray, y: int, max_x: int = 1400) -> int:
    """Right edge of a left-hand blade. Skip giant numerals; stop at a real canvas run."""
    L = luma_row(arr[y])
    x = 0
    run = 0
    while x < max_x:
        if L[x] > 210:
            run += 1
            if run >= 48:
                start = x - run + 1
                rest = L[start:]
                if rest.mean() > 200 and (rest > 200).mean() > 0.72:
                    return max(360, start)
                run = 0
                while x < max_x and L[x] > 175:
                    x += 1
                continue
        else:
            run = 0
        x += 1
    return min(max_x, 820)


def smooth_edge(xs: np.ndarray, k: int = 21) -> np.ndarray:
    xs = xs.astype(float)
    med = float(np.median(xs))
    bad = (xs < med - 220) | (xs > med + 280)
    xs = xs.copy()
    xs[bad] = np.nan
    idx = np.arange(len(xs))
    good = ~np.isnan(xs)
    if good.sum() < 8:
        return np.full(len(xs), int(med), dtype=int)
    xs[~good] = np.interp(idx[~good], idx[good], xs[good])
    sm = np.empty_like(xs)
    for i in range(len(xs)):
        sm[i] = np.median(xs[max(0, i - k) : i + k + 1])
    return sm.astype(int)


def wipe_left_of_right_blade(arr: np.ndarray, y0: int, y1: int) -> None:
    raw = np.array([right_blade_x(arr, y) for y in range(y0, y1)], dtype=int)
    edge = smooth_edge(raw)
    for i, y in enumerate(range(y0, y1)):
        x1 = int(max(900, min(edge[i] - 4, 1600)))
        arr[y, :x1] = C_CANVAS


def wipe_right_of_left_blade(arr: np.ndarray, y0: int, y1: int) -> None:
    raw = np.array([left_blade_x(arr, y) for y in range(y0, y1)], dtype=int)
    edge = smooth_edge(raw)
    for i, y in enumerate(range(y0, y1)):
        x0 = int(max(500, min(edge[i] + 12, 880)))
        arr[y, x0:] = C_CANVAS


def sat_img(arr: np.ndarray) -> np.ndarray:
    mx = arr.max(axis=2).astype(np.float32)
    mn = arr.min(axis=2).astype(np.float32)
    return np.where(mx == 0, 0.0, (mx - mn) / np.maximum(mx, 1.0))


def extract_chapter_art(src: Path, dest: Path, y0: int = 380) -> tuple[int, int, int, int]:
    """RGBA crop of 3D/node glow only; drop giant numerals."""
    im = Image.open(src).convert("RGB")
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.Resampling.LANCZOS)
    arr = np.array(im)
    S = sat_img(arr)
    B = arr[:, :, 2].astype(np.int16)
    R = arr[:, :, 0].astype(np.int16)
    art = (S > 0.16) & (B > 90) & (B > R + 8)
    art[:y0, :] = False
    art[:, 740:] = False
    art[1000:, :] = False
    art = np.array(Image.fromarray((art.astype(np.uint8) * 255)).filter(ImageFilter.MaxFilter(13))) > 0
    ys, xs = np.where(art)
    if len(xs) < 80:
        raise RuntimeError(f"no chapter art in {src}")
    x0, x1 = max(0, int(xs.min()) - 12), min(1920, int(xs.max()) + 12)
    y0b, y1 = max(0, int(ys.min()) - 12), min(1080, int(ys.max()) + 12)
    rgba = np.zeros((1080, 1920, 4), dtype=np.uint8)
    rgba[..., :3] = arr
    rgba[..., 3] = np.where(art, 255, 0)
    crop = rgba[y0b:y1, x0:x1]
    dest.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(crop, "RGBA").save(dest)
    return x0, y0b, x1 - x0, y1 - y0b


def make_plate(page: int, src: Path) -> tuple[Path, dict]:
    im = Image.open(src).convert("RGB")
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.Resampling.LANCZOS)
    arr = np.array(im)
    ftr_y = footer_top_from_bottom(arr)
    hdr_h = header_end(arr)
    ftr_rgb = sample_dark(arr, ftr_y, min(1080, ftr_y + 24))
    hdr_rgb = sample_dark(arr, 0, max(8, hdr_h)) if hdr_h > 8 else C_NAVY
    meta = {"ftr_y": ftr_y, "hdr_h": hdr_h, "ftr_rgb": ftr_rgb, "hdr_rgb": hdr_rgb}
    if page in STAGE_RIGHT:
        wipe_left_of_right_blade(arr, 0, ftr_y)
    arr[ftr_y:, :] = ftr_rgb
    PLATES.mkdir(parents=True, exist_ok=True)
    dest = PLATES / f"{page:02d}.png"
    Image.fromarray(arr).save(dest)
    return dest, meta


def footer(s, y: int, color: tuple[int, int, int]):
    h = 1080 - y
    rect(s, 0, y, 1920, h, rgb(color))
    textbox(
        s,
        80,
        y,
        1760,
        h,
        [runs(FOOTER_COPY, 10, WHITE) + runs(FOOTER_URL, 10, BLUE)],
        align=PP_ALIGN.CENTER,
        wrap=True,
    )


def header(s, title, page, h: int, color: tuple[int, int, int]):
    rect(s, 0, 0, 1920, h, rgb(color))
    label(s, 56, 0, 1450, h, title, 16, True, WHITE)
    label(s, 1680, 0, 200, h, f"{page} / 15", 13, False, WHITE, PP_ALIGN.RIGHT)


def slide_01(s):
    rect(s, 382, 89, 457, 48, kit.PALE, radius=24, line=BLUE, line_pt=0.75)
    label(s, 382, 89, 457, 48, "独立技术解读 · 公开仓库走读", 12, False, NAVY, PP_ALIGN.CENTER)
    picture(s, ASSETS / "brand-wordmark-tight.png", 346, 206, 386, 72)
    label(s, 80, 372, 1040, 88, "DeepSeek Harness", 52, True, NAVY, PP_ALIGN.CENTER, wrap=False)
    label(s, 80, 508, 1040, 42, "Everything is a Plugin.", 20, False, MUTED, PP_ALIGN.CENTER)
    rows = [
        (NAVY, "1", "chip", "模型 — 只出下一步", ""),
        (BLUE, "2", "wrench", "Harness · dsh", "工作区 · 工具 · 沙箱 · 会话"),
        (NAVY, "3", "puzzle", "Cordis", "可装卸插件"),
    ]
    x = 40
    for i, (fill, n, ic, title, sub) in enumerate(rows):
        interlock_chevron(s, x, 636, 420, 216, fill, lead=(i == 0))
        gold_disc(s, x + 22, 652, 40, n, size=13)
        icon(s, ic, "white", x + 30, 704, 36)
        label(s, x + 80, 700, 280, 40, title, 15, True, WHITE)
        if sub:
            label(s, x + 80, 742, 280, 36, sub, 12, False, PALE)
        x += 292
    footer(s, s.ftr_y, s.ftr_rgb)


def toc_row(s, y, num, pg, ic, title, sub):
    gold_disc(s, 126, y, 60, num, size=14)
    rect(s, 140, y + 108, 32, 2, GOLD)
    label(s, 126, y + 112, 60, 22, pg, 12, False, NAVY, PP_ALIGN.CENTER)
    rect(s, 214, y + 6, 56, 56, NAVY, radius=10)
    icon(s, ic, "white", 221, y + 13, 42)
    label(s, 284, y + 4, 760, 36, title, 24, True, NAVY)
    label(s, 284, y + 48, 720, 32, sub, 14, False, MUTED)
    rect(s, 284, y + 188, 680, 2, GOLD)


def slide_02(s):
    rect(s, 125, 74, 406, 48, kit.PALE, radius=24, line=NAVY, line_pt=0.9)
    label(s, 125, 74, 406, 48, "目录 · 三章主线", 13, True, NAVY, PP_ALIGN.CENTER)
    label(s, 548, 82, 140, 36, "2 / 15", 15, False, GOLD)
    toc_row(s, 236, "01", "03", "chip", "从模型到 Agent", "模型、Harness、Cordis 各管什么")
    toc_row(s, 486, "02", "06", "puzzle", "Everything is a Plugin", "内核、能力地图、Profiles、Turn")
    toc_row(s, 733, "03", "12", "terminal", "运行、扩展与治理", "入口、扩展路径、Preview")
    footer(s, s.ftr_y, s.ftr_rgb)


def chapter_num(s, num: str):
    box = label(s, 36, 20, 700, 220, num, 168, True, WHITE, wrap=False)
    set_text_alpha(box, 0.88)
    return box


def chapter_kicker(s, num, title, page, disc_x, y, d=48):
    gold_disc(s, disc_x, y, d, num, size=13)
    label(s, disc_x + d + 12, y, 620, d, title, 18, True, NAVY)
    label(s, 1760, y, 120, d, f"{page} / 15", 13, False, MUTED, PP_ALIGN.RIGHT)


def slide_03(s):
    chapter_num(s, "01")
    chapter_kicker(s, "01", "从模型到 Agent", 3, 955, 122, 46)
    label(s, 960, 258, 820, 56, "模型只出下一步；", 32, True, NAVY)
    label(s, 960, 350, 820, 56, "运行时在 Harness。", 32, True, NAVY)
    rect(s, 955, 466, 136, 5, GOLD)
    rows = [
        (554, "chip", None, "模型不执行、不记会话。"),
        (668, "layers", "Harness", " 给工作区、工具、沙箱和循环。"),
        (776, "puzzle", "Cordis", " 把能力做成可装卸插件。"),
    ]
    for y, ic, goldw, rest in rows:
        icon(s, ic, "navy", 956, y, 40)
        rect(s, 1004, y + 4, 4, 28, GOLD)
        if goldw:
            textbox(s, 1016, y, 780, 36, [runs(goldw, 16, GOLD, True) + runs(rest, 16, INK)])
        else:
            label(s, 1016, y, 780, 36, rest, 16, False, INK)
    label(s, 960, 884, 700, 28, "本章先钉三层关系，下一页展开核心架构。", 12, False, MUTED)
    footer(s, s.ftr_y, s.ftr_rgb)


def slide_06(s):
    chapter_num(s, "02")
    chapter_kicker(s, "02", "Everything is a Plugin", 6, 988, 154, 48)
    label(s, 997, 388, 800, 60, "能力不是写死在核心里的", 30, True, NAVY)
    label(s, 997, 480, 800, 60, "特权，而是可装卸插件。", 32, True, NAVY)
    rect(s, 987, 612, 110, 5, GOLD)
    label(s, 997, 684, 780, 32, "下一页看 Cordis 内核，再看 packages 与 Profiles。", 14, False, MUTED)
    footer(s, s.ftr_y, s.ftr_rgb)


def slide_12(s):
    chapter_num(s, "03")
    chapter_kicker(s, "03", "运行、扩展与治理", 12, 928, 255, 50)
    rect(s, 934, 406, 148, 5, GOLD)
    label(s, 960, 481, 800, 62, "会跑、能加插件、", 32, True, NAVY)
    textbox(
        s,
        960,
        571,
        800,
        62,
        [runs("知道 ", 32, NAVY, True) + runs("Preview", 32, GOLD, True) + runs(" 停在哪里。", 32, NAVY, True)],
    )
    label(s, 960, 716, 760, 32, "下一页给真实入口，再给扩展契约与 SAFETY。", 14, False, MUTED)
    footer(s, s.ftr_y, s.ftr_rgb)


def slide_15(s):
    picture(s, ASSETS / "brand-wordmark-tight.png", 111, 86, 400, 74)
    rect(s, 114, 242, 244, 28, WHITE, radius=14, line=BLUE, line_pt=0.9)
    label(s, 114, 242, 244, 28, "独立技术解读", 11, False, NAVY, PP_ALIGN.CENTER)
    label(s, 111, 328, 900, 96, "开始使用", 44, True, NAVY)
    takes = [
        (489, "1", "模型只出下一步"),
        (571, "2", "一切皆插件"),
        (654, "3", "用 profile 切形态，不改源码"),
    ]
    for y, n, t in takes:
        gold_disc(s, 111, y, 40, n)
        label(s, 166, y, 900, 40, t, 18, True, NAVY)
    icon(s, "terminal", "gold", 111, 796, 32)
    label(s, 150, 796, 900, 36, "npx @deepseek-ai/dsh web", 18, True, GOLD, font=MONO)
    label(s, 111, 873, 1100, 28, "github.com/deepseek-ai/deepseek-harness  ·  docs  ·  deepseek.com/harness", 12, False, BLUE)
    footer(s, s.ftr_y, s.ftr_rgb)


def evidence(s, title, page):
    header(s, title, page, 56, C_NAVY)
    footer(s, 1024, C_NAVY)


def build():
    from evidence_native import DRAW

    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    blank = prs.slide_layouts[6]
    builders = {1: slide_01, 2: slide_02, 3: slide_03, 6: slide_06, 12: slide_12, 15: slide_15}
    ev_title = {
        4: "核心架构 · Model → Harness → Cordis",
        5: "Harness 负责什么",
        7: "Cordis 内核",
        8: "插件能力地图",
        9: "Profiles 与 Bundles",
        10: "一次 Turn",
        11: "工具管线与会话日志",
        13: "产品入口",
        14: "如何扩展",
    }
    for i, name in enumerate(FILES, 1):
        s = prs.slides.add_slide(blank)
        if i in EVIDENCE:
            s.ftr_y = 1024
            s.hdr_h = 56
            s.ftr_rgb = C_NAVY
            s.hdr_rgb = C_NAVY
            canvas(s)
            header(s, ev_title[i], i, 56, C_NAVY)
            DRAW[i](s)
            footer(s, 1024, C_NAVY)
            note = "P%02d native shapes. All copy is editable." % i
        elif i in STAGE_LEFT:
            art_path = PLATES / f"art-{i:02d}.png"
            box = extract_chapter_art(STILLS / name, art_path, y0=CHAPTER_ART_Y0[i])
            canvas(s)
            left_blade(s, top_width=640, mid_x=760, bot_width=580)
            picture(s, art_path, *box)
            s.ftr_y = 1032
            s.hdr_h = 0
            s.ftr_rgb = C_NAVY
            s.hdr_rgb = C_NAVY
            builders[i](s)
            note = "P%02d native blade + 3D art; all copy native." % i
        else:
            plate, meta = make_plate(i, STILLS / name)
            s.ftr_y = meta["ftr_y"]
            s.hdr_h = meta["hdr_h"]
            s.ftr_rgb = meta["ftr_rgb"]
            s.hdr_rgb = meta["hdr_rgb"]
            picture(s, plate, 0, 0, 1920, 1080)
            builders[i](s)
            note = "P%02d stage art plate; all copy native." % i
        s.notes_slide.notes_text_frame.text = note
        print(f"P{i:02d} {'evidence' if i in EVIDENCE else 'stage'} ftr={s.ftr_y}")

    dest = OUT / "DeepSeek-Harness-intro.pptx"
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        prs.save(dest)
    except PermissionError:
        dest = OUT / "DeepSeek-Harness-intro-editable.pptx"
        prs.save(dest)
    print(dest, dest.stat().st_size)
    return dest


if __name__ == "__main__":
    build()
