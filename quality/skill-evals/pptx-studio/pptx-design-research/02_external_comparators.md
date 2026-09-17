# L3/L4 外源对照

开源 skill 只作参考，不写进项目架构事实。

## 1. Anthropic `pptx`（公开 agent skill 里最完整的 PPTX 设计说明书）

来源：https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md （2026 公开稿）

它认为好 PPT 是：

- 从零用 pptxgenjs **画**，或拆 OOXML 改模板；不是认证页检索。
- 「不要做无聊白底项目符号。」每页必须有图/图标/形状。
- 10 套主题色，含 Midnight Executive、Warm Terracotta、Berry & Cream、Teal Trust。
- 布局：双栏、图标圆、2×2 网格、半出血图。
- **禁止**标题下划线、顶栏/侧栏色条、奶油/米色默认底——写明这些是 AI 幻灯的气味。
- 必须把幻灯渲成图再看；overflow 是第一缺陷。
- 安全字体清单；**不要默认 Aptos**（QA 宽度不可信）。注意：`pptx-studio` themes 大量默认 Aptos Display——Windows 交付与 Anthropic 沙箱约束不同。

与仓库同：看图 QA；对比/时间线/大数字是合法语法；低对比失败。

与仓库/本案反：

| Anthropic | pptx-studio / 现场答辩 |
|---|---|
| 自由画 + 每页装饰 | 认证页 + 语法选页 |
| 禁顶栏色条 | 中文学院母版几乎都有顶栏/页脚校色条 |
| 禁奶油默认 | 仓库 academic/consulting pack **默认就是奶油纸** |
| 图标圆 + 圆角卡 | 工科答辩读成 Canva |
| 封面暗、内容亮「三明治」 | 答辩封面通常浅底校名 |
| Terracotta/cream 是推荐盘 | 本案静帧正是这盘，已被拒 |

结论：Anthropic 的 skill 优化的是「不像空白 Word」，会把答辩推进 **风格族 C（AI/模板站）**。它的 QA 流程可借鉴，皮肤清单不能当答辩规范。

## 2. Slidev 与 HTML 演示 skill

Slidev（JetBrains/antfu 等 SKILL）：Markdown + Vue，面向开发者演讲、代码高亮、Mermaid。导出 PPTX 是衍生物。

`interface-design` 已划界：这是浏览器演示产品，不是院务会/答辩的可编辑 Office 母版。本案若再走 HTML 当视觉源，会重复已失败路径。

## 3. 咨询教条（McKinsey 风格的公开转述）

稳定条款（二手咨询博客，非麦肯锡官方模板）：

- 金字塔：先结论，再分组理由，再证据。
- 一页一主张；action title 是完整句，不是「实验结果」这种题名。
- 一页一块主展板（图或表），细节进附录。
- 网格、少色、去装饰。

与医院/咨询包：高度同构（claim-title、exec summary、风险、下一步）。

与 15 分钟硕士答辩：

- **可借：** 一页一事；表或图二选一；标题说结论（「MDGFormer 在 METR-LA 60 分钟 MAE 最低」而不是「实验结果」）。
- **不可借：** 封面先给「建议立项」；评委要的是问题→方法→证据→限度，不是董事会 pyramid。封面放委员会/决策 CTA 是错角色。

## 4. Duarte / Mayer / Tufte（跨场景认知）

- Duarte glance test：约 3 秒知道这页在说什么。
- Mayer：口述讲机制，屏上放图；屏上大段文字与口述抢同一通道。
- Tufte：chartjunk；投影文稿不是论文。

这三条支持用户已锁的禁令：不要「本页结论」「读表：」、不要每页重复「合成日志非 SOTA」、不要把论文段落搬上屏。不足页说一次数据性质即可。

它们**不规定**奶油或海军；皮肤仍由受众定。

## 5. 中文答辩母版（上一轮，此处只挂钩）

详见 `../v7-academic-defense/style-research/`。与本包的接口：

- 族 A 院校母版 ↔ 仓库 `institutional-swiss` + 页眉页脚，**不是** `academic-defense-editorial` 奶油包。
- 族 B 工科图表 ↔ `quiet-research-dense` + consulting 的 process recipe（只借语法不借奶油）。
- 族 C 模板站/AI ↔ Anthropic 推荐盘 + academic pack token + 生成静帧。

## 6. 对照总表

| 规则 | 医院包 | 咨询包 | 注册学术包 | Anthropic pptx | 现场答辩指南 | 本案该不该用 |
|---|---|---|---|---|---|---|
| 封面→目录→章节→证据 | 要 | 要 | 要（章节名不同） | 弱（强调变化布局） | 要 | **要** |
| 一页一语法 | 要 | 要 | 要 | 弱（每页都要装饰） | 表/图二选一 | **要** |
| 满版品牌填色 | 要 | 否 | 否 | 可选暗场 | 否 | **否** |
| 奶油纸+衬线 | 象牙编辑 | 要 | **要（默认）** | 禁默认奶油但又推 terracotta | 否 | **否** |
| 顶栏/页脚校色 | 制度 chrome | 少 | 引用线 | **禁止色条** | 要 | **要（母版）** |
| 直角流程/表 | 要 | 要 | 方法网格 | 图标圆流程 | 要 | **要** |
| 夜景/人物库存 | 禁（suitability） | 看 brief | 禁装饰图 | 鼓励半出血图 | 禁 | **禁** |
| 看图才算过 | 要 | 要 | 要 | 要 | 要 | **要** |
