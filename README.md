# AImagician Skills

Owned skills, always-on rules, and memory policy for AI coding agents. Third-party skills are git submodules, not copied into this repository.

## Install set

`sync-manifest.yaml` is the list that gets installed. Owned skills stay in `skills/owned`:

- `aimagician-superpower`
- `system-prompt-engineering`
- `github-readme-highstar`
- `academic-paper-workflow`
- `deep-research-system`
- `opensource-architecture-research`
- `repo-interview-playbook`
- `llm-know-how-wiki`
- `gcloud-ops-workflow`
- `skill-sync`

Upstream skills are checked out under `upstream/` and read from there:

- `upstream/huashu-design` from `https://github.com/alchaincyf/huashu-design`
- `upstream/nuwa-skill` from `https://github.com/alchaincyf/nuwa-skill`

Archived skills live in `skills/archived` and are not in the manifest. `cli-agent-delegator` stays archived; load it only when the user names OpenCode or another foreign CLI.

## Personal principles

Always-on habits live in `rules/owned`. They are not skills. The same `plan` / `apply` commands project them into each host:

- Cursor: `~/.cursor/rules/<id>.mdc`
- Claude, Codex, OpenCode, Hermes: a `rules/<id>.md` file in that host's config
- Gemini: a marked block in `~/.gemini/GEMINI.md`
- Copilot: a marked block in `~/.copilot/copilot-instructions.md`

The six principles are `code-guidelines`, `review-before-edit`, `native-capability-first`, `host-native-delegation`, `git-safety`, and `memory-pointer`. A rule file the tool did not create is left alone.

Memory policy lives in `memory/owned/project-memory-policy`. Global sync creates `~/.skillbird/memory/memory.md` only when it is missing. Project sync creates `.planning/memory/memory.md` only when it is missing. Existing notes are not overwritten.

## Sync

`skill-sync` is the installer. Preview first, then write:

```bash
node skills/owned/skill-sync/scripts/sync.mjs plan --target cursor --scope global
node skills/owned/skill-sync/scripts/sync.mjs apply --target cursor --scope global --yes
```

Refresh the two submodules, then preview again before installing:

```bash
node skills/owned/skill-sync/scripts/sync.mjs update-upstream
```

Hosts are `codex`, `claude`, `opencode`, `gemini`, `hermes`, `cursor`, and `copilot`. Paths, the Gemini extension layout, and the rule that unmanaged skill directories are left alone are in `skills/owned/skill-sync/references/hosts.md`.

First checkout:

```bash
git submodule update --init --recursive
```

## Development

```bash
npm install
npm test
```

## License

MIT. See [LICENSE](./LICENSE).
