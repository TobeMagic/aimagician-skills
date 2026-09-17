#!/usr/bin/env python3
"""Native-editable DeepSeek Harness intro — still-faithful geometry, 0 full-page PNG.

Text, chrome, cards, chevrons, connectors and package chips are PowerPoint objects.
Official wordmark and docs screenshot are original files.
Stage 3D/node art is a local illustration crop, never a full-slide raster.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pptx_kit import (
    ART,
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
    chevron,
    claim_center,
    claim_left,
    conclusion_bar,
    connector,
    evidence_chrome,
    footer_bar,
    gold_disc,
    icon,
    label,
    left_blade,
    oval,
    picture,
    px,
    rect,
    rgb_line,
    right_blade,
    runs,
    textbox,
)

OUT = ROOT / "out"


def wordmark(slide, x, y, height=64):
    return picture(slide, ASSETS / "brand-wordmark-tight.png", x, y, 322 * height / 60, height)


def ring(slide, x, y, w, h, color=PALE, pt=1.35):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, *px(x, y, w, h))
    sh.fill.background()
    rgb_line(sh, color, pt)
    return sh


def pkg(slide, cx, cy, name, w=118, h=32):
    rect(slide, cx - w / 2, cy - h / 2, w, h, PALE, radius=10)
    label(slide, cx - w / 2, cy - h / 2, w, h, name, size=11, color=NAVY, align=PP_ALIGN.CENTER, font=MONO)


def item_row(slide, x, y, ic, title, gloss, tone="navy"):
    rect(slide, x, y, 40, 40, PALE, radius=8)
    icon(slide, ic, tone, x + 6, y + 6, 28)
    label(slide, x + 52, y - 2, 520, 22, title, size=14, bold=True, color=NAVY, font=MONO)
    label(slide, x + 52, y + 20, 520, 22, gloss, size=11, color=MUTED)


def chapter_page(slide, num, kicker, claim_paras, note, art_name, page):
    canvas(slide)
    left_blade(slide)
    picture(slide, ART / art_name, 24, 390, 700, 560)
    label(slide, 36, 36, 620, 140, num, size=96, bold=True, color=WHITE, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)
    gold_disc(slide, 780, 48, 42, num)
    label(slide, 836, 48, 720, 42, kicker, size=18, bold=True, color=NAVY)
    label(slide, 1760, 48, 120, 42, f"{page} / 15", size=13, color=MUTED, align=PP_ALIGN.RIGHT)
    textbox(slide, 780, 140, 1080, 220, claim_paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.25)
    rect(slide, 780, 360, 96, 6, GOLD)
    label(slide, 780, 920, 1080, 40, note, size=12, color=MUTED)


def slide_01(prs, blank):
    s = prs.slides.add_slide(blank)
    canvas(s)
    right_blade(s)
    pill = rect(s, 72, 40, 420, 36, WHITE, radius=18, line=BLUE, line_pt=1.15)
    label(s, 72, 40, 420, 36, "独立技术解读 · 公开仓库走读", size=11, color=NAVY, align=PP_ALIGN.CENTER)
    wordmark(s, 72, 96, 58)
    label(s, 72, 176, 1120, 64, "DeepSeek Harness", size=46, bold=True, color=NAVY, wrap=False)
    label(s, 72, 262, 820, 40, "Everything is a Plugin.", size=20, color=MUTED)
    rows = [
        (NAVY, "1", "chip", "模型 — 只出下一步", ""),
        (BLUE, "2", "wrench", "Harness · dsh", "工作区 · 工具 · 沙箱 · 会话"),
        (NAVY, "3", "puzzle", "Cordis", "可装卸插件"),
    ]
    x = 64
    for fill, n, ic, title, sub in rows:
        chevron(s, x, 560, 400, 196, fill)
        gold_disc(s, x + 22, 578, 36, n)
        icon(s, ic, "white", x + 28, 628, 36)
        label(s, x + 72, 624, 280, 40, title, size=15, bold=True, color=WHITE)
        if sub:
            label(s, x + 72, 666, 280, 36, sub, size=11, color=PALE)
        x += 318
    frame = rect(s, 1296, 88, 560, 860, WHITE, radius=16)
    picture(s, ASSETS / "shot-docs.png", 1308, 100, 536, 836, rounded=True)


def slide_02(prs, blank):
    s = prs.slides.add_slide(blank)
    canvas(s)
    right_blade(s)
    picture(s, ART / "toc-nodes.png", 1160, 80, 740, 900)
    rect(s, 72, 44, 280, 36, WHITE, radius=18, line=NAVY, line_pt=1.1)
    label(s, 72, 44, 280, 36, "目录 · 三章主线", size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    textbox(
        s, 380, 44, 160, 36,
        [runs("2", 16, GOLD, True) + runs(" / 15", 14, MUTED)],
        align=PP_ALIGN.LEFT,
    )
    items = [
        ("01", "chip", "从模型到 Agent", "模型、Harness、Cordis 各管什么", "03"),
        ("02", "puzzle", "Everything is a Plugin", "内核、能力地图、Profiles、Turn", "06"),
        ("03", "terminal", "运行、扩展与治理", "入口、扩展路径、Preview", "12"),
    ]
    y = 160
    for n, ic, title, sub, pg in items:
        gold_disc(s, 72, y + 8, 56, n, size=12)
        rect(s, 140, y + 4, 52, 52, NAVY, radius=10)
        icon(s, ic, "white", 148, y + 12, 36)
        label(s, 210, y, 720, 40, title, size=26, bold=True, color=NAVY)
        label(s, 210, y + 44, 620, 32, sub, size=14, color=MUTED)
        label(s, 860, y + 8, 80, 28, pg, size=12, color=GOLD, align=PP_ALIGN.RIGHT)
        rect(s, 210, y + 88, 760, 2, GOLD)
        y += 180


def slide_03(prs, blank):
    s = prs.slides.add_slide(blank)
    chapter_page(
        s, "01", "从模型到 Agent",
        [
            runs("模型只出下一步；", 32, NAVY, True),
            runs("运行时在 Harness。", 32, NAVY, True),
        ],
        "本章先钉三层关系，下一页展开核心架构。",
        "ch01.png", 3,
    )
    bullets = [
        ("chip", "模型不执行、不记会话。"),
        ("layers", "Harness 给工作区、工具、沙箱和循环。"),
        ("puzzle", "Cordis 把能力做成可装卸插件。"),
    ]
    y = 400
    for ic, t in bullets:
        icon(s, ic, "navy", 780, y, 28)
        rect(s, 818, y + 8, 3, 24, GOLD)
        label(s, 836, y, 1000, 40, t, size=16, color=INK)
        y += 56


def slide_04(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "核心架构 · Model → Harness → Cordis", 4)
    claim_center(s, runs("模型只出下一步  →  ", 16, INK) + runs("Harness (dsh)", 16, GOLD, True) + runs(" 给工作区、工具、沙箱和会话  →  ", 16, INK) + runs("Cordis", 16, GOLD, True) + runs(" 把能力做成可装卸插件", 16, INK), y=68, h=52)
    chevs = [
        (NAVY, "1", "chip", "模型 — 生成下一步", "不执行  ·  不记会话"),
        (BLUE, "2", "wrench", "Harness · dsh", "workspace · tools · sandbox · sessions · loop"),
        (NAVY, "3", "puzzle", "Cordis", "mount · unmount · reversible effects"),
    ]
    x = 48
    for fill, n, ic, title, sub in chevs:
        chevron(s, x, 140, 600, 200, fill)
        gold_disc(s, x + 20, 164, 36, n)
        icon(s, ic, "white", x + 24, 214, 34)
        label(s, x + 70, 168, 460, 40, title, size=16, bold=True, color=WHITE)
        label(s, x + 70, 216, 460, 72, sub, size=12, color=PALE)
        x += 610
    cards = [
        ("chip", "模型：只负责生成下一步", ["不执行工具", "不落盘会话"]),
        ("wrench", "Harness · dsh", ["workspace · tools · skills", "sessions · sandbox · storage", "loop · scheduling · UI"]),
        ("puzzle", "Cordis 内核", ["services · typed events", "reversible effects", "no privileged core"]),
    ]
    x = 48
    for ic, title, bullets in cards:
        rect(s, x, 380, 592, 560, WHITE, radius=10, line=PALE, line_pt=1.1)
        rect(s, x, 380, 592, 56, NAVY)
        icon(s, ic, "white", x + 16, 392, 28)
        label(s, x + 52, 380, 520, 56, title, size=14, bold=True, color=WHITE)
        yy = 460
        for b in bullets:
            oval(s, x + 24, yy + 8, 12, 12, GOLD)
            label(s, x + 48, yy, 520, 40, b, size=14, color=INK)
            if len(bullets) > 1:
                rect(s, x + 48, yy + 44, 500, 1, PALE)
            yy += 72
        x += 616


def slide_05(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "Harness 负责什么", 5)
    claim_center(
        s,
        runs("模型看不见的", 20, INK, True) + runs("运行时", 20, GOLD, True) + runs("，都在这一层。", 20, INK, True),
        y=64, h=48,
    )
    # hub
    oval(s, 848, 340, 224, 224, BLUE)
    icon(s, "chip", "white", 924, 368, 44)
    label(s, 848, 416, 224, 36, "Harness · dsh", size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    label(s, 848, 452, 224, 28, "编排 · 隔离 · 权限", size=11, color=PALE, align=PP_ALIGN.CENTER)
    label(s, 848, 476, 224, 28, "状态 · 生命周期", size=11, color=PALE, align=PP_ALIGN.CENTER)

    g1 = rect(s, 48, 128, 640, 430, WHITE, radius=14, line=NAVY, line_pt=1.15)
    textbox(s, 68, 140, 600, 36, [runs("01 ", 14, GOLD, True) + runs("环境与边界", 16, NAVY, True)])
    label(s, 68, 176, 600, 28, "定义运行的容器、数据与边界。", size=12, color=MUTED)
    item_row(s, 68, 220, "folder", "workspace", "工作区隔离与项目边界，决定可见的代码与资源。")
    item_row(s, 68, 292, "cube", "sandbox", "沙箱环境与依赖，隔离执行，避免互相影响。")
    item_row(s, 68, 364, "database", "storage", "持久化与缓存，管理模型与工具的数据。")

    g2 = rect(s, 1232, 128, 640, 430, WHITE, radius=14, line=NAVY, line_pt=1.15)
    textbox(s, 1252, 140, 600, 36, [runs("02 ", 14, GOLD, True) + runs("执行与能力", 16, NAVY, True)])
    label(s, 1252, 176, 600, 28, "提供模型可调用的能力与接口。", size=12, color=MUTED)
    item_row(s, 1252, 220, "wrench", "tools", "注册与调用外部工具，执行真实世界的操作。")
    item_row(s, 1252, 292, "puzzle", "skills", "封装可复用的能力，组合出更复杂的行为。")
    item_row(s, 1252, 364, "monitor", "UI", "提供 Web UI 与交互入口，展示状态与结果。")

    g3 = rect(s, 280, 580, 1360, 200, WHITE, radius=14, line=NAVY, line_pt=1.15)
    textbox(s, 300, 588, 800, 32, [runs("03 ", 14, GOLD, True) + runs("持续运行", 16, NAVY, True)])
    label(s, 300, 618, 800, 24, "维持对话与任务的连续性。", size=12, color=MUTED)
    triples = [
        (320, "chat", "sessions", "管理会话状态与历史，支持多轮对话与恢复。"),
        (760, "loop", "loop", "维护事件循环与流转，驱动任务持续进行。"),
        (1200, "clock", "scheduling", "调度定时与延迟任务，触发与重试策略。"),
    ]
    for x, ic, title, gloss in triples:
        item_row(s, x, 652, ic, title, gloss)

    connector(s, 688, 300, 848, 430, NAVY, 1.35)
    connector(s, 1232, 300, 1072, 430, NAVY, 1.35)
    connector(s, 960, 564, 960, 580, NAVY, 1.35)
    oval(s, 678, 288, 16, 16, WHITE, line=NAVY, line_pt=1.2)
    oval(s, 1224, 288, 16, 16, WHITE, line=NAVY, line_pt=1.2)
    oval(s, 952, 560, 16, 16, WHITE, line=NAVY, line_pt=1.2)

    conclusion_bar(s, "结论：Harness 提供模型运行所需的一切底层能力，让模型专注于思考与推理，而无需感知基础设施的复杂性。", y=868)


def slide_06(prs, blank):
    s = prs.slides.add_slide(blank)
    chapter_page(
        s, "02", "Everything is a Plugin",
        [
            runs("能力不是写死在核心里的", 30, NAVY, True),
            runs("特权，而是可装卸插件。", 32, NAVY, True),
        ],
        "下一页看 Cordis 内核，再看 packages 与 Profiles。",
        "ch02.png", 6,
    )


def slide_07(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "Cordis 内核", 7)
    rect(s, 80, 72, 1760, 48, WHITE, radius=12, line=PALE, line_pt=1.1)
    claim_center(
        s,
        runs("services · typed events · ", 16, INK) + runs("reversible", 16, GOLD, True) + runs(" effects  ；  ", 16, INK) + runs("无特权核心", 16, NAVY, True),
        y=72, h=48,
    )
    oval(s, 820, 280, 280, 280, WHITE, line=NAVY, line_pt=3.0)
    oval(s, 848, 308, 224, 224, NAVY)
    textbox(
        s, 848, 308, 224, 224,
        [runs("Cordis", 20, WHITE, True), runs("内核", 14, PALE)],
        align=PP_ALIGN.CENTER,
    )
    nodes = [
        (860, 160, "cloud", "1", "services", "能力以服务挂上"),
        (240, 560, "tag", "2", "typed events", "事件有类型"),
        (1220, 560, "arrows", "3", "reversible effects", "装上与卸下都可逆"),
    ]
    for x, y, ic, n, title, gloss in nodes:
        oval(s, x, y, 88, 88, WHITE, line=BLUE, line_pt=1.5)
        icon(s, ic, "blue", x + 22, y + 22, 44)
        gold_disc(s, x + 100, y + 6, 32, n, size=11)
        label(s, x + 140, y + 4, 480, 28, title, size=15, bold=True, color=NAVY, font=MONO, wrap=False)
        label(s, x + 140, y + 42, 480, 32, gloss, size=13, color=MUTED)
    connector(s, 960, 280, 904, 256, BLUE, 1.1, dash=MSO_LINE_DASH_STYLE.DASH)
    connector(s, 848, 480, 508, 604, BLUE, 1.1, dash=MSO_LINE_DASH_STYLE.DASH)
    connector(s, 1072, 480, 1364, 604, BLUE, 1.1, dash=MSO_LINE_DASH_STYLE.DASH)
    rect(s, 56, 860, 1808, 72, PALE, radius=12)
    # keep pale bar with three facts
    thirds = [
        (80, "shield", "no privileged core"),
        (680, "doc", "快照来源 cordiverse/cordis"),
        (1280, "doc", "arXiv:2608.25512"),
    ]
    for x, ic, t in thirds:
        icon(s, ic, "navy", x, 878, 32)
        color = BLUE if "cordiverse" in t or "arXiv" in t else NAVY
        label(s, x + 40, 860, 520, 72, t, size=14, bold=True, color=color)


def slide_08(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "插件能力地图", 8)
    claim_center(s, runs("真实 packages 围着 Cordis 内核，不发明层级。", 16, INK), y=64, h=40)
    cx, cy = 1000, 560
    for i, (r, col) in enumerate([(140, PALE), (250, PALE), (360, PALE), (470, PALE)]):
        ring(s, cx - r, cy - r, r * 2, r * 2, col, 1.15)
    oval(s, cx - 78, cy - 78, 156, 156, NAVY)
    label(s, cx - 78, cy - 78, 156, 156, "Cordis\n内核", size=14, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    rings = [
        (140, [("core", -90), ("boot", 30), ("bundle", 150)]),
        (250, [("shell", -90), ("fs", -30), ("sandbox", 30), ("mcp", 90), ("lsp", 150), ("terminal", 210)]),
        (360, [("session", -90), ("llm", -30), ("plan", 30), ("workflow", 90), ("jobs", 160), ("schedule", 210)]),
        (470, [("web", -90), ("sdk", -20), ("skill", 30), ("acp", 90), ("jobs", 150), ("client", 210)]),
    ]
    # avoid duplicate jobs on outer — use client/acp/sdk/web/skill already; outer jobs -> skip
    rings[3] = (470, [("web", -80), ("sdk", -20), ("skill", 35), ("acp", 90), ("client", 160), ("host", 210)])
    labels_y = [(140, "运行时"), (250, "工具"), (360, "智能体"), (470, "入口")]
    for r, name in labels_y:
        label(s, cx - 60, cy - r - 28, 120, 24, name, size=11, color=GOLD, align=PP_ALIGN.CENTER)
    for r, items in rings:
        for name, deg in items:
            ang = math.radians(deg)
            pkg(s, cx + r * math.cos(ang), cy + r * math.sin(ang), name, 120 if len(name) < 8 else 132)
    # safety column
    label(s, 48, 140, 160, 28, "安全", size=12, color=MUTED)
    for i, name in enumerate(["guard", "credentials", "identity", "hooks"]):
        pkg(s, 140, 200 + i * 70, name, 160)
        connector(s, 220, 200 + i * 70, 620, 500, PALE, 0.9)


def slide_09(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "Profiles 与 Bundles", 9)
    claim_left(
        s,
        runs("overlay 组合切形态，", 18, INK, True) + runs("不改源码", 18, GOLD, True) + runs("。", 16, INK, True),
        y=68, h=44,
    )
    layers = [
        (NAVY, "globe", "acp (profile)", "面向 Agent 控制平面与编排场景"),
        (BLUE, "terminal", "sdk-minimal (profile)", "最小 SDK 能力集合"),
        (NAVY, "package", "sdk (profile)", "面向集成与二次开发"),
        (BLUE, "globe", "headless (profile)", "无界面在线服务与 API"),
        (NAVY, "monitor", "web (profile)", "默认 Web 应用形态"),
    ]
    y = 140
    widths = [1180, 1240, 1300, 1360, 1420]
    for (fill, ic, name, gloss), w in zip(layers, widths):
        rect(s, 56, y, w, 72, fill, radius=10)
        icon(s, ic, "white", 76, y + 18, 36)
        label(s, 124, y, 360, 72, name, size=15, bold=True, color=WHITE, font=MONO)
        rect(s, 500, y + 16, 2, 40, WHITE)
        label(s, 520, y, w - 480, 72, gloss, size=14, color=PALE)
        y += 82
    rect(s, 56, y, 1500, 76, PALE, radius=10, line=BLUE, line_pt=1.25)
    icon(s, "layers", "navy", 76, y + 20, 36)
    label(s, 124, y, 1400, 76, "dsh-base — web / headless / sdk / acp 的第一层", size=15, bold=True, color=NAVY)
    oval(s, 1620, 220, 16, 16, GOLD)
    connector(s, 1636, 228, 1680, 228, GOLD, 1.2)
    label(s, 1580, 250, 300, 80, "只改配置组合，不改源码。", size=14, bold=True, color=GOLD)
    rect(s, 1580, 340, 300, 64, WHITE, radius=10, line=GOLD, line_pt=1.25)
    label(s, 1580, 340, 300, 64, "npx @deepseek-ai/dsh web", size=11, bold=True, color=GOLD, align=PP_ALIGN.CENTER, font=MONO)


def slide_10(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "一次 Turn", 10)
    label(s, 80, 72, 1760, 48, "官方 turn 事件序。", size=22, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    steps = [
        (NAVY, WHITE, "1", "turn/start", "开始"),
        (PALE, NAVY, "2", "step", "一步"),
        (NAVY, WHITE, "3", "llm", "模型"),
        (PALE, NAVY, "4", "tool", "工具"),
        (NAVY, WHITE, "5", "turn/end", "结束"),
    ]
    x = 56
    for i, (fill, tc, n, title, gloss) in enumerate(steps):
        rect(s, x, 200, 300, 280, fill, radius=14)
        gold_disc(s, x + 122, 228, 40, n)
        label(s, x, 290, 300, 56, title, size=16, bold=True, color=tc, align=PP_ALIGN.CENTER, font=MONO)
        label(s, x, 348, 300, 40, gloss, size=14, color=tc if fill == PALE else PALE, align=PP_ALIGN.CENTER)
        if i < 4:
            connector(s, x + 300, 340, x + 340, 340, NAVY, 1.6, arrow_end=True)
        x += 372
    oval(s, 80, 560, 14, 14, NAVY)
    rect(s, 90, 566, 1740, 2, NAVY)
    oval(s, 1826, 560, 14, 14, NAVY)
    label(s, 80, 600, 1760, 48, "模型只出现在 llm；执行与记忆不在模型里。", size=16, bold=True, color=NAVY, align=PP_ALIGN.CENTER)


def slide_11(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "工具管线与会话日志", 11)
    claim_center(
        s,
        runs("模型可见状态必须能从", 16, INK, True) + runs("会话日志", 16, GOLD, True) + runs("重建。", 16, INK, True),
        y=64, h=44,
    )
    pipe = [
        (NAVY, "1", "play", "Pre-Execute", ["选择工具", "准备参数与上下文"]),
        (BLUE, "2", "gear", "Execute", ["运行工具", "获得结果与事件"]),
        (NAVY, "3", "doc", "Post-Execute", ["模型更新状态", "生成下一步动作或回复"]),
    ]
    y = 140
    for fill, n, ic, title, bullets in pipe:
        gold_disc(s, 56, y + 28, 40, n)
        rect(s, 112, y, 860, 56, fill)
        icon(s, ic, "white", 128, y + 12, 32)
        label(s, 172, y, 760, 56, title, size=16, bold=True, color=WHITE, font=MONO)
        rect(s, 112, y + 56, 860, 88, WHITE, radius=0, line=PALE, line_pt=1.0)
        label(s, 140, y + 64, 800, 36, "·  " + bullets[0], size=14, color=INK)
        label(s, 140, y + 98, 800, 36, "·  " + bullets[1], size=14, color=INK)
        y += 196
        if n != "3":
            connector(s, 76, y - 20, 76, y + 8, GOLD, 1.8, arrow_end=True)
    connector(s, 990, 430, 1080, 430, GOLD, 2.2, arrow_end=True)
    chain = [
        (GOLD, PALE, "notebook", "会话日志", "记录：动作、参数、结果、事件、时间"),
        (BLUE, PALE, "loop", "重建 (Reconstruct)", "按顺序回放，应用状态转移规则"),
        (BLUE, PALE, "eye", "模型可见状态", "模型在该点看到的所有上下文与结果"),
    ]
    y = 160
    for border, fill, ic, title, gloss in chain:
        rect(s, 1100, y, 760, 160, WHITE, radius=12, line=border, line_pt=1.5)
        icon(s, ic, "gold" if border == GOLD else "blue", 1124, y + 24, 36)
        label(s, 1172, y + 16, 660, 40, title, size=16, bold=True, color=NAVY)
        label(s, 1172, y + 60, 660, 72, gloss, size=13, color=MUTED)
        y += 200
        if title != "模型可见状态":
            connector(s, 1480, y - 40, 1480, y, BLUE, 1.2)


def slide_12(prs, blank):
    s = prs.slides.add_slide(blank)
    chapter_page(
        s, "03", "运行、扩展与治理",
        [
            runs("会跑、能加插件、", 32, NAVY, True),
            runs("知道 ", 32, NAVY, True) + runs("Preview", 32, GOLD, True) + runs(" 停在哪里。", 32, NAVY, True),
        ],
        "下一页给真实入口，再给扩展契约与 SAFETY。",
        "ch03.png", 12,
    )


def slide_13(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "产品入口", 13)
    rect(s, 48, 72, 1180, 860, WHITE, radius=14, line=NAVY, line_pt=1.15)
    picture(s, ASSETS / "shot-docs.png", 64, 88, 1148, 780, rounded=True)
    label(s, 64, 876, 1148, 40, "官方文档 · 使用 Web UI", size=12, color=MUTED, align=PP_ALIGN.CENTER)
    rails = [
        (GOLD, "globe", "Web (推荐)", "官方 Web 界面，快速上手。"),
        (NAVY, "code", "Headless", "无界面服务，适合集成与自动化。"),
        (NAVY, "package", "SDK", "面向集成与二次开发。"),
        (NAVY, "layers", "ACP", "Agent 控制平面。"),
    ]
    y = 72
    for border, ic, title, gloss in rails:
        rect(s, 1260, y, 612, 132, WHITE, radius=12, line=border, line_pt=1.6)
        icon(s, ic, "gold" if border == GOLD else "navy", 1280, y + 24, 36)
        label(s, 1328, y + 16, 520, 40, title, size=16, bold=True, color=GOLD if border == GOLD else NAVY)
        label(s, 1328, y + 60, 520, 52, gloss, size=12, color=MUTED)
        y += 148
    rect(s, 1260, y, 612, 72, PALE, radius=10)
    icon(s, "terminal", "gold", 1280, y + 20, 28)
    label(s, 1320, y, 540, 72, "npx @deepseek-ai/dsh web", size=13, bold=True, color=GOLD, font=MONO)


def slide_14(prs, blank):
    s = prs.slides.add_slide(blank)
    evidence_chrome(s, "如何扩展", 14)
    stages = [
        (NAVY, "1", "doc", "Service Definition", "定义服务"),
        (BLUE, "2", "gear", "Provider", "提供实现"),
        (NAVY, "3", "user", "Consumer", "消费能力"),
    ]
    x = 48
    for fill, n, ic, title, gloss in stages:
        chevron(s, x, 88, 600, 220, fill)
        gold_disc(s, x + 20, 112, 36, n)
        icon(s, ic, "white", x + 28, 164, 36)
        label(s, x + 80, 140, 460, 48, title, size=16, bold=True, color=WHITE, font=MONO)
        label(s, x + 80, 188, 460, 40, gloss, size=14, color=PALE)
        x += 620
    rect(s, 48, 360, 1824, 620, WHITE, radius=12, line=NAVY, line_pt=1.2)
    rect(s, 48, 360, 1824, 64, NAVY)
    icon(s, "shield", "white", 72, 376, 32)
    label(s, 116, 360, 600, 64, "风险与治理", size=16, bold=True, color=WHITE)
    risks = [
        ("eye", NAVY, "Developer Preview", "功能可能随时变更"),
        ("link", NAVY, "compat 会破", "不保证向后兼容"),
        ("warning", DANGER, "先读 SAFETY.md", "了解限制与风险"),
    ]
    x = 80
    for i, (ic, col, title, gloss) in enumerate(risks):
        oval(s, x + 220, 460, 72, 72, PALE)
        icon(s, ic, "navy" if col != DANGER else "gold", x + 234, 474, 44)
        label(s, x, 548, 560, 48, title, size=18, bold=True, color=col, align=PP_ALIGN.CENTER)
        label(s, x, 600, 560, 40, gloss, size=14, color=MUTED, align=PP_ALIGN.CENTER)
        if i < 2:
            rect(s, x + 572, 470, 2, 220, PALE)
        x += 600


def slide_15(prs, blank):
    s = prs.slides.add_slide(blank)
    canvas(s)
    right_blade(s)
    picture(s, ART / "close-hub.png", 1180, 80, 720, 900)
    wordmark(s, 72, 40, 58)
    rect(s, 72, 120, 200, 32, WHITE, radius=16, line=BLUE, line_pt=1.1)
    label(s, 72, 120, 200, 32, "独立技术解读", size=11, color=NAVY, align=PP_ALIGN.CENTER)
    label(s, 72, 172, 980, 72, "开始使用", size=40, bold=True, color=NAVY)
    takes = ["模型只出下一步", "一切皆插件", "用 profile 切形态，不改源码"]
    y = 268
    for i, t in enumerate(takes, 1):
        gold_disc(s, 72, y, 40, str(i))
        label(s, 128, y, 900, 40, t, size=18, bold=True, color=NAVY)
        y += 72
    icon(s, "terminal", "gold", 72, 520, 32)
    label(s, 116, 516, 900, 44, "npx @deepseek-ai/dsh web", size=18, bold=True, color=GOLD, font=MONO)
    label(
        s, 72, 572, 1040, 48,
        "github.com/deepseek-ai/deepseek-harness  ·  docs  ·  deepseek.com/harness",
        size=12, color=BLUE,
    )


def audit(prs) -> None:
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    full = 0
    pics = 0
    for slide in prs.slides:
        for sh in slide.shapes:
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                pics += 1
                if abs(sh.width - W) < 20000 and abs(sh.height - H) < 20000:
                    full += 1
    print("pictures", pics, "full_page", full, "slides", len(prs.slides))
    if full:
        raise SystemExit(f"full-page PNG slides: {full}")


def build() -> Path:
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    blank = prs.slide_layouts[6]
    for fn in (
        slide_01, slide_02, slide_03, slide_04, slide_05,
        slide_06, slide_07, slide_08, slide_09, slide_10,
        slide_11, slide_12, slide_13, slide_14, slide_15,
    ):
        fn(prs, blank)
        footer_bar(prs.slides[-1])
    audit(prs)
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / "DeepSeek-Harness-intro.pptx"
    prs.save(dest)
    return dest


if __name__ == "__main__":
    p = build()
    print(p, p.stat().st_size)
