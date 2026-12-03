# AImagician Skills

给 Codex、Claude、Cursor、OpenCode、Gemini、Hermes、Copilot 用的一套 Agent Skills。工程工作流、系统提示、论文、调研、开源架构对比和 README 视觉放在一起，用一条命令装进正在用的 AI。

[![MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)
[![skills.sh](https://skills.sh/b/TobeMagic/aimagician-skills)](https://skills.sh/TobeMagic/aimagician-skills)

```bash
npx skills add TobeMagic/aimagician-skills
```

仓库地址：https://github.com/TobeMagic/aimagician-skills

## 安装后有什么

`sync-manifest.yaml` 是本仓库自己的安装清单。公开安装器会发现 `skills/owned` 里的这些 Skill：

| Skill | 用来做 |
|---|---|
| `aimagician-superpower` | 按风险选择工程路径：规格、实现、验证、审计 |
| `system-prompt-engineering` | 设计和审查系统提示、工具权限、多 Agent 委托 |
| `github-readme-highstar` | 仓库首页、封面、演示动图 |
| `academic-paper-workflow` | 论文选题、投稿、审稿回复 |
| `deep-research-system` | 可复查的多来源文献调研 |
| `opensource-architecture-research` | 用真实仓库对比开源架构 |
| `repo-interview-playbook` | 从真实仓库整理面试材料 |
| `llm-know-how-wiki` | 项目内的证据知识库 |
| `gcloud-ops-workflow` | 有目标、有证据的 Google Cloud 操作 |
| `skill-sync` | 把上述 Skill、个人规则和缺失的记忆模板同步到各个 AI |

只装其中一个：

```bash
npx skills add TobeMagic/aimagician-skills --skill aimagician-superpower
```

在本仓库里同步到本机：

```bash
node skills/owned/skill-sync/scripts/sync.mjs plan --target cursor --scope global
node skills/owned/skill-sync/scripts/sync.mjs apply --target cursor --scope global --yes
```

## 个人原则和记忆

始终生效的原则在 `rules/owned`：`code-guidelines`、`review-before-edit`、`native-capability-first`、`host-native-delegation`、`git-safety`、`memory-pointer`。`skill-sync` 会把它们写进各个 AI 的规则目录。已有的、不是这个工具写的规则文件不会被覆盖。

记忆只在文件不存在时创建：`~/.skillbird/memory/memory.md`，项目级是 `.planning/memory/memory.md`。

## 引用的上游

这两个不是本仓库写的，以子模块跟随上游：

- [huashu-design](https://github.com/alchaincyf/huashu-design)
- [nuwa-skill](https://github.com/alchaincyf/nuwa-skill)（文件内名称是 `huashu-nuwa`）

更新后再决定要不要装到本机：

```bash
node skills/owned/skill-sync/scripts/sync.mjs update-upstream
```

## 不在安装列表里的内容

`cli-agent-delegator` 和其他停用 Skill 在 `archive/skills/`。这个目录不在 `skills/` 下，`npx skills add` 不会列出它们。需要旧的 OpenCode 调度时，再单独打开那个目录。

## 推荐这段

> aimagician-skills：一套能装进 Codex、Claude、Cursor、OpenCode、Gemini、Hermes、Copilot 的 Agent Skills。包含工程工作流、系统提示、论文、调研、开源架构对比、README 视觉，以及同步脚本。花叔 Design 和女娲以子模块引用。  
> https://github.com/TobeMagic/aimagician-skills  
> `npx skills add TobeMagic/aimagician-skills`

## 开发

```bash
git submodule update --init --recursive
npm install
npm test
```

## License

MIT。见 [LICENSE](./LICENSE)。英文说明见 [docs/README.en.md](docs/README.en.md)。
