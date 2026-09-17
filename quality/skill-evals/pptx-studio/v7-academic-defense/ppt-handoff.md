# HTML Visual Direction To Native PowerPoint Handoff

**Native owner:** pptx-studio / window-pptx
**Aspect ratio:** 16:9 (1920×1080 / LAYOUT_WIDE)
**Office compatibility target:** native-editable PPTX; no fidelity image slides
**Path:** C — HTML is the page-by-page design contract. Native rebuild only from matching information grammar. HTML player motion is not imported.
**Status:** HTML stretch-fill in progress; native **frozen** until visual accept.

## Narrative

- Audience and decision: 硕士答辩委员会；确认论文达到答辩要求并形成修改意见
- Core message: 在 METR-LA 与 PEMS-BAY 上，MDGFormer 的 15 / 30 / 60 分钟 MAE 低于所列基线；消融与缺失说明贡献与边界。数字为合成实验日志，不是已发表结果。
- Slide sequence (13): 封面 → 汇报提纲 → 研究背景 → 三问 → 协议+模型同页 → METR 表+柱同页 → PEMS 表+柱同页 → 消融 → 缺失 → 效率 → 发现 → 局限 → 请批评指正
- Direction decision: **Office 学术母版**（navy `#1B3A4B`，accent `#C45C26`，白底，YaHei/PingFang，顶栏 88px + 页脚 52px，正文占位符铺满）。封面无身份待填。杂志风 `index.sparse-editorial.html` 已作废。

## Why HTML is the design source

Native retrieval previously selected decorative photo-grid pages. Compiler mix/QA PASS is not a visual pass. This HTML locks table cell, axis, bar, bar-top value, or complete sentence. No stock landscape. No empty chapter-only pages. Table and matching grouped bars share a slide so the content region fills mast-to-footer.

## Visual System

- Semantic colors: primary `#1B3A4B`, accent `#C45C26`, background `#FFFFFF`, muted `#5C6B73`, rule `#D9DEE3`, band `#EEF3F6`, ours-row `#FDE8D8`
- Type: sans only — Microsoft YaHei / PingFang SC / Noto Sans SC
- Grid: 16:9 master — navy masthead, takeaway bar, flex-fill body, grey footer with page n/13
- Images: **none**. Charts are SVG from locked numbers. Chart x-label `WaveNet` = table `Graph WaveNet`
- Motion-to-static: HTML player only → native static

## Native rebuild gate (path C) — do not run until HTML visual pass

A candidate page is **rejected** if any of these is true:

1. Decorative photo grid / collage / landscape with no client asset_id
2. Hospital sample copy, pie-as-MAE, ¥ icons, finance YoY column
3. Number next to an unrelated sentence
4. Cover/closing IDs from accepted hospital pack, gavel cover, or calligraphy closing
5. Title-only chapter divider

If no certified page matches a beat, **omit or stop**. Do not fill with mountain cards.

| Slide | Purpose | Content grammar | Native role | Forbidden |
|---:|---|---|---|---|
| 1 | Cover | 硕士学位论文答辩 + 全称 + 四格（场合/时长/数据性质/范围） | cover | hospital / gavel / industrial hero |
| 2 | TOC | 四段页码表 | contents | mixed family |
| 3 | Background | 2×2 任务/基准/追问/不能展开 | body | stock city photos |
| 4 | Questions | Q1–Q3 full sentences | body | 1-char titles |
| 5 | Protocol + models | 表 1 两行数据集 + 表 2 五模型 | two tables or stop | photo cards |
| 6 | METR table+bars | 5×3 MAE + grouped bars | table+chart | 4th YoY; pie |
| 7 | PEMS table+bars | same grammar | table+chart | same |
| 8 | Ablation | 4 settings + bars | table+chart | pill≠sentence |
| 9 | Missing | 2×2 + grouped bars | table+chart | — |
| 10 | Efficiency | 3 models × params/latency | table | empty timeline |
| 11 | Findings | Q1–Q3 sentences | body | stock photos |
| 12 | Limits | three sentences | body | stock as evidence |
| 13 | Close | 确认论文达到答辩要求 / 形成修改意见 | closing | hospital teal / calligraphy |

## Assets And Rights

| Asset | Source | License | Local Path | Treatment |
|---|---|---|---|---|
| HTML design deck | This eval | Internal | `html-direction/index.html` | Grammar source of truth |
| Sparse editorial archive | Rejected | Internal | `html-direction/index.sparse-editorial.html` | Do not rebuild native from this |
| Certified templates | Private library | Operator-licensed | catalog IDs | Restyle vectors only |

## Reconstruction Notes

- Navy masthead + terracotta ours-row → vector restyle, not photo wash
- Omit HTML enter animation; SVG bar grow
- Numbers and row/column headers must match this HTML
- Native may ship fewer pages rather than fake tables

## Acceptance

- HTML: 13 slides, keyboard player, real tables, SVG charts with bar-top values, no stock photos, no empty chapter pages, body fills mast-to-footer, locked facts only
- Native `.pptx`: frozen until explicit「按这个组原生」
- Cover and closing distinct from hospital pack
- HTML is not the Office handoff
