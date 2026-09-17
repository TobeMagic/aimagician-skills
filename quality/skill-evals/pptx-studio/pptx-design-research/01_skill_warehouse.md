# L1/L2 仓库证据

路径以 skill 根 `/home/aimagician/.cursor/skills/` 与 eval 根 `quality/skill-evals/pptx-studio/` 为准。

## 1. pptx-studio 把「好」写成合同，不是皮肤

`SKILL.md` 开篇：策略师 + 认证模板策展，不是自由画。运行时拥有几何/字体/色/OOXML；模型拥有叙事、页角色、认证 ID、事实 ID。mix-count / lineage / QA PASS **不是视觉 pass**。

已写成的好 PPT 结构：

- 默认解剖：封面 → 目录 → 章节 → 证据 → 建议/总结 → 收口。
- 每页：`page_intent` + 一句 `key_message` + 信息语法 + 密度 + keep/split。
- 章节后两页内必须有该章证据；空二字玻璃章节失败。
- `StyleContract`：**禁止**把医院青绿或校园夜城冻成 skill 默认；hue / `energy_class` 从 brief 来。
- `energy_class`：`brand-fill`（满版可填色矢量）vs `restrained`（仍要能从近白复印件里分出来）。
- 检索：先语法后皮肤。表/图/仪表盘有原生合同才用 `table`/`data`/`dashboard`，禁止改贴成 multi-item。
- `suitability=academic-defense` 是受众门：排除销售/活动/产品秀/库存演讲人；**不是** `general` 的宽松版。

视觉 QC 十条（SKILL 后段）已经点名：空模块、办公人物拼贴、相邻证据同骨架、洗白单色、封面封底不同色族、残缺标题。这些是医院包的课，对答辩同样成立。

## 2. 四套 design pack = 四套「好」

`registries/design-packs.json` 只登记四套：

| pack | runtime theme | 画布 | 角半径 | 母题 | 场景 |
|---|---|---|---|---|---|
| `institutional-annual-editorial` | public-enterprise | `#F3F0E8` 象牙 | 6pt | 灯塔环、礼仪带 | 年报/战略/开工 |
| `consulting-executive` | executive-light | `#F4F0E7` 奶油 | 8pt | portal/path | 立项/市场/销售 |
| `product-launch-stage` | technology 暗场 | `#090B10` | 12pt | 舞台弧、光 | 发布/路演 |
| `data-research-editorial` → pack `academic-defense-editorial-v2` | 文件写 finance-investor，v2 pack 写 education-training | `#F4F1E8` + `#183B56` + `#D46A4C` | 4pt | 引用线、证据括号、方法网格 | 答辩/研究报告 |

v2 academic pack 额外禁止：`unsupported-sota`、装饰图、小到看不见的引用、3D 图。choreography 是 cover/agenda/question/related-work/method/experiment/results/limitations/contribution/closing/appendix——比本案已锁 15 页脊柱更「论文章节化」，且视觉 token 是**编辑杂志纸**，不是学院投影母版。

`evals.json` 场景 `v7-academic-defense-independent-cluster` 还写死了：

`StyleContract education-training #183B56 #D46A4C #F4F1E8 restrained`

这与 2026-08-27 网上答辩调研、与用户对静帧的否决，**直接冲突**。医院包接受记录明确写：academic-defense 必须独立 brief，禁止复用医院封面/关页 ID。

## 3. 叙事原型全，学术语法空

`narrative-rules.json` 15 个 archetype 全是商务（年报、路演、培训、电商…），无 `academic-defense`。

`composition-grammars.json` **只完整写了** `consulting-project-proposal-v1`（cover、exec summary、hero metric、对比、横向流程、矩阵、时间线、治理、风险、下一步、收口）。答辩的「技术路线 + MAE 表 + 消融」没有对等 recipe。

结果：咨询案有确定性编舞；答辩案只能拿通用页角色去检索认证库。库里制度金融页多、工科 MAE 表合同少——这是检索填进山景卡/财务表的结构原因，不是模型「没审美」。

## 4. 十二个 art-direction：答辩该用 quiet 证据，不是 academic 默认纸

`art-directions.json` 十二档（quiet×4 / neutral×4 / bold×4）。与本案最近：

- **该用：** `quiet-research-dense` — 表、图、矩阵；`executive-light`；禁 generic-tech-cliche。
- **可用骨架：** `quiet-assertion-evidence`、`quiet-institutional-grid`、`neutral-diagrammatic-minimal`。
- **不该用：** `quiet-editorial-longform`（图文杂志节奏，正是稀疏 HTML 那次失败）、`bold-stage-keynote`、`bold-asymmetric-bento`、`bold-typographic-manifesto`。
- **咨询该用、答辩不该借皮肤：** `neutral-consulting-dual-type`（衬线+无衬线双字体）。

theme `education-training` 默认强调是 `#805AD5` 紫，更像培训 SaaS，不像工科答辩。

## 5. 已接受 vs 已拒绝的仓库样本

| 样本 | 证据 | 学到什么 |
|---|---|---|
| 医院财务立项 | evals `accepted_artifacts` SHA `6529e1ea…`；brief 要蓝绿低饱和、无库存照 | `brand-fill` + 制度金融语法在院务会成立 |
| 咨询 tracer | 14 页 source-bound choreography | 商务决策链可以编死；不是答辩链 |
| 本案 HTML 杂志风 | `index.sparse-editorial.html` | editorial-longform 在答辩失败 |
| 本案 HTML 母版风 | `html-direction/index.html` | 网页灰盒仍不是 Office 母版 |
| 本案静帧 | cream+serif+圆角+夜景 | 命中 academic pack token + Anthropic「每页要视觉」 |

## 6. 相邻 skill：设计系统在，所有权不在 HTML

`interface-design`：可编辑 `.pptx` 归 `pptx-studio`。HTML 只在用户明确 HTML-first，或 native energy gap 时做方向预览，然后填 `ppt-handoff.md` 再原生重建。反模板：`card-wall`、`purple-gradient-default`、`uniform-rhythm`。

演示方向词汇里，答辩该选：

- `institutional-swiss`（稳定网格、克制色）
- `diagram-minimalism`（一个机制图 + 短标签）
- `assertion-evidence`（一句主张 + 刚够检验的证据）

明确避开：`editorial-longform`、`humanist-rounded`、`candy-lecture`、`two-font-consulting`、`bento-grid`、`gradient-manifesto`、`black-number-stage`。

`github-readme-highstar` 只贡献「控制阅读成本、层级、统一视觉元素」——和幻灯同一信息原则，不是封面皮肤。

`academic-paper-workflow`：**没有**答辩 PPT 条款。论文结构 ≠ 上屏结构。

`docx` / `xlsx` / `pdf`：Office 族邻居，不定义幻灯语法。

## 7. 认证库与高阶模板

`certified-template-intelligence.md` 三条合法 spine：制度工作总结（象牙绿金）、校园创新路演（技术舞台）、学术答辩编辑风（第一方原生）。后两条都不是「白底校徽母版」。

`gaojie-visual-disposition-v1.json`：312 页商业模板像素评审，`NO_GO_AS_MIXED_POOL`。说明仓库已经知道「把好看模板混池」会脏；答辩更不能从该池抽夜景/人物/奖状墙。

## 8. 对 skill 以后的含义（先记，本轮不改）

用户已要求：本案跑通 **ASCII 确认 → 风格静帧 → 原生 PPTX** 再写入 skill。仓库对照后还应补的缺口：

- 场景族皮肤表（制度满版 / 咨询纸 / 发布舞台 / **答辩母版** / 培训），禁止学术默认奶油。
- `academic-defense` composition grammar（路线图、对比表、消融、缺失稳健），不要借用 hospital 财务表。
- eval `v7-academic-defense-independent-cluster` 的 hex 与现场母版对齐。
- 静帧验收：封面/目录/章节必须是完整页类型，且皮肤族与 brief 一致。
