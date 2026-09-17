#!/usr/bin/env python3
"""Native-editable PPTX: locked facts first, then layout grammar."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

OUT = Path(__file__).resolve().parent / "out"
NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x5E, 0xAA)
RED = RGBColor(0xC0, 0x00, 0x00)
INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x5C, 0x65, 0x70)
FILL = RGBColor(0xF3, 0xF5, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
HAIR = RGBColor(0xD0, 0xD5, 0xDC)
OURS = RGBColor(0xFF, 0xF3, 0xF0)

W = Inches(13.333)
H = Inches(7.5)
HD_H = Inches(0.50)
FT_H = Inches(0.34)
M = Inches(0.28)


def set_run(run, text, size=14, bold=False, color=INK, font="Microsoft YaHei"):
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = run._r.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", font)


def tb(slide, l, t, w, h, lines, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(l, t, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        set_run(run, line, size, bold, color)
    return box


def rect(slide, l, t, w, h, fill=None, line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, l, t, w, h)
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    return s


def chrome(slide, title, page):
    rect(slide, 0, 0, W, HD_H, NAVY)
    tb(slide, M, Inches(0.08), Inches(10.5), Inches(0.36), [title], 16, True, WHITE)
    tb(slide, Inches(11.2), Inches(0.08), Inches(1.8), Inches(0.36), [f"{page} / 15"], 14, False, WHITE, PP_ALIGN.RIGHT)
    rect(slide, 0, H - FT_H, W, FT_H, NAVY)
    tb(slide, M, H - FT_H + Emu(40000), Inches(10), Inches(0.28), ["xxx大学 · MDGFormer 硕士学位论文答辩"], 11, False, RGBColor(0xD7, 0xDE, 0xE8))
    tb(slide, Inches(11.2), H - FT_H + Emu(40000), Inches(1.8), Inches(0.28), [f"{page} / 15"], 11, False, RGBColor(0xD7, 0xDE, 0xE8), PP_ALIGN.RIGHT)


def add_table(slide, l, t, w, h, rows, ours_rows=None, size=13):
    ours_rows = ours_rows or set()
    n_rows, n_cols = len(rows), len(rows[0])
    shape = slide.shapes.add_table(n_rows, n_cols, l, t, w, h)
    tbl = shape.table
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = ""
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            is_ours = r in ours_rows
            color = WHITE if r == 0 else (RED if is_ours else INK)
            bold = r == 0 or is_ours
            run = p.add_run()
            set_run(run, str(val), size, bold, color)
            fill = NAVY if r == 0 else (OURS if is_ours else (FILL if r % 2 == 0 else WHITE))
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill
    return shape


def note_bar(slide, l, t, w, h, text):
    rect(slide, l, t, Inches(0.08), h, NAVY)
    rect(slide, l + Inches(0.08), t, w - Inches(0.08), h, FILL)
    tb(slide, l + Inches(0.22), t + Inches(0.06), w - Inches(0.32), h - Inches(0.08), [text], 13, False, INK)


def build() -> Path:
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H
    blank = prs.slide_layouts[6]

    # 1 cover — title-dominant, not four cards
    s = prs.slides.add_slide(blank)
    chrome(s, "xxx大学    硕士学位论文答辩", 1)
    tb(s, M, Inches(0.62), Inches(12.7), Inches(0.32), ["硕士学位论文答辩"], 14, True, MUTED)
    tb(s, M, Inches(0.92), Inches(12.7), Inches(0.85), ["MDGFormer"], 40, True, NAVY)
    tb(s, M, Inches(1.72), Inches(12.7), Inches(0.42), ["多尺度动态图交通速度预测方法"], 20, True, NAVY)
    rect(s, M, Inches(2.35), Inches(4.05), Inches(2.55), NAVY)
    tb(s, Inches(0.42), Inches(2.50), Inches(3.75), Inches(2.25), [
        "历史速度",
        "METR-LA 207 传感器 · 34272 步",
        "PEMS-BAY 325 传感器 · 52116 步",
        "采样 5 分钟 · 划分 70 / 10 / 20",
    ], 14, True, WHITE)
    rect(s, Inches(4.55), Inches(2.35), Inches(4.2), Inches(2.55), NAVY)
    tb(s, Inches(4.70), Inches(2.85), Inches(3.9), Inches(1.6), ["MDGFormer", "动态图 · 多尺度 · 课程学习"], 18, True, WHITE)
    rect(s, Inches(8.95), Inches(2.35), Inches(4.1), Inches(2.55), BLUE)
    tb(s, Inches(9.10), Inches(2.85), Inches(3.8), Inches(1.6), ["未来速度", "15 / 30 / 60 分钟 · 指标 MAE"], 18, True, WHITE)
    tb(s, M, Inches(5.15), Inches(6.2), Inches(0.28), ["答辩人"], 12, False, MUTED)
    tb(s, M, Inches(5.42), Inches(6.2), Inches(0.5), ["xxx"], 22, True, INK)
    tb(s, Inches(6.85), Inches(5.15), Inches(6.2), Inches(0.28), ["指导教师"], 12, False, MUTED)
    tb(s, Inches(6.85), Inches(5.42), Inches(6.2), Inches(0.5), ["xxx"], 22, True, INK)

    # 2 toc — four chapter bands
    s = prs.slides.add_slide(blank)
    chrome(s, "目录 · 四章主报告", 2)
    toc = [
        ("01", "研究背景", "任务、两套数据、三条工作", "第 3 页"),
        ("02", "实验设计", "同一划分、同一时域，五个模型一起比", "第 6 页"),
        ("03", "实验结果", "METR-LA、PEMS-BAY、消融、缺失与效率", "第 9 页"),
        ("04", "不足与展望", "日志性质、结构未展开、未外推", "第 14 页"),
    ]
    y = Inches(0.68)
    for n, title, sub, pg in toc:
        rect(s, M, y, Inches(12.75), Inches(1.48), FILL, HAIR)
        tb(s, M + Inches(0.18), y + Inches(0.42), Inches(1.1), Inches(0.7), [n], 28, True, NAVY)
        tb(s, Inches(1.55), y + Inches(0.22), Inches(9.0), Inches(0.5), [title], 20, True, NAVY)
        tb(s, Inches(1.55), y + Inches(0.78), Inches(9.0), Inches(0.5), [sub], 13, False, INK)
        tb(s, Inches(11.2), y + Inches(0.52), Inches(1.6), Inches(0.45), [pg], 14, False, MUTED, PP_ALIGN.RIGHT)
        y += Inches(1.55)

    # 3 chapter 01
    s = prs.slides.add_slide(blank)
    chrome(s, "01  研究背景", 3)
    tb(s, M, Inches(0.70), Inches(12.7), Inches(1.1), ["短时交通速度预测，用公开传感器基准。"], 26, True, NAVY)
    tb(s, M, Inches(2.20), Inches(12.7), Inches(2.2), [
        "用路上传感器记下的历史速度，预测未来 15、30、60 分钟的速度，指标是 MAE。数据是两套公开基准 METR-LA 和 PEMS-BAY。方法名 MDGFormer，三个部件是动态图、多尺度、课程学习。",
    ], 18, False, INK)
    tb(s, M, Inches(4.60), Inches(12.7), Inches(1.6), [
        "本章不报实验结果表。下一页把任务和两套数据铺开；第 5 页把三条工作写成一条路线。",
    ], 18, False, INK)

    # 4 task + data
    s = prs.slides.add_slide(blank)
    chrome(s, "任务与数据 · 两套公开传感器基准，同一协议", 4)
    tb(s, M, Inches(0.58), Inches(12.75), Inches(0.72), [
        "输入是公开路网传感器的历史速度，输出是未来 15、30、60 分钟速度，三个时域分别报 MAE。两套数据节点数和长度不同，采样和划分相同，所以后面可以按同一协议比五个模型。",
    ], 13, False, INK)
    add_table(s, M, Inches(1.32), Inches(12.75), Inches(2.15), [
        ["任务项", "规定"],
        ["输入", "历史速度（公开路网传感器）"],
        ["输出", "未来 15 / 30 / 60 分钟速度"],
        ["指标", "MAE，三个时域分别报"],
        ["采样", "5 分钟一步；15 分钟 = 3 步，30 分钟 = 6 步，60 分钟 = 12 步"],
        ["划分", "训练 70% · 验证 10% · 测试 20%，两套同一比例"],
        ["对照模型", "HA · DCRNN · Graph WaveNet · STFGNN · MDGFormer"],
    ], size=11)
    add_table(s, M, Inches(3.52), Inches(12.75), Inches(2.85), [
        ["字段", "METR-LA", "PEMS-BAY"],
        ["节点（传感器）", "207", "325"],
        ["时间步", "34272", "52116"],
        ["采样间隔", "5 分钟", "5 分钟"],
        ["序列长度", "34272 × 5 分钟 = 119 天", "52116 × 5 分钟 ≈ 181 天"],
        ["训练 70%", "23990 步", "36481 步"],
        ["验证 10%", "3427 步", "5212 步"],
        ["测试 20%", "6855 步", "10423 步"],
        ["预测时域", "15 / 30 / 60 分钟", "同左"],
        ["结果放在", "p9", "p10"],
    ], size=11)
    note_bar(s, M, Inches(6.42), Inches(12.75), Inches(0.62),
             "METR-LA 更短、节点更少；PEMS-BAY 更长、节点更多。采样都是 5 分钟，划分都是 70 / 10 / 20。全时域 MAE 分别在第 9、10 页。")

    # 5 work
    s = prs.slides.add_slide(blank)
    chrome(s, "主要工作 · 一条技术路线，三块对照实验", 5)
    tb(s, M, Inches(0.56), Inches(12.75), Inches(0.45), [
        "历史速度进 MDGFormer，出来的是 15、30、60 分钟速度。下面三块是对照实验，不是网络层数图。",
    ], 13, False, INK)
    rect(s, M, Inches(1.08), Inches(12.75), Inches(1.15), NAVY)
    tb(s, Inches(0.50), Inches(1.18), Inches(3.6), Inches(0.95), ["历史速度", "METR-LA 207 / 34272 · PEMS-BAY 325 / 52116"], 13, True, WHITE)
    tb(s, Inches(4.20), Inches(1.40), Inches(0.5), Inches(0.6), ["→"], 20, True, WHITE, PP_ALIGN.CENTER)
    tb(s, Inches(4.70), Inches(1.22), Inches(3.9), Inches(0.9), ["MDGFormer", "动态图 · 多尺度 · 课程学习"], 14, True, WHITE)
    tb(s, Inches(8.55), Inches(1.40), Inches(0.5), Inches(0.6), ["→"], 20, True, WHITE, PP_ALIGN.CENTER)
    tb(s, Inches(9.10), Inches(1.22), Inches(3.8), Inches(0.9), ["未来速度", "15 / 30 / 60 分钟 · MAE"], 14, True, WHITE)
    card_y = Inches(2.40)
    rect(s, M, card_y, Inches(4.05), Inches(4.55), FILL, HAIR)
    tb(s, Inches(0.42), Inches(2.52), Inches(3.75), Inches(0.4), ["工作一 · 精度对比 → p9–p10"], 14, True, NAVY)
    tb(s, Inches(0.42), Inches(3.00), Inches(3.75), Inches(3.7), [
        "在两套数据、三个时域上，把 HA、DCRNN、Graph WaveNet、STFGNN 和本文放在同一张表里比 MAE。METR-LA 另报标准差 0.03 / 0.04 / 0.05。",
    ], 14, False, INK)
    rect(s, Inches(4.55), card_y, Inches(4.2), Inches(4.55), FILL, HAIR)
    tb(s, Inches(4.70), Inches(2.52), Inches(3.9), Inches(0.4), ["工作二 · 模块贡献 → p11"], 14, True, NAVY)
    tb(s, Inches(4.70), Inches(3.00), Inches(3.9), Inches(3.7), [
        "只在 METR-LA、60 分钟上，分别去掉动态图、多尺度、课程学习。完整模型 MAE 3.31；去掉后是 3.46、3.42、3.39。",
    ], 14, False, INK)
    rect(s, Inches(8.95), card_y, Inches(4.1), Inches(4.55), FILL, HAIR)
    tb(s, Inches(9.10), Inches(2.52), Inches(3.8), Inches(0.4), ["工作三 · 稳健与代价 → p12"], 14, True, NAVY)
    tb(s, Inches(9.10), Inches(3.00), Inches(3.8), Inches(3.7), [
        "缺失 10% 时 Graph WaveNet 3.86、本文 3.59；缺失 20% 时 4.28 对 3.91。参数量与推理时延：Graph WaveNet 3.06 M / 9.4 ms，STFGNN 3.67 M / 12.1 ms，本文 3.18 M / 10.6 ms。",
    ], 14, False, INK)

    # 6 chapter 02
    s = prs.slides.add_slide(blank)
    chrome(s, "02  实验设计", 6)
    tb(s, M, Inches(0.70), Inches(12.7), Inches(1.1), ["同一划分、同一时域，五个模型一起比。"], 26, True, NAVY)
    tb(s, M, Inches(2.20), Inches(12.7), Inches(2.2), [
        "两套数据都按 70 / 10 / 20 切。时域都是 15 / 30 / 60 分钟。指标都是 MAE。五个模型是 HA、DCRNN、Graph WaveNet、STFGNN、MDGFormer。",
    ], 18, False, INK)
    tb(s, M, Inches(4.60), Inches(12.7), Inches(1.4), ["下一页把协议写成一张表。本页不画网络层数。"], 18, False, INK)

    # 7 protocol
    s = prs.slides.add_slide(blank)
    chrome(s, "实验设置 · 五模型同一协议", 7)
    tb(s, M, Inches(0.56), Inches(12.75), Inches(0.72), [
        "下面五行不是五套实验，是同一协议上的五个模型。HA 是历史平均，中间三个是对照，MDGFormer 是本文。采样 5 分钟，所以 15 / 30 / 60 分钟对应 3 / 6 / 12 步。",
    ], 13, False, INK)
    add_table(s, M, Inches(1.35), Inches(12.75), Inches(4.95), [
        ["模型", "角色", "METR-LA", "PEMS-BAY", "划分", "时域", "指标"],
        ["HA", "历史平均", "207 / 34272", "325 / 52116", "70 / 10 / 20", "3 / 6 / 12 步", "MAE"],
        ["DCRNN", "对照", "同上", "同上", "同上", "同上", "MAE"],
        ["Graph WaveNet", "对照", "同上", "同上", "同上", "同上", "MAE"],
        ["STFGNN", "对照", "同上", "同上", "同上", "同上", "MAE"],
        ["MDGFormer", "本文", "同上", "同上", "同上", "同上", "MAE"],
    ], ours_rows={5}, size=13)
    note_bar(s, M, Inches(6.40), Inches(12.75), Inches(0.62),
             "表里重复的格子就是「同一协议」。METR-LA 结果带标准差 0.03 / 0.04 / 0.05。网络结构层数不在本页展开。")

    # 8 chapter 03
    s = prs.slides.add_slide(blank)
    chrome(s, "03  实验结果", 8)
    tb(s, M, Inches(0.70), Inches(12.7), Inches(1.1), ["先看两套数据全时域，再看消融和稳健。"], 26, True, NAVY)
    tb(s, M, Inches(2.10), Inches(12.7), Inches(4.4), [
        "p9 METR-LA：五模型 × 三个时域 MAE，带标准差。",
        "p10 PEMS-BAY：同一套模型与时域，看方向是否与 METR 一致。",
        "p11 消融：只动 METR-LA 60 分钟，看三个模块各贡献多少。",
        "p12 缺失 10% / 20%，以及参数量、推理时延。",
    ], 18, False, INK)

    # 9 METR
    s = prs.slides.add_slide(blank)
    chrome(s, "METR-LA · MAE", 9)
    tb(s, M, Inches(0.56), Inches(12.75), Inches(0.72), [
        "METR-LA，207 个传感器，按第 7 页的协议。表是五个模型在 15、30、60 分钟的 MAE。Δ 是相对 STFGNN 的差，负值表示比 STFGNN 低。最后一行是三个时域的标准差。",
    ], 13, False, INK)
    add_table(s, M, Inches(1.32), Inches(12.75), Inches(4.95), [
        ["模型", "15 min", "30 min", "60 min", "Δ15 vs STFGNN", "Δ30 vs STFGNN", "Δ60 vs STFGNN"],
        ["HA", "4.16", "4.96", "5.71", "+1.50", "+1.94", "+2.26"],
        ["DCRNN", "2.77", "3.15", "3.60", "+0.11", "+0.13", "+0.15"],
        ["Graph WaveNet", "2.69", "3.07", "3.53", "+0.03", "+0.05", "+0.08"],
        ["STFGNN", "2.66", "3.02", "3.45", "0", "0", "0"],
        ["MDGFormer", "2.58", "2.92", "3.31", "−0.08", "−0.10", "−0.14"],
        ["标准差", "0.03", "0.04", "0.05", "—", "—", "—"],
    ], ours_rows={5}, size=13)
    note_bar(s, M, Inches(6.38), Inches(12.75), Inches(0.66),
             "三个时域本文都是表内最低。60 分钟上，STFGNN 是 3.45，本文是 3.31。标准差 0.03 / 0.04 / 0.05。下一页看 PEMS-BAY 方向是否一致。")

    # 10 PEMS
    s = prs.slides.add_slide(blank)
    chrome(s, "PEMS-BAY · MAE", 10)
    tb(s, M, Inches(0.56), Inches(12.75), Inches(0.55), [
        "PEMS-BAY，325 个传感器，协议与上一页相同。没有另报标准差（日志里只锁了 METR-LA 的标准差）。",
    ], 13, False, INK)
    add_table(s, M, Inches(1.18), Inches(12.75), Inches(5.10), [
        ["模型", "15 min", "30 min", "60 min", "Δ15 vs STFGNN", "Δ30 vs STFGNN", "Δ60 vs STFGNN"],
        ["HA", "2.88", "3.47", "4.12", "+1.61", "+1.88", "+2.22"],
        ["DCRNN", "1.38", "1.74", "2.07", "+0.11", "+0.15", "+0.17"],
        ["Graph WaveNet", "1.30", "1.63", "1.95", "+0.03", "+0.04", "+0.05"],
        ["STFGNN", "1.27", "1.59", "1.90", "0", "0", "0"],
        ["MDGFormer", "1.23", "1.52", "1.82", "−0.04", "−0.07", "−0.08"],
    ], ours_rows={5}, size=14)
    note_bar(s, M, Inches(6.40), Inches(12.75), Inches(0.62),
             "与 METR-LA 同向：五个模型排序一致，本文三个时域都低于 STFGNN。60 分钟 1.82 对 STFGNN 1.90。")

    # 11 ablation
    s = prs.slides.add_slide(blank)
    chrome(s, "消融 · METR-LA 60 分钟 MAE", 11)
    tb(s, M, Inches(0.56), Inches(12.75), Inches(0.55), [
        "只改 METR-LA、60 分钟。每次去掉一个模块，其余保持。完整模型是 3.31，与第 9 页 60 分钟本文数字相同。",
    ], 13, False, INK)
    add_table(s, M, Inches(1.18), Inches(12.75), Inches(5.10), [
        ["设置", "动态图", "多尺度", "课程学习", "MAE", "相对完整"],
        ["完整", "有", "有", "有", "3.31", "—"],
        ["去掉动态图", "无", "有", "有", "3.46", "+0.15"],
        ["去掉多尺度", "有", "无", "有", "3.42", "+0.11"],
        ["去掉课程学习", "有", "有", "无", "3.39", "+0.08"],
    ], ours_rows={1}, size=16)
    note_bar(s, M, Inches(6.40), Inches(12.75), Inches(0.62),
             "去掉动态图升幅最大（+0.15），其次多尺度 +0.11，课程学习 +0.08。三个模块都在，完整才是 3.31。")

    # 12 missing + efficiency
    s = prs.slides.add_slide(blank)
    chrome(s, "缺失稳健 · 参数量与推理时延", 12)
    tb(s, M, Inches(0.56), Inches(6.2), Inches(0.32), ["缺失 vs Graph WaveNet"], 14, True, NAVY)
    tb(s, M, Inches(0.90), Inches(6.2), Inches(0.70), [
        "缺失实验只对 Graph WaveNet，没有 STFGNN 的缺失表。10% 和 20% 是随机缺失比例。",
    ], 12, False, INK)
    add_table(s, M, Inches(1.62), Inches(6.2), Inches(3.55), [
        ["项目", "10%", "20%"],
        ["Graph WaveNet", "3.86", "4.28"],
        ["MDGFormer", "3.59", "3.91"],
        ["差值", "−0.27", "−0.37"],
    ], ours_rows={2}, size=13)
    note_bar(s, M, Inches(5.28), Inches(6.2), Inches(0.82),
             "缺得越多，两边 MAE 都升；本文仍低于 Graph WaveNet，20% 时差 0.37。")
    tb(s, Inches(6.85), Inches(0.56), Inches(6.2), Inches(0.32), ["参数量与推理时延"], 14, True, NAVY)
    tb(s, Inches(6.85), Inches(0.90), Inches(6.2), Inches(0.50), ["参数量单位百万，时延是推理时延。"], 12, False, INK)
    add_table(s, Inches(6.85), Inches(1.42), Inches(6.2), Inches(3.75), [
        ["模型", "参数量", "时延"],
        ["Graph WaveNet", "3.06 M", "9.4 ms"],
        ["STFGNN", "3.67 M", "12.1 ms"],
        ["MDGFormer", "3.18 M", "10.6 ms"],
        ["相对 Graph WaveNet", "+0.12 M", "+1.2 ms"],
        ["相对 STFGNN", "−0.49 M", "−1.5 ms"],
    ], ours_rows={3}, size=13)
    note_bar(s, Inches(6.85), Inches(5.28), Inches(6.2), Inches(0.82),
             "本文比 Graph WaveNet 略重、略慢，比 STFGNN 更轻、更快。精度表在 p9–p10，不在这一页复读。")

    # 13 chapter 04
    s = prs.slides.add_slide(blank)
    chrome(s, "04  不足与展望", 13)
    tb(s, M, Inches(0.70), Inches(12.7), Inches(1.0), ["不足与展望"], 28, True, NAVY)
    tb(s, M, Inches(2.10), Inches(12.7), Inches(2.0), [
        "有三件事要交代清楚：数字从哪来、结构为什么没画、实验没有外推到哪里。",
    ], 20, False, INK)
    tb(s, M, Inches(4.30), Inches(12.7), Inches(1.6), [
        "具体三句在下一页。全稿只写一次，前面结果页不再重复。",
    ], 20, False, INK)

    # 14 limits
    s = prs.slides.add_slide(blank)
    chrome(s, "不足 · 边界只此一次", 14)
    tb(s, M, Inches(0.56), Inches(12.75), Inches(0.40), ["下面三条是本汇报的边界，全稿只在这一页写。"], 14, False, INK)
    limits14 = [
        ("数据性质", "数字来自标准化实验日志，不要当成已发表结果。"),
        ("结构", "网络结构没有在本汇报展开。"),
        ("外推", "没有其他城市、其他缺失方式、显著性检验。"),
    ]
    y = Inches(1.10)
    for k, v in limits14:
        rect(s, M, y, Inches(12.75), Inches(1.82), FILL, HAIR)
        tb(s, Inches(0.50), y + Inches(0.18), Inches(12.2), Inches(0.32), [k], 14, True, NAVY)
        tb(s, Inches(0.50), y + Inches(0.55), Inches(12.2), Inches(1.1), [v], 20, True, INK)
        y += Inches(1.95)

    # 15 close
    s = prs.slides.add_slide(blank)
    chrome(s, "xxx大学 · 硕士学位论文答辩", 15)
    tb(s, M, Inches(2.15), Inches(12.7), Inches(1.1), ["谢谢各位老师"], 40, True, NAVY, PP_ALIGN.CENTER)
    tb(s, M, Inches(3.40), Inches(12.7), Inches(0.55), ["请批评指正"], 22, True, INK, PP_ALIGN.CENTER)
    tb(s, M, Inches(4.15), Inches(12.7), Inches(0.9), [
        "MDGFormer · 多尺度动态图交通速度预测方法",
        "答辩人 xxx · 指导教师 xxx",
    ], 16, False, MUTED, PP_ALIGN.CENTER)

    OUT.mkdir(exist_ok=True)
    dest = OUT / "mdgformer-defense.pptx"
    prs.save(str(dest))
    return dest


if __name__ == "__main__":
    print(build())
