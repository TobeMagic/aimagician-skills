#!/usr/bin/env python3
"""Shared native PPTX helpers for the DeepSeek Harness intro deck.

Coordinate system: 1920×1080 px on a 13.333×7.5 in slide (144 dpi, 6350 EMU/px).
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from pptx.oxml.ns import nsmap

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ICONS = ASSETS / "icons"
ART = ASSETS / "illustrations"

# 914400 EMU / in  ÷  144 px / in
PX = 6350
W_PX, H_PX = 1920, 1080
W, H = W_PX * PX, H_PX * PX

FONT = "Alibaba PuHuiTi"
MONO = "Consolas"

NAVY = RGBColor(0x27, 0x3B, 0x78)
BLUE = RGBColor(0x4D, 0x6B, 0xFE)
PALE = RGBColor(0xE8, 0xEC, 0xFF)
GOLD = RGBColor(0x9A, 0x6A, 0x16)
INK = RGBColor(0x17, 0x20, 0x33)
MUTED = RGBColor(0x4A, 0x55, 0x68)
CANVAS = RGBColor(0xF7, 0xF8, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DANGER = RGBColor(0x9B, 0x2C, 0x2C)
SURFACE = RGBColor(0xFF, 0xFF, 0xFF)

FOOTER = "独立技术解读 · 基于公开仓库与文档 · Developer Preview"
FOOTER_URL = "deepseek.com/harness"
HDR_H, FTR_H = 56, 48


def px(*vals):
    if len(vals) == 1:
        return int(round(vals[0] * PX))
    return tuple(int(round(v * PX)) for v in vals)


def no_shadow(shape) -> None:
    """Kill theme drop shadows (LibreOffice honors a:effectRef even if effectLst is empty)."""
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    sp = shape._element
    spPr = sp.spPr if hasattr(sp, "spPr") else sp.find(qn("p:spPr"))
    if spPr is not None:
        el = spPr.find(qn("a:effectLst"))
        if el is not None:
            spPr.remove(el)
        etree.SubElement(spPr, qn("a:effectLst"))
    style = sp.find(qn("p:style"))
    if style is not None:
        sp.remove(style)


def rgb_fill(shape, color: RGBColor) -> None:
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    no_shadow(shape)


def rgb_line(shape, color: RGBColor, pt: float = 1.0, dash=None) -> None:
    shape.line.color.rgb = color
    shape.line.width = Pt(pt)
    if dash is not None:
        shape.line.dash_style = dash


def set_alpha(shape, alpha: float) -> None:
    """alpha 0..1 where 1 is opaque."""
    spPr = shape._element.spPr
    sf = spPr.find(qn("a:solidFill"))
    if sf is None:
        return
    srgb = sf.find(qn("a:srgbClr"))
    if srgb is None:
        return
    for child in list(srgb):
        if child.tag == qn("a:alpha"):
            srgb.remove(child)
    el = etree.SubElement(srgb, qn("a:alpha"))
    el.set("val", str(int(alpha * 100000)))


def set_text_alpha(shape, alpha: float) -> None:
    """alpha 0..1 where 1 is opaque. Applies to every run in the shape."""
    val = str(int(alpha * 100000))
    try:
        tf = shape.text_frame
    except Exception:
        return
    for p in tf.paragraphs:
        for run in p.runs:
            rPr = run._r.get_or_add_rPr()
            sf = rPr.find(qn("a:solidFill"))
            if sf is None:
                continue
            srgb = sf.find(qn("a:srgbClr"))
            if srgb is None:
                continue
            for child in list(srgb):
                if child.tag == qn("a:alpha"):
                    srgb.remove(child)
            el = etree.SubElement(srgb, qn("a:alpha"))
            el.set("val", val)


def apply_font(run, name: str, size: float, bold: bool, color: RGBColor) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", name)


def _anchor_token(anchor) -> str:
    return {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}.get(anchor, "ctr")


def write_tf(tf, paragraphs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, spacing=1.15, wrap=True) -> None:
    tf.word_wrap = wrap
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set("anchor", _anchor_token(anchor))
        tf._txBody.bodyPr.set("lIns", "63500")
        tf._txBody.bodyPr.set("rIns", "63500")
        tf._txBody.bodyPr.set("tIns", "25400")
        tf._txBody.bodyPr.set("bIns", "25400")
    except Exception:
        pass
    while len(tf.paragraphs) < len(paragraphs):
        tf.add_paragraph()
    for i, p in enumerate(list(tf.paragraphs)):
        if i >= len(paragraphs):
            p.clear()
            continue
        spec = paragraphs[i]
        p.alignment = align
        p.line_spacing = spacing
        p.clear()
        for run_spec in spec:
            run = p.add_run()
            run.text = run_spec["text"]
            apply_font(
                run,
                run_spec.get("font", FONT),
                run_spec["size"],
                run_spec.get("bold", False),
                run_spec["color"],
            )


def runs(text, size, color=INK, bold=False, font=FONT):
    return [{"text": text, "size": size, "bold": bold, "color": color, "font": font}]


def textbox(slide, x, y, w, h, paragraphs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, spacing=1.15, wrap=True):
    box = slide.shapes.add_textbox(*px(x, y, w, h))
    if isinstance(paragraphs, str):
        paragraphs = [runs(paragraphs, 14)]
    elif paragraphs and isinstance(paragraphs[0], dict):
        paragraphs = [paragraphs]
    write_tf(box.text_frame, paragraphs, align=align, anchor=anchor, spacing=spacing, wrap=wrap)
    return box


def label(slide, x, y, w, h, text, size=14, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, font=FONT, wrap=True):
    return textbox(slide, x, y, w, h, [runs(text, size, color, bold, font)], align=align, anchor=anchor, wrap=wrap)


def rect(slide, x, y, w, h, fill, radius=None, line=None, line_pt=1.0):
    if radius:
        sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, *px(x, y, w, h))
        try:
            sh.adjustments[0] = min(0.5, radius / max(h, 24))
        except Exception:
            pass
    else:
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *px(x, y, w, h))
    rgb_fill(sh, fill)
    if line is not None:
        rgb_line(sh, line, line_pt)
    no_shadow(sh)
    return sh


def oval(slide, x, y, w, h, fill, line=None, line_pt=1.0):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, *px(x, y, w, h))
    rgb_fill(sh, fill)
    if line is not None:
        rgb_line(sh, line, line_pt)
    no_shadow(sh)
    return sh


def polygon(slide, points, fill, line=None, line_pt=1.0):
    x0, y0 = points[0]
    builder = slide.shapes.build_freeform(px(x0), px(y0))
    builder.add_line_segments([px(x, y) for x, y in points[1:]], close=True)
    sh = builder.convert_to_shape()
    rgb_fill(sh, fill)
    if line is not None:
        rgb_line(sh, line, line_pt)
    no_shadow(sh)
    return sh


def chevron(slide, x, y, w, h, fill):
    sh = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, *px(x, y, w, h))
    rgb_fill(sh, fill)
    try:
        sh.adjustments[0] = 0.22
    except Exception:
        pass
    no_shadow(sh)
    return sh


def interlock_chevron(slide, x, y, w, h, fill, lead=False):
    """Right-pointing chevron; non-lead has a left notch so they nest with a white gap."""
    tip = h * 0.38
    if lead:
        pts = [(x, y), (x + w - tip, y), (x + w, y + h / 2), (x + w - tip, y + h), (x, y + h)]
    else:
        pts = [
            (x + tip, y),
            (x + w - tip, y),
            (x + w, y + h / 2),
            (x + w - tip, y + h),
            (x, y + h),
            (x + tip, y + h / 2),
        ]
    return polygon(slide, pts, fill)


def gold_disc(slide, x, y, d, num: str, size=11):
    oval(slide, x, y, d, d, GOLD)
    label(slide, x, y, d, d, num, size=size, bold=True, color=WHITE, align=PP_ALIGN.CENTER, wrap=False)


def icon(slide, name: str, tone: str, x, y, s=32):
    path = ICONS / f"{name}-{tone}.png"
    return slide.shapes.add_picture(str(path), *px(x, y, s, s))


def picture(slide, path: Path, x, y, w, h, rounded=False):
    pic = slide.shapes.add_picture(str(path), *px(x, y, w, h))
    no_shadow(pic)
    if rounded:
        spPr = pic._element.spPr
        geom = spPr.find(qn("a:prstGeom"))
        if geom is not None:
            geom.set("prst", "roundRect")
            av = geom.find(qn("a:avLst"))
            if av is None:
                av = etree.SubElement(geom, qn("a:avLst"))
            gd = etree.SubElement(av, qn("a:gd"))
            gd.set("name", "adj")
            gd.set("fmla", "val 8000")
    return pic


def line(slide, x1, y1, x2, y2, color=NAVY, pt=1.25, dash=None, arrow=False):
    sh = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *px(x1, y1, x2 - x1, y2 - y1)[:2], *px(x2, y2)[:2])
    # add_connector wants begin/end, not width/height
    return sh


def connector(slide, x1, y1, x2, y2, color=NAVY, pt=1.25, dash=None, arrow_end=False):
    sh = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
    rgb_line(sh, color, pt, dash=dash)
    if arrow_end:
        ln = sh.line._get_or_add_ln()
        tail = ln.find(qn("a:tailEnd"))
        if tail is None:
            tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return sh


def canvas(slide):
    return rect(slide, 0, 0, W_PX, H_PX, CANVAS)


def footer_bar(slide, y=None):
    y = H_PX - FTR_H if y is None else y
    rect(slide, 0, y, W_PX, FTR_H, NAVY)
    label(slide, 80, y, 1400, FTR_H, FOOTER, size=11, color=WHITE, align=PP_ALIGN.LEFT)
    label(slide, 1480, y, 400, FTR_H, FOOTER_URL, size=11, color=BLUE, align=PP_ALIGN.RIGHT)


def evidence_chrome(slide, title: str, page: int, total: int = 15):
    canvas(slide)
    rect(slide, 0, 0, W_PX, HDR_H, NAVY)
    label(slide, 56, 0, 1400, HDR_H, title, size=18, bold=True, color=WHITE)
    label(slide, 1680, 0, 200, HDR_H, f"{page} / {total}", size=14, color=WHITE, align=PP_ALIGN.RIGHT)


def claim_center(slide, parts, y=72, h=48):
    textbox(slide, 80, y, 1760, h, [parts], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def claim_left(slide, parts, y=72, h=48):
    textbox(slide, 56, y, 1760, h, [parts], align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)


def right_blade(slide):
    """Cover / closing / TOC family: one asymmetric navy blade on the right."""
    glow = polygon(
        slide,
        [(1268, 8), (1920, 8), (1920, 1030), (1178, 1030), (1028, 840), (1112, 210)],
        BLUE,
    )
    set_alpha(glow, 0.35)
    return polygon(
        slide,
        [(1280, 0), (1920, 0), (1920, 1032), (1192, 1032), (1048, 848), (1130, 196)],
        NAVY,
    )


def left_blade(slide, top_width=720, mid_x=820, bot_width=640):
    glow = polygon(
        slide,
        [(0, 8), (top_width + 12, 8), (mid_x + 10, 170), (bot_width + 12, 1030), (0, 1030)],
        BLUE,
    )
    set_alpha(glow, 0.28)
    return polygon(
        slide,
        [(0, 0), (top_width, 0), (mid_x, 168), (bot_width, 1032), (0, 1032)],
        NAVY,
    )


def conclusion_bar(slide, text, y=968, icon_name="check"):
    rect(slide, 56, y, 1808, 52, PALE, radius=18)
    oval(slide, 72, y + 8, 36, 36, NAVY)
    icon(slide, icon_name, "white", 76, y + 12, 28)
    label(slide, 120, y, 1720, 52, text, size=13, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
