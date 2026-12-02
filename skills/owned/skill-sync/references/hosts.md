# Host skill directories

`skill-sync` derives these paths from `--scope`, `--home`, `--config-home`, and `--project`. Global scope uses the home directory. Project scope uses the project directory. OpenCode global config uses `$XDG_CONFIG_HOME` when `--home` is not set, otherwise `<home>/.config`.

| Target | Global | Project |
|---|---|---|
| `codex` | `~/.codex/skills/<id>` | `<project>/.codex/skills/<id>` |
| `claude` | `~/.claude/skills/<id>` | `<project>/.claude/skills/<id>` |
| `opencode` | `~/.config/opencode/skills/<id>` | `<project>/.opencode/skills/<id>` |
| `hermes` | `~/.hermes/skills/<id>` | `<project>/.hermes/skills/<id>` |
| `cursor` | `~/.cursor/skills/<id>` | `<project>/.cursor/skills/<id>` |
| `copilot` | `~/.copilot/skills/<id>` | `<project>/.github/skills/<id>` |
| `gemini` | `~/.gemini/extensions/<id>/` | `<project>/.gemini/extensions/<id>/` |

Gemini does not load a bare skill directory. Each managed install is an extension:

- `gemini-extension.json` with `name`, `version`, and `contextFileName: GEMINI.md`
- `GEMINI.md` containing a short pointer plus the original `SKILL.md`
- `skills/<id>/` with the skill files
- `.skill-sync.json` at the extension root

Other hosts get the skill directory itself plus `.skill-sync.json` at that directory root. The marker stores `managedBy`, `id`, and `source`. Its presence is how a later apply tells a managed copy from a skill the user installed some other way.

The install list is `sync-manifest.yaml` at the repository root. Owned skills use `skills/owned/<id>`. `huashu-design` and `nuwa-skill` use `upstream/<name>`, which are git submodules. `update-upstream` runs:

```bash
git submodule update --init --remote --depth 1 -- upstream/huashu-design upstream/nuwa-skill
```

That command is allowed to move only those two paths. Both submodules are shallow: one commit, then the remote tip on update. The installed id for 女娲 is `nuwa-skill`. The file `upstream/nuwa-skill/SKILL.md` names itself `huashu-nuwa`. Read that file; do not rename it inside the submodule.

## Personal principles

The six files in `rules/owned` are always-on personal principles. They are not skills and are not listed in `sync-manifest.yaml`. `plan` and `apply` project every `RULE.md` onto the selected hosts.

| Target | Global | Project |
|---|---|---|
| `cursor` | `~/.cursor/rules/<id>.mdc` | `<project>/.cursor/rules/<id>.mdc` |
| `claude` | `~/.claude/rules/<id>.md` | `<project>/.claude/rules/<id>.md` |
| `codex` | `~/.codex/rules/<id>.md` | `<project>/.codex/rules/<id>.md` |
| `opencode` | `~/.config/opencode/rules/<id>.md` | `<project>/.opencode/rules/<id>.md` |
| `hermes` | `~/.hermes/rules/<id>.md` | `<project>/.hermes/rules/<id>.md` |
| `gemini` | marked block in `~/.gemini/GEMINI.md` | marked block in `<project>/.gemini/GEMINI.md` |
| `copilot` | marked block in `~/.copilot/copilot-instructions.md` | marked block in `<project>/.github/copilot-instructions.md` |

A managed rule file ends with `<!-- skill-sync:<id> -->`. Gemini and Copilot keep the principles between `<!-- skill-sync:rules:start -->` and `<!-- skill-sync:rules:end -->`. Text outside that block stays. A file that already exists and has neither marker is unmanaged: the plan says `skip` and apply does not change it.

Memory is separate from those host files. The policy lives in `memory/owned/project-memory-policy/MEMORY.md`. Global apply creates `~/.skillbird/memory/memory.md` from `templates/user-memory.md` when the file is absent. Project apply creates `<project>/.planning/memory/memory.md` from `templates/project-memory.md` when the file is absent. Existing memory is not overwritten, and daily notes are not generated.
