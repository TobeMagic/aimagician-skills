Archived skills (2026-05-11)

These skills were archived and removed from active catalog/installation to avoid automatic installation. They are kept here for record and potential recovery.

Archived IDs:
- deep-research-prompt (catalog)
- modelscope_video_ops (owned)
- repo-to-resume (owned)
- karpathy-coding-principles (owned, 2026-05-11)
- infinite-research-loop (owned, 2026-05-11)
- code-guidelines (owned, 2026-06-18; merged into aimagician-superpower)
- cloudflare-image-gen (owned, 2026-06-18; replaced by active modelscope_imagegen workflow)
- design-md-brand-router (owned, 2026-06-25; merged into interface-design)
- multilingual-diversity-loop (owned, 2026-06-25; archived from active default set)
- pptx (owned, 2026-08-11; redundant with the active presentation capability)
- modelscope_imagegen (owned, 2026-08-11; removed from the active runtime set)
- mcp-builder (owned, 2026-08-11; project-specific protocol development belongs in engineering context)
- linear-issue-workflow (owned, 2026-08-11; replaced by project preference plus composio-tool-router)
- cli-agent-delegator (owned, 2026-08-19; default OpenCode dispatch replaced by host-native subagent rules; restore only when a foreign CLI is explicitly requested)
- agent-workstream-orchestrator (owned, 2026-12-02; removed from the default install set)
- skill-creator (owned, 2026-12-02; removed from the default install set)
- skill-optimizer (owned, 2026-12-02; removed from the default install set)
- vision-analysis (owned, 2026-12-02; removed from the default install set)
- interface-design (owned, 2026-12-02; use the huashu-design submodule instead of the assimilated copy)
- webapp-testing (owned, 2026-12-02; removed from the default install set)
- pptx-studio (owned, 2026-12-02; removed from the default install set)
- docx (owned, 2026-12-02; removed from the default install set)
- pdf (owned, 2026-12-02; removed from the default install set)
- xlsx (owned, 2026-12-02; removed from the default install set)
- knowledge-distillation (owned, 2026-12-02; removed from the default install set)
- perspective-distillation (owned, 2026-12-02; use the nuwa-skill submodule instead of the assimilated copy)
- composio-tool-router (owned, 2026-12-02; removed from the default install set)
- github-pr-workflow (owned, 2026-12-02; removed from the default install set)

Notes:
- These entries are not listed in `sync-manifest.yaml` and are not installed by `skill-sync`.
- Behavioral evals are stored outside runtime packages under `quality/skill-evals/<skill-id>`.
- These directories live in `archive/skills/`, outside `skills/`, so `npx skills add` does not list them.
- To restore, move the directory back into `skills/owned` and add the id to `sync-manifest.yaml`.
