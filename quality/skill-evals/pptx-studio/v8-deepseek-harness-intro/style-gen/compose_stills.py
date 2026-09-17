#!/usr/bin/env python3
"""Compose TOC / chapter / architecture stills at 1920x1080 with official photo masks."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
OUT = Path(__file__).resolve().parent / "out"
W, H = 1920, 1080

NAVY = (39, 59, 120, 255)
BLUE = (77, 107, 254, 255)
PALE = (232, 236, 255, 255)
GOLD = (154, 106, 22, 255)
INK = (23, 32, 51, 255)
MUTED = (74, 85, 104, 255)
CANVAS = (247, 248, 250, 255)
WHITE = (255, 255, 255, 255)
FOOTER = "独立技术解读 · 基于公开仓库与文档 · Developer Preview · deepseek.com/harness"

FONT_DIR = Path("/home/aimagician/.local/share/fonts/pptx-studio")
FONT_R = FONT_DIR / "Alibaba-PuHuiTi-Regular.otf"
FONT_M = FONT_DIR / "Alibaba-PuHuiTi-Medium.otf"
FONT_B = FONT_DIR / "Alibaba-PuHuiTi-Bold.otf"


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def round_rect(draw: ImageDraw.ImageDraw, xy, r, fill, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def cover_crop(src: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    tw, th = box[2] - box[0], box[3] - box[1]
    im = src.convert("RGB")
    scale = max(tw / im.width, th / im.height)
    nw, nh = int(im.width * scale), int(im.height * scale)
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - tw) // 2
    top = max(0, (nh - th) // 5)
    return im.crop((left, top, left + tw, top + th))


def masked_photo(src: Image.Image, box, radius=18, overlay=90, gradient=False) -> Image.Image:
    x0, y0, x1, y1 = box
    tw, th = x1 - x0, y1 - y0
    photo = cover_crop(src, (0, 0, tw, th)).convert("RGBA")
    navy = Image.new("RGBA", (tw, th), (39, 59, 120, overlay))
    photo = Image.alpha_composite(photo, navy)
    if gradient:
        g = Image.new("L", (tw, th), 0)
        gd = ImageDraw.Draw(g)
        for y in range(th):
            a = int(180 * (y / max(th - 1, 1)) ** 1.2)
            gd.line([(0, y), (tw, y)], fill=a)
        navy2 = Image.new("RGBA", (tw, th), (39, 59, 120, 255))
        navy2.putalpha(g)
        photo = Image.alpha_composite(photo, navy2)
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, th - 1), radius=radius, fill=255)
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    out.paste(photo, (0, 0))
    out.putalpha(mask)
    return out


def icon_chip(size=36, color=NAVY) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = 6
    d.rounded_rectangle((m, m, size - m, size - m), 4, outline=color, width=2)
    for i in range(3):
        for j in range(3):
            x, y = 10 + i * 6, 10 + j * 6
            d.rectangle((x, y, x + 3, y + 3), fill=color)
    return im


def icon_puzzle(size=36, color=NAVY) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 22, 22), 3, outline=color, width=2)
    d.rounded_rectangle((16, 16, 30, 30), 3, outline=color, width=2)
    return im


def icon_term(size=36, color=NAVY) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((5, 8, size - 5, size - 8), 4, outline=color, width=2)
    d.line((10, 16, 16, 20, 10, 24), fill=color, width=2)
    d.line((18, 24, 26, 24), fill=color, width=2)
    return im


def icon_layers(size=36, color=NAVY) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, y in enumerate((8, 14, 20)):
        d.polygon([(size // 2, y), (size - 7, y + 6), (size // 2, y + 12), (7, y + 6)], outline=color)
    return im


def chrome(base: Image.Image, left: str, page: str, gold_num: str | None = None) -> ImageDraw.ImageDraw:
    d = ImageDraw.Draw(base)
    d.rectangle((0, 0, W, 72), fill=NAVY)
    d.rectangle((0, H - 56, W, H), fill=NAVY)
    d.text((48, 20), left, font=font(FONT_M, 28), fill=WHITE)
    if gold_num:
        d.text((W - 160, 22), gold_num, font=font(FONT_B, 28), fill=GOLD)
        d.text((W - 128, 22), page, font=font(FONT_R, 28), fill=WHITE)
    else:
        d.text((W - 140, 22), page, font=font(FONT_R, 28), fill=WHITE)
    d.text((W // 2, H - 40), FOOTER, font=font(FONT_R, 18), fill=WHITE, anchor="mm")
    return d


def compose_toc():
    docs = Image.open(ASSETS / "shot-docs.png")
    gh = Image.open(ASSETS / "shot-github-dsh.png")
    cordis = Image.open(ASSETS / "github-cordis-og.png")
    base = Image.new("RGBA", (W, H), CANVAS)
    chrome(base, "目录 · 三章主线", "/ 15", gold_num="2")
    rows = [
        ("01", "从模型到 Agent", "模型、Harness、Cordis 各管什么", "第 3 页", docs, icon_chip),
        ("02", "Everything is a Plugin", "内核、能力地图、Profiles、一次 Turn", "第 6 页", gh, icon_puzzle),
        ("03", "运行、扩展与治理", "入口、扩展路径、Preview 边界", "第 12 页", cordis, icon_term),
    ]
    top, gap, bottom = 104, 22, 80
    card_h = (H - top - bottom - 2 * gap) // 3
    for i, (num, title, sub, page, photo, icon_fn) in enumerate(rows):
        y = top + i * (card_h + gap)
        x0, x1 = 56, W - 56
        d = ImageDraw.Draw(base)
        round_rect(d, (x0, y, x1, y + card_h), 16, WHITE)
        d.rectangle((x0, y + 16, x0 + 6, y + card_h - 16), fill=GOLD)
        round_rect(d, (x0 + 24, y + 28, x0 + 88, y + 92), 10, NAVY)
        d.text((x0 + 56, y + 60), num, font=font(FONT_B, 26), fill=WHITE, anchor="mm")
        ic = icon_fn(40, NAVY)
        base.alpha_composite(ic, (x0 + 104, y + 40))
        d.text((x0 + 160, y + 48), title, font=font(FONT_M, 28), fill=INK)
        d.text((x0 + 160, y + 92), sub, font=font(FONT_R, 18), fill=MUTED)
        d.text((x0 + 160, y + card_h - 44), page, font=font(FONT_M, 16), fill=BLUE)
        ph = card_h - 24
        pw = int((x1 - x0) * 0.42)
        px1, py0 = x1 - 16, y + 12
        px0 = px1 - pw
        base.alpha_composite(
            masked_photo(photo, (0, 0, pw, ph), radius=14, overlay=35, gradient=True),
            (px0, py0),
        )
        d.rounded_rectangle((px0, py0, px1, py0 + ph), 14, outline=(39, 59, 120, 40), width=1)
    base.convert("RGB").save(OUT / "style-toc.png", "PNG")
    base.convert("RGB").save(OUT / "style-1920-toc.png", "PNG")


def compose_ch01():
    docs = Image.open(ASSETS / "shot-docs.png")
    gh = Image.open(ASSETS / "shot-github-dsh.png")
    base = Image.new("RGBA", (W, H), CANVAS)
    chrome(base, "01 从模型到 Agent", "3 / 15")
    d = ImageDraw.Draw(base)
    panel = (48, 104, 720, H - 80)
    photo = masked_photo(docs, (0, 0, panel[2] - panel[0], panel[3] - panel[1]), radius=22, overlay=18, gradient=True)
    base.alpha_composite(photo, (panel[0], panel[1]))
    d.ellipse((72, 124, 148, 200), fill=GOLD)
    d.text((110, 162), "01", font=font(FONT_B, 22), fill=WHITE, anchor="mm")
    circle = masked_photo(gh, (0, 0, 168, 168), radius=84, overlay=20, gradient=False)
    base.alpha_composite(circle, (560, 780))
    rx = 772
    d.text((rx, 168), "模型只出下一步；", font=font(FONT_M, 32), fill=INK)
    d.text((rx, 214), "运行时在 Harness。", font=font(FONT_M, 32), fill=INK)
    d.rectangle((rx, 264, rx + 64, 270), fill=GOLD)
    bullets = [
        (icon_chip, None, "模型不执行、不记会话。"),
        (icon_layers, "Harness", "给工作区、工具、沙箱和循环。"),
        (icon_puzzle, "Cordis", "把能力做成可装卸插件。"),
    ]
    y = 308
    for fn, key, rest in bullets:
        base.alpha_composite(fn(34, NAVY), (rx, y))
        key_font = font(FONT_M, 22)
        rest_font = font(FONT_R, 22)
        if key:
            d.text((rx + 48, y + 4), key, font=key_font, fill=GOLD)
            d.text((rx + 48 + d.textlength(key, font=key_font) + 10, y + 4), rest, font=rest_font, fill=INK)
        else:
            d.text((rx + 48, y + 4), rest, font=rest_font, fill=INK)
        y += 60
    round_rect(d, (rx, 760, W - 56, 980), 16, PALE)
    thumb = masked_photo(gh, (0, 0, 220, 148), radius=10, overlay=50)
    base.alpha_composite(thumb, (rx + 24, 796))
    d.text((rx + 268, 820), "本章先钉三层关系，", font=font(FONT_M, 20), fill=INK)
    d.text((rx + 268, 856), "下一页展开核心架构。", font=font(FONT_R, 20), fill=MUTED)
    base.convert("RGB").save(OUT / "style-ch01.png", "PNG")
    base.convert("RGB").save(OUT / "style-1920-ch01.png", "PNG")


def chevron(draw, box, fill):
    x0, y0, x1, y1 = box
    mid = (y0 + y1) // 2
    notch = 36
    pts = [(x0, y0), (x1 - notch, y0), (x1, mid), (x1 - notch, y1), (x0, y1), (x0 + notch, mid)]
    draw.polygon(pts, fill=fill)


def compose_arch():
    docs = Image.open(ASSETS / "shot-docs.png")
    base = Image.new("RGBA", (W, H), CANVAS)
    chrome(base, "核心架构 · Model → Harness → Cordis", "4 / 15")
    d = ImageDraw.Draw(base)
    d.text((56, 92), "模型只出下一步  →  ", font=font(FONT_R, 22), fill=INK)
    d.text((280, 92), "Harness (dsh)", font=font(FONT_M, 22), fill=GOLD)
    d.text((460, 92), "给工作区、工具、沙箱和会话  →  ", font=font(FONT_R, 22), fill=INK)
    d.text((820, 92), "Cordis", font=font(FONT_M, 22), fill=GOLD)
    d.text((910, 92), "把能力做成可装卸插件", font=font(FONT_R, 22), fill=INK)
    chevs = [
        (48, 148, 640, 340, NAVY, "1", "模型", "生成下一步 · 不执行 · 不记会话", icon_chip),
        (620, 148, 1260, 340, BLUE, "2", "Harness · dsh", "workspace · tools · sandbox · sessions", icon_layers),
        (1240, 148, 1872, 340, NAVY, "3", "Cordis", "mount · unmount · reversible effects", icon_puzzle),
    ]
    for x0, y0, x1, y1, fill, num, title, sub, icon_fn in chevs:
        chevron(d, (x0, y0, x1, y1), fill)
        d.ellipse((x0 + 48, y0 + 58, x0 + 96, y0 + 106), fill=GOLD)
        d.text((x0 + 72, y0 + 82), num, font=font(FONT_B, 22), fill=WHITE, anchor="mm")
        ic = icon_fn(28, WHITE)
        base.alpha_composite(ic, (x0 + 112, y0 + 68))
        d.text((x0 + 152, y0 + 62), title, font=font(FONT_M, 26), fill=WHITE)
        d.text((x0 + 152, y0 + 108), sub, font=font(FONT_R, 16), fill=(232, 236, 255, 255))
    gh = Image.open(ASSETS / "shot-github-dsh.png")
    cordis = Image.open(ASSETS / "github-cordis-og.png")
    cards = [
        (56, "模型", ["只负责生成下一步", "不执行工具", "不落盘会话"], icon_chip, gh),
        (656, "Harness · dsh", ["workspace · tools · skills", "sessions · sandbox · storage", "loop · scheduling · UI"], icon_layers, docs),
        (1256, "Cordis 内核", ["services · typed events", "reversible effects", "no privileged core"], icon_puzzle, cordis),
    ]
    for x, title, bullets, icon_fn, photo in cards:
        y0, y1 = 372, 1000
        round_rect(d, (x, y0, x + 608, y1), 16, WHITE)
        d.rectangle((x, y0, x + 608, y0 + 64), fill=NAVY)
        base.alpha_composite(icon_fn(26, WHITE), (x + 22, y0 + 18))
        d.text((x + 60, y0 + 16), title, font=font(FONT_M, 22), fill=WHITE)
        by = y0 + 84
        for b in bullets:
            d.ellipse((x + 28, by + 10, x + 36, by + 18), fill=GOLD)
            d.text((x + 52, by), b, font=font(FONT_R, 18), fill=INK)
            by += 36
        ph = masked_photo(photo, (0, 0, 560, 248), radius=12, overlay=28, gradient=True)
        base.alpha_composite(ph, (x + 24, y1 - 272))
    base.convert("RGB").save(OUT / "style-architecture.png", "PNG")
    base.convert("RGB").save(OUT / "style-1920-architecture.png", "PNG")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    compose_toc()
    compose_ch01()
    compose_arch()
    print("wrote", list(OUT.glob("style*.png")))
