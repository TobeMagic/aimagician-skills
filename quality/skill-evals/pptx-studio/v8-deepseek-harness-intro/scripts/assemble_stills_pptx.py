#!/usr/bin/env python3
"""Assemble the 15 accepted stills into a 16:9 PPTX at exact 1920×1080.

This is visual-fidelity assembly of operator-accepted stills.
Each slide picture is the still; speaker notes hold native-editable copy from 文稿.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Emu, Inches
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STILLS = ROOT / "style-gen" / "out"
OUT = ROOT / "out"

W_IN, H_IN = 13.333333333, 7.5
PX = (1920, 1080)

STILL_FILES = [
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

NOTES = [
    "封面。DeepSeek Harness / Everything is a Plugin。一件官方 BrandWordmark。Model → Harness → Cordis。",
    "目录 · 三章主线。01 从模型到 Agent（第3页）；02 Everything is a Plugin（第6页）；03 运行、扩展与治理（第12页）。",
    "章节 01｜从模型到 Agent。主张：模型只出下一步；运行时在 Harness。",
    "核心架构。Model → Harness → Cordis。模型不执行不记会话；Harness 给运行时；Cordis 可装卸插件。",
    "Harness 负责什么。环境：workspace/sandbox/storage；执行：tools/skills/UI；持续：sessions/loop/scheduling。",
    "章节 02｜Everything is a Plugin。能力不是写死在核心里的特权，而是可装卸插件。",
    "Cordis 内核。services · typed events · reversible effects。无特权核心。cordiverse/cordis · arXiv:2608.25512。",
    "插件能力地图。真实 packages 围着 Cordis：core/boot/host/bundle；shell/fs/sandbox/mcp；session/llm/skill；web/client/sdk/acp；guard/hooks。",
    "Profiles 与 Bundles。dsh-base 为第一层；web / headless / sdk / sdk-minimal / acp overlay，不改源码。npx @deepseek-ai/dsh web",
    "一次 Turn。turn/start → step → llm → tool → turn/end。模型只出现在 llm。",
    "工具管线与会话日志。pre-execute → execute → post-execute。模型可见状态必须能从会话日志重建。",
    "章节 03｜运行、扩展与治理。会跑、能加插件、知道 Preview 停在哪里。",
    "产品入口。官方 Web UI 文档截图。入口：Web / Headless / SDK / ACP。npx @deepseek-ai/dsh web",
    "如何扩展。Service Definition → Provider → Consumer。Developer Preview · compat 会破 · 先读 SAFETY.md",
    "开始使用。1 模型只出下一步 2 一切皆插件 3 用 profile 切形态不改源码。npx @deepseek-ai/dsh web",
]


def ensure_1920(src: Path, dest: Path) -> Path:
    im = Image.open(src).convert("RGB")
    if im.size != PX:
        im = im.resize(PX, Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "PNG")
    return dest


def build() -> Path:
    lock = OUT / "stills-1920"
    lock.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(W_IN)
    prs.slide_height = Inches(H_IN)
    blank = prs.slide_layouts[6]
    for i, name in enumerate(STILL_FILES):
        src = STILLS / name
        if not src.exists():
            raise FileNotFoundError(src)
        locked = ensure_1920(src, lock / f"{i+1:02d}.png")
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(str(locked), Emu(0), Emu(0), Inches(W_IN), Inches(H_IN))
        notes = slide.notes_slide.notes_text_frame
        notes.text = NOTES[i]
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / "DeepSeek-Harness-intro.pptx"
    prs.save(dest)
    return dest


if __name__ == "__main__":
    p = build()
    print(p, p.stat().st_size)
