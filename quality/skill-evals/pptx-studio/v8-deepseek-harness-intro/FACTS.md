# 事实钉 · DeepSeek Harness 介绍

快照 commit：`cd5ef8148158c3a752a658978873241fdf8e2bbc`（2026-08-27）。  
可见文案必须能指回本表或 `assets/manifest.json`。禁止发明架构层、SOTA、数据集、「我们实现了 dsh」。

| ID | 事实 | 来源 |
|---|---|---|
| F01 | 产品名 DeepSeek Harness；口号 Everything is a Plugin | GitHub README / OG；deepseek.com/harness |
| F02 | 仓库 `deepseek-ai/deepseek-harness`，MIT，topics：cordis, dsh, dsh-plugin, ai-agents | GitHub |
| F03 | 快照时约 201k stars、23k forks（随时间变化；幻灯标注「快照 2026-08-27」） | GitHub OG `assets/github-dsh-og.png` |
| F04 | 文档站 https://deepseek-harness.github.io/deepseek-harness/ | 官方 docs |
| F05 | 产品入口 https://deepseek.com/harness | 官方主页 |
| F06 | 本地启动示例：`npx @deepseek-ai/dsh web` | 官方文档 / README |
| F07 | 模型只负责生成下一步；不执行、不记会话 | 官方架构叙述 |
| F08 | Harness（dsh）提供 workspace、tools、skills、sessions、sandbox、storage、loop、scheduling、UI | 官方文档能力面 |
| F09 | Cordis 是插件内核：services、typed events、reversible effects；无特权核心 | cordiverse/cordis；Harness 文档 |
| F10 | Cordis 仓库 `cordiverse/cordis`，副标 Meta-Framework of Spatiotemporal Composability；快照约 8k stars、467 forks | `assets/github-cordis-og.png` |
| F11 | 相关论文 arXiv:2608.25512 | Cordis / 论文页 |
| F12 | 官方 turn 事件序：`turn/start → step → llm → tool → turn/end` | 官方运行时文档 |
| F13 | 工具管线：`pre-execute → execute → post-execute`；模型可见状态必须能从会话日志重建 | 官方工具 / 会话文档 |
| F14 | Profiles：`web / headless / sdk / sdk-minimal / acp`；overlay 组合，不改源码切形态 | 官方 profile / bundle 文档 |
| F15 | 扩展路径：Service Definition → Provider → Consumer | 官方插件开发文档 |
| F16 | 状态为 Developer Preview；须遵守 compat / SAFETY 约束 | README / SAFETY |
| F17 | 品牌锁：鲸标 + deepseek 字 + DSH 徽章为一件 artwork；禁止第二套鱼标叠在页眉 | `packages/client/ui-primitives` BrandWordmark；`BRAND_GUIDELINES.md` |
| F18 | 本 deck 是独立技术解读，基于公开仓库与文档，非官方背书 | 本案合同 |

数字若与 live GitHub 不一致，以快照图为准并写日期，不四舍五入成「百万」。
