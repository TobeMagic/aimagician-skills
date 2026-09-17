# G 轨：通用原则（跨场景应一致）

来源是 skill 正文 + 成片。引用到仓库路径。本仓库 `pptx-studio` / `interface-design` 标「本仓」。

## 1. 各家重合的硬标准

这些在 G 轨至少三家独立写成，且没有被 D 轨成片推翻。

| 原则 | 证据 |
|---|---|
| **先分页类型，再填内容** | MiniMax `slide-types.md`：每页恰好 Cover / TOC / Section / Content / Summary 之一。McK `outline.json` 每页一个 `layout`。本仓：封面→目录→章节→证据→收口。 |
| **一页一事；标题是完整句不是题名** | McK S2 门禁：action title `len>10` 且含动词；`two_column_text ≤ 1`。本仓 `key_message`。 |
| **信息语法决定版式** | MiniMax content 子类：Text / Mixed / Data / Comparison / Process。McK 70+ layout。本仓：表/图/流程/对比，禁把图表拍成 multi-item。`interface-design` `card-wall`。 |
| **平面：无阴影、无 3D、无渐变** | McK brand-guide 哲学 1+4。MiniMax design-system：No Gradients。deepPPT style_guide：禁 drop shadow / rounded / gradient。 |
| **数据页用 Sharp** | MiniMax：Finance/Data → Sharp & Compact，radius ≈ 0。deepPPT：直角 90°。 |
| **正文左对齐；标题与正文字号差要大** | Anthropic + MiniMax：body 14–16pt，title 28–44；禁居中段落。McK：正文固定 14pt，action title 22pt Georgia。deepPPT：正文 18pt 雅黑（LAYOUT_WIDE 更大画布）。 |
| **必须看渲帧，禁止口头 QA** | McK `gate_check.py` 机读。Anthropic：转 JPEG 再看 overflow。deepPPT：`qa_layout.py` + `render_preview.py`。本仓：mix PASS ≠ 视觉 pass。 |
| **中文用黑体/雅黑，不要把衬线当中文默认** | MiniMax：中文微软雅黑。deepPPT：CJK 一律 YaHei。NSFC：思源黑体。McK **例外**：中文 KaiTi（咨询中文习惯，答辩不宜当默认）。 |
| **页码在内容页** | MiniMax：除封面外 mandatory badge。本仓页脚页码。 |

## 2. 明确互斥（不能同时当默认）

| 冲突 | 甲方 | 乙方 |
|---|---|---|
| 顶栏色条 | Anthropic：**NEVER** header/footer bar、侧栏条（写明是 AI 味） | deepPPT：双小海军块 + **分段渐隐横线**（禁满版海军填色条）。NSFC：`title_bar_height: 80` 填色标题栏。CN-Academic 成片：细海军顶栏 + 页脚引用 |
| 每页必须有装饰图 | Anthropic / MiniMax content：「never plain text only」；图标圆、半出血图 | McK：无装饰色块；deepPPT：禁 clip art。答辩证据页应是表/图/路线，不是库存图 |
| 奶油/衬线默认 | Anthropic 禁默认 cream；本仓 academic-editorial 却是 `#F4F1E8`+衬线 | McK 英文 Georgia 标题是咨询标准，不是中文答辩默认 |
| 圆角卡 | MiniMax Soft/Rounded/Pill；ningzimu「清爽专业」预览是软阴影圆角产品卡 | McK/deepPPT：**直角** |
| 结论上屏 | McK：底栏 takeaway 16pt。deepPPT：红框 **稀缺**（默认无；禁目录/方法页）。CN-Academic 成片：多页底部「结论」条 | 本案已锁：禁「本页结论」「读表」每页复读 |
| 可编辑 vs 整页图 | pptx-studio、deepPPT、NSFC、CN-Academic、thesis-defense、ppt-master、McK：原生对象 | ningzimu：`gpt-image-2` 整页 PNG 再组装 — **和本案交付合同相反** |
| 满版海军封面 | NSFC JSON：封面 `background_color: #0052CC` 白字 | deepPPT：封面白底 + 红场合标签，**禁**满版填色页眉 |

## 3. 各对象在 G 层有无材料

| 对象 | 原则材料 | 成片 | 本轮判定 |
|---|---|---|---|
| MiniMax pptx-generator | 详：18 盘色、4 recipe、5 页类型、字号阶 | 无官方样张 | 原则详细 |
| likaku Mck-ppt-design | 详：NAVY `#051C2C`、字号表、10 guard-rails、action title | 无本轮 PNG | 原则最严 |
| anthropics pptx | 详：10 盘、禁色条、看图 QA | 无 | 原则；皮肤易把答辩推进装饰盘 |
| metis-pptx | 中：5 网格、36 组件、连续 5 页至少 2 种网格 | 无 | 节奏原则可用 |
| hugohe3 ppt-master | 中：路由 + `design_spec`；**不内置皮肤** | 无 | 引擎，不是风格族 |
| ningzimu 12 预览 | 弱：产品图不是页母版 | 有图，但是 skill 海报 | 只当「风格名目录」，不当页几何 |
| 本仓 pptx-studio + interface-design | 详：语法选页、反卡片墙、StyleContract | 医院包另案 | 原则可复用，academic pack 皮肤是反例 |

`pal815/ultimate-consulting-pack` 本轮未拉（名单可选 brief）。
