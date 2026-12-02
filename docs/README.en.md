# AImagician Skills

Owned skills, always-on rules, and memory policy for AI coding agents. Third-party skills are git submodules, not copied into this repository.

## Install set

`sync-manifest.yaml` is the install list. Active instructions live in `skills/owned`, including `skill-sync`. `upstream/huashu-design` and `upstream/nuwa-skill` are git submodules. Skills under `skills/archived` are recoverable and are not installed. `cli-agent-delegator` is archived.

Always-on habits live in `rules/owned`: `code-guidelines`, `review-before-edit`, `native-capability-first`, `host-native-delegation`, `git-safety`, and `memory-pointer`. `skill-sync` projects those rules into each host and leaves unmanaged rule files alone. Memory policy lives in `memory/owned`. User memory remains `~/.skillbird/memory/`. Project memory remains `.planning/memory/`. Sync creates `memory.md` only when that file is missing. Later agents should start from [`RULES-AND-MEMORY.md`](RULES-AND-MEMORY.md).

## Sync

```bash
node skills/owned/skill-sync/scripts/sync.mjs plan --target cursor --scope global
node skills/owned/skill-sync/scripts/sync.mjs apply --target cursor --scope global --yes
node skills/owned/skill-sync/scripts/sync.mjs update-upstream
```

`plan` does not write. `apply` writes only with `--yes`. Unmanaged directories in a host skill folder are left in place.

## Development

```bash
npm install
npm test
```
