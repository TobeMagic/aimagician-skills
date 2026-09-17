# 调研边界

## 必须能回答的问题

1. 仓库里「好 PPTX」被定义成哪些可执行合同，而不只是审美形容词？
2. 这些合同覆盖了哪些场景（医院、咨询、发布、学术），缺了哪些？
3. 公开 agent skill / 行业教条与仓库合同哪里同、哪里反？
4. 本案答辩该继承哪几条、明确禁止继承哪几条？

## 来源层级

| 层级 | 用什么 | 不当什么 |
|---|---|---|
| L1 仓库主键 | `pptx-studio/SKILL.md`、registries、design-packs、evals、医院已接受包、本案 ASCII | 不当「网上也这么说」的旁证 |
| L2 仓库相邻 | `interface-design`（视觉系统、反模板、ppt-handoff）、`github-readme-highstar`（信息层级，不是幻灯皮肤） | 不当原生 PPTX 实现路径 |
| L3 公开 skill | Anthropic `skills/pptx`（2026 公开稿）、Slidev 类 HTML 演示 skill | 不当本案皮肤或编译器替代 |
| L4 行业教条 | 金字塔 / action title；Duarte glance test；Mayer 多媒体；中文答辩母版指南（已在 v7 style-research） | 不当某一所大学的官方 AVIS |

## 明确不做

- 不跑 OpenAlex/arXiv 作为主证据（来源类不匹配；见 coverage-gaps）。
- 不克隆商业模板、不下载无授权优秀答辩 PPT。
- 不把开源 skill 的架构写进项目事实。
- 本轮不改 `pptx-studio` skill 正文（用户要求本案跑通 ASCII→静帧→PPTX 后再写工作流）。

## 充分而非穷尽

对「风格族怎么分、本案锁哪族」充分。  
对「某校官方母版色值、认证库里有没有 MAE 表合同」仍依赖缺口表，不编造。
