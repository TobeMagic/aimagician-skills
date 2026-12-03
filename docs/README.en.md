# AImagician Skills

Agent Skills for Codex, Claude, Cursor, OpenCode, Gemini, Hermes, and Copilot.

[![skills.sh](https://skills.sh/b/TobeMagic/aimagician-skills)](https://skills.sh/TobeMagic/aimagician-skills)

```bash
npx skills add TobeMagic/aimagician-skills
```

Repository: https://github.com/TobeMagic/aimagician-skills

## Install set

`sync-manifest.yaml` is this repository's install list. Active skills live in `skills/owned`, including `skill-sync`. `upstream/huashu-design` and `upstream/nuwa-skill` are git submodules of other people's work.

| Skill | Use |
|---|---|
| `aimagician-superpower` | Risk-scaled engineering workflow |
| `system-prompt-engineering` | System prompts, tools, and delegation |
| `github-readme-highstar` | Repository homepage, cover, and demo media |
| `academic-paper-workflow` | Papers, submission, and reviewer replies |
| `deep-research-system` | Reusable multi-source literature research |
| `opensource-architecture-research` | Architecture comparison from real repositories |
| `repo-interview-playbook` | Interview stories from a real repository |
| `llm-know-how-wiki` | Project evidence wiki |
| `gcloud-ops-workflow` | Guarded Google Cloud operations |
| `skill-sync` | Sync skills, rules, and a missing memory template |

Install one skill:

```bash
npx skills add TobeMagic/aimagician-skills --skill academic-paper-workflow
```

## Rules and memory

Always-on habits live in `rules/owned`. `skill-sync` projects them into each host and leaves unmanaged rule files alone. User memory remains `~/.skillbird/memory/`. Project memory remains `.planning/memory/`. Sync creates `memory.md` only when that file is missing.

## Not installed

`cli-agent-delegator` and the other retired skills live in `archive/skills/`, outside `skills/`. `npx skills add` does not list them. Later agents should start from [`RULES-AND-MEMORY.md`](RULES-AND-MEMORY.md).

## Development

```bash
git submodule update --init --recursive
npm install
npm test
```
