# Style lock · 选项 1（待你看图确认）

**Picked:** 2026-08-28 用户回「1」  
**Geometry:** 16:9 · 1920×1080  
**Role:** 风格静帧，不是成品 PPTX，也不是 HTML 演示源。  
**Renders:** `out/cover.png` `out/toc.png` `out/ch01.png` `out/work.png`  
**Rejected sibling:** `../style-stills-ab/`（细顶栏线框）

## Tokens（deepPPT 成片）

| Token | Value | Use |
|---|---|---|
| canvas | `#FFFFFF` | 全页底 |
| navy | `#1F3864` | 双竖块左、分段尺首段、大标题、章号、流程两端 |
| blue | `#2E5EAA` | 双竖块右、分段尺次段、流程中段 |
| red | `#C00000` | **仅封面**「硕士学位论文答辩」。红框默认关 |
| ink | `#1A1A1A` | 标题/正文 |
| muted | `#5C6570` | 辅文、页码 |
| hair | `#D0D5DC` | 目录行框、尺尾 |
| radius | `0` | 直角 |
| shadow | none | |
| type | Source Han Sans CN（现场雅黑） | 禁止衬线中文标题 |

## 页类型（这四页）

1. **封面**：居中；红场合标签；海军大标题；直角 chevron 示意（历史速度 → MDGFormer → 15/30/60）；答辩人/导师。无答辩委员会、无满版蓝、无顶栏填色条。
2. **目录**：左双竖块 + 分段尺；01–04 海军方块；章名与后续章节页一致。
3. **章节**：整页；双竖块标题 + 超大 01 + 全称 + 一句主张；底栏任务/数据/接下来（不是照片、不是 20% 海军侧栏）。
4. **主要工作**：双竖块 + action 句；一条 chevron 路线 + 三工作包（精度对比 / 模块贡献 / 稳健与代价）。

## 不是这锁

医院 `brand-fill` 青绿；academic-editorial 奶油衬线；NSFC 满版蓝 + 80px 栏；ningzimu 整页生图；Anthropic 圆角图标卡。

## 下一闸

你确认这四张静帧后，才用 pptx-studio 按同一母题出原生 PPTX。HTML 不是视觉源。
