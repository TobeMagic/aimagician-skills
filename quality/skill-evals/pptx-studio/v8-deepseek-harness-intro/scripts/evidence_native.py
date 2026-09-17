#!/usr/bin/env python3
"""Native-shape evidence pages. All copy is PowerPoint text; only official screenshots are photos."""

from __future__ import annotations

import math

from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

import pptx_kit as kit
from pptx_kit import (
    ASSETS,
    BLUE,
    DANGER,
    GOLD,
    INK,
    MONO,
    MUTED,
    NAVY,
    PALE,
    WHITE,
    chevron,
    conclusion_bar,
    connector,
    gold_disc,
    icon,
    interlock_chevron,
    label,
    oval,
    picture,
    rect,
    rgb_line,
    runs,
    textbox,
)

GOLD_PALE = RGBColor(0xF6, 0xF0, 0xE4)


def ring(slide, x, y, w, h, color=PALE, pt=1.35):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, *kit.px(x, y, w, h))
    sh.fill.background()
    rgb_line(sh, color, pt)
    kit.no_shadow(sh)
    return sh


def pkg(slide, cx, cy, name, w=118, h=32):
    rect(slide, cx - w / 2, cy - h / 2, w, h, NAVY, radius=12)
    label(slide, cx - w / 2, cy - h / 2, w, h, name, size=11, color=WHITE, align=PP_ALIGN.CENTER, font=MONO)


def item_row(slide, x, y, ic, title, gloss, tone="navy", w=580):
    rect(slide, x, y, w, 68, WHITE, radius=8, line=PALE, line_pt=0.9)
    rect(slide, x + 8, y + 14, 40, 40, PALE, radius=8)
    icon(slide, ic, tone, x + 14, y + 20, 28)
    label(slide, x + 56, y + 6, w - 70, 24, title, size=14, bold=True, color=NAVY, font=MONO)
    label(slide, x + 56, y + 32, w - 70, 28, gloss, size=11, color=MUTED)


def ev04(s):
    textbox(
        s,
        56,
        68,
        1808,
        48,
        [runs("模型只出下一步  →  ", 16, INK) + runs("Harness (dsh)", 16, GOLD, True) + runs(" 给工作区、工具、沙箱和会话  →  ", 16, INK) + runs("Cordis", 16, GOLD, True) + runs(" 把能力做成可装卸插件", 16, INK)],
        align=PP_ALIGN.CENTER,
    )
    chevs = [
        (NAVY, "1", "chip", "模型 — 生成下一步", "不执行  ·  不记会话"),
        (BLUE, "2", "wrench", "Harness · dsh", "workspace · tools · sandbox · sessions · loop"),
        (NAVY, "3", "puzzle", "Cordis", "mount · unmount · reversible effects"),
    ]
    x = 56
    for i, (fill, n, ic, title, sub) in enumerate(chevs):
        interlock_chevron(s, x, 132, 600, 210, fill, lead=(i == 0))
        gold_disc(s, x + 22, 152, 36, n)
        icon(s, ic, "white", x + 28, 204, 34)
        label(s, x + 76, 156, 460, 40, title, size=16, bold=True, color=WHITE)
        label(s, x + 76, 216, 460, 72, sub, size=12, color=PALE)
        x += 608
    cards = [
        ("chip", "模型：只负责生成下一步", ["不执行工具", "不落盘会话"]),
        ("wrench", "Harness · dsh", ["workspace · tools · skills", "sessions · sandbox · storage", "loop · scheduling · UI"]),
        ("puzzle", "Cordis 内核", ["services · typed events", "reversible effects", "no privileged core"]),
    ]
    x = 56
    for ic, title, bullets in cards:
        rect(s, x + 280, 348, 2, 36, GOLD)
        rect(s, x, 384, 592, 560, WHITE, radius=10, line=PALE, line_pt=1.1)
        rect(s, x, 384, 592, 56, NAVY)
        icon(s, ic, "white", x + 16, 396, 28)
        label(s, x + 52, 384, 520, 56, title, size=14, bold=True, color=WHITE)
        yy = 460
        for b in bullets:
            oval(s, x + 24, yy + 8, 12, 12, GOLD)
            label(s, x + 48, yy, 520, 40, b, size=14, color=INK)
            if len(bullets) > 1:
                rect(s, x + 48, yy + 44, 500, 1, PALE)
            yy += 72
        x += 616


def ev05(s):
    textbox(
        s,
        56,
        64,
        1808,
        48,
        [runs("模型看不见的", 20, INK, True) + runs("运行时", 20, GOLD, True) + runs("，都在这一层。", 20, INK, True)],
        align=PP_ALIGN.CENTER,
    )
    oval(s, 848, 300, 224, 224, BLUE)
    icon(s, "chip", "white", 924, 328, 44)
    label(s, 848, 376, 224, 36, "Harness · dsh", size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    label(s, 848, 412, 224, 28, "编排 · 隔离 · 权限", size=11, color=PALE, align=PP_ALIGN.CENTER)
    label(s, 848, 440, 224, 28, "状态 · 生命周期", size=11, color=PALE, align=PP_ALIGN.CENTER)

    rect(s, 48, 120, 640, 500, WHITE, radius=14, line=NAVY, line_pt=1.15)
    textbox(s, 68, 132, 600, 36, [runs("01 ", 14, GOLD, True) + runs("环境与边界", 16, NAVY, True)])
    label(s, 68, 168, 600, 28, "定义运行的容器、数据与边界。", size=12, color=MUTED)
    item_row(s, 68, 204, "folder", "workspace", "工作区隔离与项目边界，决定可见的代码与资源。")
    item_row(s, 68, 280, "cube", "sandbox", "沙箱环境与依赖，隔离执行，避免互相影响。")
    item_row(s, 68, 356, "database", "storage", "持久化与缓存，管理模型与工具的数据。")

    rect(s, 1232, 120, 640, 500, WHITE, radius=14, line=NAVY, line_pt=1.15)
    textbox(s, 1252, 132, 600, 36, [runs("02 ", 14, GOLD, True) + runs("执行与能力", 16, NAVY, True)])
    label(s, 1252, 168, 600, 28, "提供模型可调用的能力与接口。", size=12, color=MUTED)
    item_row(s, 1252, 204, "wrench", "tools", "注册与调用外部工具，执行真实世界的操作。")
    item_row(s, 1252, 280, "puzzle", "skills", "封装可复用的能力，组合出更复杂的行为。")
    item_row(s, 1252, 356, "monitor", "UI", "提供 Web UI 与交互入口，展示状态与结果。")

    rect(s, 200, 640, 1520, 200, WHITE, radius=14, line=NAVY, line_pt=1.15)
    textbox(s, 220, 648, 800, 32, [runs("03 ", 14, GOLD, True) + runs("持续运行", 16, NAVY, True)])
    label(s, 220, 678, 800, 24, "维持对话与任务的连续性。", size=12, color=MUTED)
    for x, ic, title, gloss in (
        (220, "chat", "sessions", "管理会话状态与历史，支持多轮对话与恢复。"),
        (720, "loop", "loop", "维护事件循环与流转，驱动任务持续进行。"),
        (1220, "clock", "scheduling", "调度定时与延迟任务，触发与重试策略。"),
    ):
        item_row(s, x, 708, ic, title, gloss, w=470)

    connector(s, 688, 300, 848, 400, NAVY, 1.35)
    connector(s, 1232, 300, 1072, 400, NAVY, 1.35)
    connector(s, 960, 524, 960, 640, NAVY, 1.35)
    oval(s, 678, 288, 16, 16, WHITE, line=NAVY, line_pt=1.2)
    oval(s, 1224, 288, 16, 16, WHITE, line=NAVY, line_pt=1.2)
    oval(s, 952, 520, 16, 16, WHITE, line=NAVY, line_pt=1.2)
    conclusion_bar(s, "结论：Harness 提供模型运行所需的底层能力；模型不必感知基础设施。", y=940)


def ev07(s):
    rect(s, 80, 72, 1760, 48, WHITE, radius=12, line=PALE, line_pt=1.1)
    textbox(
        s,
        80,
        72,
        1760,
        48,
        [runs("services · typed events · ", 16, INK) + runs("reversible effects", 16, GOLD, True) + runs("  ；  无特权核心", 16, NAVY, True)],
        align=PP_ALIGN.CENTER,
    )
    orb = ring(s, 560, 200, 800, 560, PALE, 1.15)
    rgb_line(orb, PALE, 1.15, dash=MSO_LINE_DASH_STYLE.DASH)
    oval(s, 820, 300, 280, 280, WHITE, line=NAVY, line_pt=3.0)
    oval(s, 848, 328, 224, 224, NAVY)
    textbox(s, 848, 328, 224, 224, [runs("Cordis", 22, WHITE, True), runs("内核", 14, PALE)], align=PP_ALIGN.CENTER)
    nodes = [
        (860, 148, "cloud", "1", "services", "能力以服务挂上"),
        (240, 560, "tag", "2", "typed events", "事件有类型"),
        (1220, 560, "arrows", "3", "reversible effects", "装上与卸下都可逆"),
    ]
    for x, y, ic, n, title, gloss in nodes:
        oval(s, x, y, 88, 88, PALE, line=BLUE, line_pt=1.5)
        icon(s, ic, "blue", x + 22, y + 22, 44)
        gold_disc(s, x + 100, y + 6, 32, n, size=11)
        label(s, x + 140, y + 4, 480, 28, title, size=15, bold=True, color=NAVY, font=MONO, wrap=False)
        rect(s, x + 140, y + 34, 120, 2, GOLD)
        label(s, x + 140, y + 42, 480, 32, gloss, size=13, color=MUTED)
    connector(s, 960, 300, 904, 236, NAVY, 1.1)
    connector(s, 848, 500, 508, 604, NAVY, 1.1)
    connector(s, 1072, 500, 1364, 604, NAVY, 1.1)
    rect(s, 56, 860, 1808, 72, GOLD_PALE, radius=12)
    for x, ic, t, col in (
        (80, "shield", "no privileged core", NAVY),
        (680, "doc", "快照来源 cordiverse/cordis", BLUE),
        (1280, "doc", "arXiv:2608.25512", BLUE),
    ):
        icon(s, ic, "gold", x, 878, 32)
        label(s, x + 40, 860, 520, 72, t, size=14, bold=True, color=col)


def ev08(s):
    label(s, 80, 64, 1760, 40, "真实 packages 围着 Cordis 内核，不发明层级。", size=16, color=INK, align=PP_ALIGN.CENTER)
    cx, cy = 1000, 560
    for r in (140, 250, 360, 470):
        ring(s, cx - r, cy - r, r * 2, r * 2, PALE, 1.15)
    oval(s, cx - 78, cy - 78, 156, 156, NAVY)
    textbox(
        s,
        cx - 78,
        cy - 78,
        156,
        156,
        [runs("Cordis", 16, WHITE, True), runs("内核", 12, PALE)],
        align=PP_ALIGN.CENTER,
    )
    for r, name in ((140, "运行时"), (250, "工具"), (360, "智能体"), (470, "入口")):
        label(s, cx - 60, cy - r - 28, 120, 24, name, size=11, color=MUTED, align=PP_ALIGN.CENTER)
    rings = [
        (140, [("core", -90), ("boot", 30), ("bundle", 150)]),
        (250, [("shell", -90), ("fs", -30), ("sandbox", 30), ("mcp", 90), ("lsp", 150), ("terminal", 210)]),
        (360, [("session", -90), ("llm", -30), ("plan", 30), ("workflow", 90), ("jobs", 160), ("schedule", 210)]),
        (470, [("web", -80), ("sdk", -20), ("skill", 35), ("acp", 90), ("client", 160), ("host", 210)]),
    ]
    for r, items in rings:
        for name, deg in items:
            ang = math.radians(deg)
            pkg(s, cx + r * math.cos(ang), cy + r * math.sin(ang), name, 120 if len(name) < 8 else 132)
    label(s, 48, 140, 160, 28, "安全", size=12, color=MUTED)
    for i, name in enumerate(["guard", "credentials", "identity", "hooks"]):
        pkg(s, 140, 200 + i * 70, name, 160)
        connector(s, 220, 200 + i * 70, 620, 500, PALE, 0.9)


def ev09(s):
    textbox(
        s,
        56,
        68,
        1400,
        44,
        [runs("overlay 组合切形态，", 18, INK, True) + runs("不改源码", 18, GOLD, True) + runs("。", 16, INK, True)],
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


def ev10(s):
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
        pale = tc if fill == PALE else PALE
        label(s, x, 348, 300, 40, gloss, size=14, color=pale, align=PP_ALIGN.CENTER)
        if i < 4:
            connector(s, x + 300, 340, x + 340, 340, NAVY, 1.6, arrow_end=True)
        x += 372
    oval(s, 80, 560, 14, 14, NAVY)
    rect(s, 90, 566, 1740, 2, NAVY)
    oval(s, 1826, 560, 14, 14, NAVY)
    label(s, 80, 600, 1760, 48, "模型只出现在 llm；执行与记忆不在模型里。", size=16, bold=True, color=NAVY, align=PP_ALIGN.CENTER)


def ev11(s):
    textbox(
        s,
        56,
        64,
        1808,
        44,
        [runs("模型可见状态必须能从", 16, INK, True) + runs("会话日志", 16, GOLD, True) + runs("重建。", 16, INK, True)],
        align=PP_ALIGN.CENTER,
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
        rect(s, 112, y + 56, 860, 88, WHITE, line=PALE, line_pt=1.0)
        label(s, 140, y + 64, 800, 36, "·  " + bullets[0], size=14, color=INK)
        label(s, 140, y + 98, 800, 36, "·  " + bullets[1], size=14, color=INK)
        y += 196
        if n != "3":
            connector(s, 76, y - 20, 76, y + 8, GOLD, 1.8, arrow_end=True)
    connector(s, 990, 430, 1080, 430, GOLD, 2.2, arrow_end=True)
    chain = [
        (GOLD, GOLD_PALE, "notebook", "会话日志", "记录：动作、参数、结果、事件、时间"),
        (BLUE, PALE, "loop", "重建 (Reconstruct)", "按顺序回放，应用状态转移规则"),
        (BLUE, PALE, "eye", "模型可见状态", "模型在该点看到的所有上下文与结果"),
    ]
    y = 160
    for border, fill, ic, title, gloss in chain:
        rect(s, 1100, y, 760, 160, fill, radius=12, line=border, line_pt=1.5)
        icon(s, ic, "gold" if border == GOLD else "blue", 1124, y + 24, 36)
        label(s, 1172, y + 16, 660, 40, title, size=16, bold=True, color=NAVY)
        label(s, 1172, y + 60, 660, 72, gloss, size=13, color=MUTED)
        y += 200
        if title != "模型可见状态":
            connector(s, 1480, y - 40, 1480, y, BLUE, 1.2)


def ev13(s):
    rect(s, 48, 72, 1180, 860, WHITE, radius=14, line=NAVY, line_pt=1.15)
    picture(s, ASSETS / "shot-docs.png", 64, 88, 1148, 780, rounded=True)
    label(s, 64, 876, 1148, 40, "官方文档 · 使用 Web UI", size=12, color=MUTED, align=PP_ALIGN.CENTER)
    rails = [
        (GOLD, "gold", "globe", "Web (推荐)", "官方 Web 界面，快速上手，开箱即用。"),
        (NAVY, "navy", "code", "Headless", "无界面服务，适合集成与自动化。"),
        (NAVY, "navy", "package", "SDK", "面向集成与二次开发。"),
        (NAVY, "navy", "layers", "ACP", "Agent 控制平面，连接更多能力。"),
    ]
    y = 72
    for border, tone, ic, title, gloss in rails:
        rect(s, 1260, y, 612, 132, WHITE, radius=12, line=border, line_pt=1.6)
        rect(s, 1280, y + 22, 48, 48, GOLD_PALE if border == GOLD else PALE, radius=10)
        icon(s, ic, tone, 1288, y + 30, 32)
        label(s, 1340, y + 16, 500, 40, title, size=16, bold=True, color=GOLD if border == GOLD else NAVY)
        label(s, 1340, y + 60, 500, 52, gloss, size=12, color=MUTED)
        y += 148
    rect(s, 1260, y, 612, 72, PALE, radius=10)
    icon(s, "terminal", "gold", 1280, y + 20, 28)
    label(s, 1320, y, 540, 72, "npx @deepseek-ai/dsh web", size=13, bold=True, color=GOLD, font=MONO)


def ev14(s):
    stages = [
        (NAVY, "1", "doc", "Service Definition", "定义服务"),
        (BLUE, "2", "gear", "Provider", "提供实现"),
        (NAVY, "3", "user", "Consumer", "消费能力"),
    ]
    x = 48
    for i, (fill, n, ic, title, gloss) in enumerate(stages):
        interlock_chevron(s, x, 88, 600, 220, fill, lead=(i == 0))
        gold_disc(s, x + 20, 112, 36, n)
        icon(s, ic, "white", x + 28, 164, 36)
        label(s, x + 80, 140, 460, 48, title, size=16, bold=True, color=WHITE, font=MONO)
        label(s, x + 80, 188, 460, 40, gloss, size=14, color=PALE)
        x += 620
    rect(s, 48, 360, 1824, 580, WHITE, radius=12, line=NAVY, line_pt=1.2)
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


DRAW = {
    4: ev04,
    5: ev05,
    7: ev07,
    8: ev08,
    9: ev09,
    10: ev10,
    11: ev11,
    13: ev13,
    14: ev14,
}
