# 好 PPTX 怎么设计：仓库对照调研

**Decision this research must inform:**  
1. 本案答辩该锁哪套视觉语法（生图 / 原生 PPTX 之前）。  
2. 仓库里「好 PPT」已经写成了什么，哪些能复用，哪些会把答辩做成医院包或 AI 模板。  
3. 以后把 ASCII → 静帧 → 原生 PPTX 写进 `pptx-studio` 时，风格层该按**场景族**分，而不是一个学术默认皮肤。

**Date:** 2026-08-27  
**Scope:** skill 仓库（`pptx-studio` / `interface-design` / 相邻 skill）+ 公开 agent skill + 行业设计教条。本案答辩皮肤只是其中一个场景。  
**Not:** OpenAlex 文献综述；不改 skill；不生图；不组 PPTX；不覆盖医院包。

上一轮只扫了网上答辩指南。本包把范围拉开：仓库自己怎么定义好 PPT，以及外面同类 skill 怎么定义。

## 先给结论

「好 PPTX」在仓库里已经有理论，但**不是一种皮肤**，而是三层合同：

| 层 | 仓库里已经写成 | 现场/外源也同意 | 本案翻车点 |
|---|---|---|---|
| **叙事** | 封面→目录→章节→证据→收口；一页一个信息语法；卡片不得超过内容页 60% | 金字塔 / 一页一事 / assertion-evidence | 章节空、主要工作三句、表+图+「读表」叠在一起 |
| **版式** | 语法选页（表/图/流程/对比），禁止把图表拍成营销卡 | 信息类型决定版式，不是「每页都要视觉元素」 | 静帧用圆角卡和夜景当装饰 |
| **皮肤** | `StyleContract` 必须从 brief 锁，禁止冻结医院/农大/夜城 | 受众决定皮肤：院务会满版、答辩母版、发布会舞台互不通用 | 仓库自己的 **academic-defense-editorial** 默认就是奶油衬线赤陶——正是被拒的那套 |

关键冲突：**仓库「学术答辩」一等公民皮肤，和网上现场答辩母版，不是同一类东西。** 生成静帧更接近仓库注册包 + Anthropic「别做无聊白底」清单，而不是评委当天会看到的学院母版。

本案建议仍锁：**A 院校母版骨架 + B 工科证据页**。不要用 `academic-defense-editorial` 的 `#F4F1E8 / #183B56 / #D46A4C` 和衬线标题。仓库里更接近的是 `quiet-research-dense`（表/图/矩阵 + `executive-light`），不是 academic pack。

## 仓库里其实有四套「好」

| 场景族 | 已有资产 | 好长什么样 | 不能借给答辩 |
|---|---|---|---|
| **院务会 / 制度汇报** | 已接受医院包；`institutional-annual-editorial`；`brand-fill` 青绿 | 满版矢量铬、灯塔、章节锁 identity、封面封底同色族 | 封面页 ID、青绿、风景关页 |
| **咨询立项** | `consulting-executive`；14 页 choreography；composition-grammars **只有这一套写全** | claim-title、问题→方案→时间线→风险→下一步 | 奶油咨询纸、双字体权威感 |
| **产品发布** | `product-launch-stage`；`bold-stage-keynote` | 暗场、大数字、bento、产品图硬门 | 暗底、圆角 12pt、紫光 |
| **科研证据（注册名）** | `academic-defense-editorial-v2`；theme `education-training` | 注册：奶油纸、衬线、引用线、方法网格 | **这正是静帧翻车的皮肤** |

`narrative-rules.json` 有 15 个业务原型（年报、路演、培训、电商…），**没有 `academic-defense` 这一条。** 学术答辩在 SKILL 里是 `suitability` 门，在 template-intelligence 里是第三条 spine，在 composition grammar 里几乎是空的。所以检索会拿医院/咨询页来填表，风格会掉进注册学术包的奶油编辑风。

## 外源 skill 不能当本案皮肤

- **Anthropic `pptx`：** 从零画 OOXML；「每页都要图/图标/圆角」；十条主题色含赤陶/奶油；**禁止顶栏色条**（把学院母版当 AI 味）。和 `pptx-studio`（认证页检索、禁止自由画）目标相反。它的视觉 QA「必须看图」这条仓库已经有。
- **Slidev / HTML 演示 skill：** Markdown+Vue，成品是浏览器。`interface-design` 已写明：普通可编辑 PPTX 归 `pptx-studio`，HTML 只做方向预览。
- **咨询教条（金字塔、action title、一页一展板）：** 和医院/咨询包对齐，和 15 分钟口头答辩部分对齐（一页一事、表或图二选一），不要把答辩封面做成「先给建议再给证据」的董事会 executive summary。
- **Duarte / Mayer：** 投影辅助口述，不要把论文贴上屏。和用户禁「本页结论/读表」一致。

## 可复用的设计规则（跨场景）

1. **先锁受众决策，再锁皮肤。** `StyleContract` 已写；eval 却给学术案写死了 `#F4F1E8` 奶油——那条 eval 与现场调研冲突，以后改 skill 时要拆开。
2. **信息语法 ≠ 卡片。** 流程用直角路线，对比用表/图，并列点才用卡；`CARD_MONOCULTURE` 与 `anti-template-rules.json` 的 `card-wall` 是同一条。
3. **结构页是整页。** 封面/目录/章节不是证据页顶上一条。医院包已证明空玻璃章节会挂。
4. **质量门看像素，不看 mix PASS。** 仓库规则、Anthropic、本案静帧失败，三次独立证明同一件事。
5. **禁止把「好看」做成默认皮肤。** 医院满版、咨询奶油、发布会暗场、答辩白底海军，四套都「好」，互拷即失败。

## 本案锁定（等你点头）

与 `v7-academic-defense/style-research/` 一致，并用仓库对照收紧：

- 皮肤：**不要** academic-defense-editorial pack；用白底 + 海军一种 + 强调一种 + 雅黑。
- 方向词汇：`institutional-swiss` + `diagram-minimalism` + `assertion-evidence`（`interface-design` 已有这三族）。不要 `editorial-longform`、`humanist-rounded`、`candy-lecture`、`two-font-consulting`。
- 仓库方向：`quiet-research-dense`，theme 可挂 `executive-light` 再刷海军；不要 `education-training` 默认紫强调（`#805AD5`）。
- 主要工作：咨询包的 **process / 直角流程** 语法，不是咨询包的奶油纸。
- 结果页：research-dense 的 **table 或 chart**，不要 hospital 财务表。

点头后再按这套生封面/目录/章节/主要工作静帧。

## 本目录

- `00_scope.md` — 边界与来源层级
- `01_skill_warehouse.md` — 仓库证据
- `02_external_comparators.md` — 外源 skill 与教条
- `coverage-gaps.md`

本案旧包：`../v7-academic-defense/style-research/`（只覆盖答辩网上指南）。
