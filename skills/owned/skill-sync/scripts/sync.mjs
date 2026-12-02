#!/usr/bin/env node

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { cp, mkdir, readdir, readFile, rm, rename, writeFile, lstat } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const TARGETS = ["codex", "claude", "opencode", "gemini", "hermes", "cursor", "copilot"];
export const UPSTREAM_PATHS = ["upstream/huashu-design", "upstream/nuwa-skill"];
const MARKER = ".skill-sync.json";
const SKIP_DIRECTORIES = new Set([
  ".git",
  ".private",
  ".pytest_cache",
  ".mypy_cache",
  ".ruff_cache",
  ".cache",
  "coverage",
  "evals",
  "node_modules",
  "__pycache__"
]);

export class SyncError extends Error {
  constructor(message, exitCode = 1) {
    super(message);
    this.exitCode = exitCode;
  }
}

export function parseArgs(argv) {
  const args = {
    command: "",
    targets: [],
    scope: "global",
    project: process.cwd(),
    home: null,
    configHome: null,
    manifest: null,
    json: false,
    yes: false,
    repo: null,
    flags: []
  };
  const positionals = [];

  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    if (token === "--json") {
      args.json = true;
      args.flags.push(token);
      continue;
    }
    if (token === "--yes") {
      args.yes = true;
      args.flags.push(token);
      continue;
    }
    if (token.startsWith("--")) {
      const value = argv[index + 1];
      if (!value || value.startsWith("--")) {
        throw new SyncError(`${token} needs a value`, 2);
      }
      index += 1;
      args.flags.push(token);
      if (token === "--target") args.targets.push(value);
      else if (token === "--targets") args.targets.push(...value.split(",").map((item) => item.trim()).filter(Boolean));
      else if (token === "--scope") args.scope = value;
      else if (token === "--project") args.project = path.resolve(value);
      else if (token === "--home") args.home = path.resolve(value);
      else if (token === "--config-home") args.configHome = path.resolve(value);
      else if (token === "--manifest") args.manifest = path.resolve(value);
      else if (token === "--repo") args.repo = path.resolve(value);
      else throw new SyncError(`Unknown flag ${token}`, 2);
      continue;
    }
    positionals.push(token);
  }

  if (positionals.length !== 1) {
    throw new SyncError("Usage: sync.mjs <plan|apply|update-upstream>", 2);
  }
  args.command = positionals[0];
  if (!["plan", "apply", "update-upstream"].includes(args.command)) {
    throw new SyncError(`Unknown command ${args.command}`, 2);
  }
  if (!["global", "project"].includes(args.scope)) {
    throw new SyncError("--scope must be global or project", 2);
  }

  if (args.command === "update-upstream") {
    const allowed = new Set(["--repo", "--json"]);
    const unexpected = args.flags.find((flag) => !allowed.has(flag));
    if (unexpected) throw new SyncError(`${unexpected} is not valid for update-upstream`, 2);
    return args;
  }

  if (args.targets.length === 0) args.targets = [...TARGETS];
  const unique = [];
  for (const target of args.targets) {
    if (!TARGETS.includes(target)) throw new SyncError(`Unknown target ${target}`, 2);
    if (!unique.includes(target)) unique.push(target);
  }
  args.targets = unique;
  return args;
}

export function parseManifest(text) {
  const skills = [];
  let current = null;
  for (const rawLine of text.split(/\r?\n/)) {
    const trimmed = rawLine.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    if (trimmed === "skills:") continue;
    const item = rawLine.match(/^\s*-\s+id:\s*(\S+)\s*$/);
    const id = rawLine.match(/^\s+id:\s*(\S+)\s*$/);
    const source = rawLine.match(/^\s+source:\s*(\S+)\s*$/);
    if (item || id) {
      current = { id: (item ?? id)[1], source: "" };
      skills.push(current);
      continue;
    }
    if (source) {
      if (!current) throw new SyncError("Manifest source appears before an id", 2);
      current.source = source[1];
      continue;
    }
    throw new SyncError(`Unrecognized manifest line: ${rawLine}`, 2);
  }

  const seen = new Set();
  for (const skill of skills) {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(skill.id)) {
      throw new SyncError(`Invalid skill id ${skill.id}`, 2);
    }
    if (!skill.source || skill.source.startsWith("/") || skill.source.split("/").includes("..")) {
      throw new SyncError(`Invalid source for ${skill.id}`, 2);
    }
    if (seen.has(skill.id)) throw new SyncError(`Duplicate skill id ${skill.id}`, 2);
    seen.add(skill.id);
  }
  if (skills.length === 0) throw new SyncError("Manifest has no skills", 2);
  return skills;
}

export function shouldCopy(sourcePath) {
  const segments = sourcePath.split(path.sep);
  if (segments.some((segment) => SKIP_DIRECTORIES.has(segment))) return false;
  const references = segments.lastIndexOf("references");
  if (references >= 0 && segments[references + 1] === "_external_repos") return false;
  const filename = path.basename(sourcePath).toLowerCase();
  if (filename.endsWith(".pyc") || filename.endsWith(".pyo") || filename === MARKER) return false;
  return true;
}

const RULE_FILE_MARKER = (id) => `<!-- skill-sync:${id} -->`;
const RULE_BLOCK_START = "<!-- skill-sync:rules:start -->";
const RULE_BLOCK_END = "<!-- skill-sync:rules:end -->";

export function resolveHomes({ home, configHome, scope, project }) {
  const homeDir = home ?? homedir();
  const configDir = configHome ?? (home
    ? path.join(homeDir, ".config")
    : process.env.XDG_CONFIG_HOME || path.join(homeDir, ".config"));
  const base = scope === "project" ? project : homeDir;
  return {
    codex: path.join(base, ".codex", "skills"),
    claude: path.join(base, ".claude", "skills"),
    opencode: scope === "project"
      ? path.join(project, ".opencode", "skills")
      : path.join(configDir, "opencode", "skills"),
    gemini: path.join(base, ".gemini", "extensions"),
    hermes: path.join(base, ".hermes", "skills"),
    cursor: path.join(base, ".cursor", "skills"),
    copilot: scope === "project"
      ? path.join(project, ".github", "skills")
      : path.join(homeDir, ".copilot", "skills")
  };
}

export function resolveRuleHomes({ home, configHome, scope, project }) {
  const homeDir = home ?? homedir();
  const configDir = configHome ?? (home
    ? path.join(homeDir, ".config")
    : process.env.XDG_CONFIG_HOME || path.join(homeDir, ".config"));
  const base = scope === "project" ? project : homeDir;
  return {
    cursor: { style: "file", root: path.join(base, ".cursor", "rules"), extension: ".mdc" },
    claude: { style: "file", root: path.join(base, ".claude", "rules"), extension: ".md" },
    codex: { style: "file", root: path.join(base, ".codex", "rules"), extension: ".md" },
    opencode: {
      style: "file",
      root: scope === "project"
        ? path.join(project, ".opencode", "rules")
        : path.join(configDir, "opencode", "rules"),
      extension: ".md"
    },
    hermes: { style: "file", root: path.join(base, ".hermes", "rules"), extension: ".md" },
    gemini: { style: "block", root: path.join(base, ".gemini"), file: "GEMINI.md" },
    copilot: {
      style: "block",
      root: scope === "project" ? path.join(project, ".github") : path.join(homeDir, ".copilot"),
      file: "copilot-instructions.md"
    }
  };
}

export function resolveMemoryPaths({ home, scope, project }) {
  if (scope === "project") {
    return [{
      id: "project-memory",
      destination: path.join(project, ".planning", "memory", "memory.md"),
      source: "memory/owned/project-memory-policy/templates/project-memory.md"
    }];
  }
  return [{
    id: "user-memory",
    destination: path.join(home ?? homedir(), ".skillbird", "memory", "memory.md"),
    source: "memory/owned/project-memory-policy/templates/user-memory.md"
  }];
}

export function parseRule(text, id) {
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (!match) throw new SyncError(`Invalid rule frontmatter: ${id}`, 2);
  const descriptionLine = match[1].match(/^description:\s*(.+)$/m);
  const alwaysApply = /^alwaysApply:\s*true\s*$/m.test(match[1]);
  return {
    id,
    description: descriptionLine ? descriptionLine[1].trim() : id,
    alwaysApply,
    body: match[2].trim()
  };
}

export function renderRuleFile(rule) {
  const description = /[:#\n"]/.test(rule.description) ? JSON.stringify(rule.description) : rule.description;
  return [
    "---",
    `description: ${description}`,
    `alwaysApply: ${rule.alwaysApply ? "true" : "false"}`,
    "---",
    "",
    rule.body,
    "",
    RULE_FILE_MARKER(rule.id),
    ""
  ].join("\n");
}

export function renderRuleBlock(rules) {
  const sections = rules.map((rule) => `## ${rule.id}\n\n${rule.body}`);
  return `${RULE_BLOCK_START}\n${sections.join("\n\n")}\n${RULE_BLOCK_END}\n`;
}

export function spliceRuleBlock(existing, rules) {
  const block = renderRuleBlock(rules);
  if (!existing) return block;
  const start = existing.indexOf(RULE_BLOCK_START);
  const end = existing.indexOf(RULE_BLOCK_END);
  if (start === -1 && end === -1) return null;
  if (start === -1 || end === -1 || end < start) {
    throw new SyncError("Broken skill-sync rules block");
  }
  const after = existing.slice(end + RULE_BLOCK_END.length).replace(/^\r?\n/, "");
  return `${existing.slice(0, start)}${block}${after}`;
}

export function isInsideRoot(root, destination) {
  const relative = path.relative(root, destination);
  return relative !== "" && !relative.startsWith("..") && !path.isAbsolute(relative);
}

export async function loadRules(repoRoot) {
  const root = path.join(repoRoot, "rules", "owned");
  let entries = [];
  try {
    entries = await readdir(root, { withFileTypes: true });
  } catch {
    return [];
  }
  const rules = [];
  for (const entry of entries.sort((left, right) => left.name.localeCompare(right.name))) {
    if (!entry.isDirectory()) continue;
    const source = path.join("rules", "owned", entry.name, "RULE.md");
    const text = await readFile(path.join(repoRoot, source), "utf8");
    rules.push({ ...parseRule(text, entry.name), source });
  }
  return rules;
}

async function fileContainsMarker(file, id) {
  try {
    return (await readFile(file, "utf8")).includes(RULE_FILE_MARKER(id));
  } catch {
    return false;
  }
}

export async function buildPrinciplePlan({ repoRoot, targets, ruleHomes, memoryPaths }) {
  const operations = [];
  const rules = await loadRules(repoRoot);
  if (rules.length > 0) {
    const desired = new Set(rules.map((rule) => rule.id));
    for (const target of targets) {
      const layout = ruleHomes[target];
      if (layout.style === "file") {
        for (const rule of rules) {
          const destination = path.join(layout.root, `${rule.id}${layout.extension}`);
          if (!isInsideRoot(layout.root, destination)) {
            throw new SyncError(`Refusing to plan a rule outside ${layout.root}`);
          }
          let exists = false;
          try {
            exists = (await lstat(destination)).isFile();
          } catch {
            exists = false;
          }
          if (!exists) {
            operations.push({ kind: "create", asset: "rule", style: "file", target, id: rule.id, source: rule.source, destination, root: layout.root, reason: "" });
            continue;
          }
          const managed = await fileContainsMarker(destination, rule.id);
          operations.push({
            kind: managed ? "overwrite" : "skip",
            asset: "rule",
            style: "file",
            target,
            id: rule.id,
            source: rule.source,
            destination,
            root: layout.root,
            reason: managed ? "" : "unmanaged"
          });
        }
        let entries = [];
        try {
          entries = await readdir(layout.root, { withFileTypes: true });
        } catch {
          entries = [];
        }
        for (const entry of entries) {
          if (!entry.isFile()) continue;
          const destination = path.join(layout.root, entry.name);
          const text = await readFile(destination, "utf8").catch(() => "");
          const marker = text.match(/<!-- skill-sync:([a-z0-9-]+) -->/);
          if (!marker || desired.has(marker[1])) continue;
          operations.push({
            kind: "remove",
            asset: "rule",
            style: "file",
            target,
            id: marker[1],
            destination,
            root: layout.root,
            reason: "no-longer-owned"
          });
        }
        continue;
      }
      const destination = path.join(layout.root, layout.file);
      if (!isInsideRoot(layout.root, destination)) {
        throw new SyncError(`Refusing to plan a rule outside ${layout.root}`);
      }
      let existing = null;
      try {
        existing = await readFile(destination, "utf8");
      } catch {
        existing = null;
      }
      const spliced = spliceRuleBlock(existing, rules);
      operations.push({
        kind: existing === null ? "create" : spliced === null ? "skip" : "overwrite",
        asset: "rule",
        style: "block",
        target,
        id: "rules",
        destination,
        root: layout.root,
        reason: existing !== null && spliced === null ? "unmanaged" : ""
      });
    }
  }

  for (const memory of memoryPaths) {
    const template = path.join(repoRoot, memory.source);
    if (!existsSync(template)) continue;
    const parent = path.dirname(memory.destination);
    if (!isInsideRoot(parent, memory.destination)) {
      throw new SyncError(`Refusing to plan memory outside ${parent}`);
    }
    let exists = false;
    try {
      exists = (await lstat(memory.destination)).isFile();
    } catch {
      exists = false;
    }
    operations.push({
      kind: exists ? "skip" : "create",
      asset: "memory",
      target: "memory",
      id: memory.id,
      source: memory.source,
      destination: memory.destination,
      root: parent,
      reason: exists ? "exists" : ""
    });
  }
  return operations;
}

function findRepoRoot(start) {
  let current = path.resolve(start);
  for (;;) {
    if (existsSync(path.join(current, "sync-manifest.yaml"))) return current;
    const parent = path.dirname(current);
    if (parent === current) throw new SyncError("sync-manifest.yaml not found");
    current = parent;
  }
}

async function readMarker(directory) {
  try {
    const parsed = JSON.parse(await readFile(path.join(directory, MARKER), "utf8"));
    if (parsed.managedBy !== "skill-sync" || typeof parsed.id !== "string") return null;
    return parsed;
  } catch {
    return null;
  }
}

async function sourceStatus(repoRoot, skill) {
  const source = path.join(repoRoot, skill.source);
  try {
    const info = await lstat(source);
    if (!info.isDirectory()) return { source, missing: true, reason: "source-not-directory" };
  } catch {
    return { source, missing: true, reason: "missing-source" };
  }
  if (!existsSync(path.join(source, "SKILL.md"))) {
    return { source, missing: true, reason: "missing-skill-md" };
  }
  return { source, missing: false, reason: "" };
}

export async function buildPlan({ repoRoot, skills, targets, homes }) {
  const operations = [];
  for (const target of targets) {
    const root = homes[target];
    const desiredIds = new Set(skills.map((skill) => skill.id));
    for (const skill of skills) {
      const destination = path.join(root, skill.id);
      if (!isInsideRoot(root, destination)) {
        throw new SyncError(`Refusing to plan a path outside ${root}`);
      }
      const status = await sourceStatus(repoRoot, skill);
      if (status.missing) {
        operations.push({
          kind: "missing-source",
          target,
          id: skill.id,
          source: skill.source,
          destination,
          reason: status.reason
        });
        continue;
      }
      let info = null;
      try {
        info = await lstat(destination);
      } catch {
        info = null;
      }
      if (!info) {
        operations.push({ kind: "create", target, id: skill.id, source: skill.source, destination, root, reason: "" });
        continue;
      }
      if (!info.isDirectory()) {
        operations.push({ kind: "skip", target, id: skill.id, source: skill.source, destination, reason: "not-a-directory" });
        continue;
      }
      const marker = await readMarker(destination);
      if (!marker) {
        operations.push({ kind: "skip", target, id: skill.id, source: skill.source, destination, reason: "unmanaged" });
        continue;
      }
      if (marker.id !== skill.id) {
        operations.push({ kind: "skip", target, id: skill.id, source: skill.source, destination, reason: "marker-mismatch" });
        continue;
      }
      operations.push({ kind: "overwrite", target, id: skill.id, source: skill.source, destination, root, reason: "" });
    }

    let entries = [];
    try {
      entries = await readdir(root, { withFileTypes: true });
    } catch {
      entries = [];
    }
    for (const entry of entries) {
      if (!entry.isDirectory() || desiredIds.has(entry.name)) continue;
      const destination = path.join(root, entry.name);
      if (!isInsideRoot(root, destination)) continue;
      const marker = await readMarker(destination);
      if (!marker) continue;
      operations.push({
        kind: "remove",
        target,
        id: entry.name,
        destination,
        root,
        reason: "no-longer-in-manifest"
      });
    }
  }
  return operations;
}

function geminiContext(id, skillMarkdown) {
  return [
    `# ${id}`,
    "",
    `This Gemini extension bundles the repository-managed skill \`${id}\`.`,
    `The skill directory is \`skills/${id}/\`.`,
    "",
    "---",
    "",
    skillMarkdown.trimEnd(),
    ""
  ].join("\n");
}

async function installOne(repoRoot, operation) {
  const source = path.join(repoRoot, operation.source);
  const parent = path.dirname(operation.destination);
  if (!isInsideRoot(operation.root, operation.destination)) {
    throw new SyncError(`Refusing to write outside ${operation.root}`);
  }
  await mkdir(parent, { recursive: true });
  const temp = path.join(parent, `.${operation.id}.skill-sync-tmp`);
  await rm(temp, { recursive: true, force: true });
  try {
    if (operation.target === "gemini") {
      const bundled = path.join(temp, "skills", operation.id);
      await mkdir(path.dirname(bundled), { recursive: true });
      await cp(source, bundled, { recursive: true, filter: shouldCopy });
      const skillMarkdown = await readFile(path.join(source, "SKILL.md"), "utf8");
      await writeFile(path.join(temp, "GEMINI.md"), geminiContext(operation.id, skillMarkdown));
      await writeFile(
        path.join(temp, "gemini-extension.json"),
        `${JSON.stringify({ name: operation.id, version: "1.0.0", contextFileName: "GEMINI.md" }, null, 2)}\n`
      );
    } else {
      await cp(source, temp, { recursive: true, filter: shouldCopy });
    }
    await writeFile(
      path.join(temp, MARKER),
      `${JSON.stringify({ managedBy: "skill-sync", id: operation.id, source: operation.source }, null, 2)}\n`
    );
    await rm(operation.destination, { recursive: true, force: true });
    await rename(temp, operation.destination);
  } catch (error) {
    await rm(temp, { recursive: true, force: true });
    throw error;
  }
}

async function writeTextAtomic(destination, root, content) {
  if (!isInsideRoot(root, destination)) throw new SyncError(`Refusing to write outside ${root}`);
  const parent = path.dirname(destination);
  await mkdir(parent, { recursive: true });
  const temp = path.join(parent, `.${path.basename(destination)}.skill-sync-tmp`);
  await writeFile(temp, content);
  await rm(destination, { force: true });
  await rename(temp, destination);
}

export async function applyPlan(repoRoot, operations) {
  if (operations.some((operation) => operation.kind === "missing-source")) {
    throw new SyncError("Refusing to apply while a manifest source is missing");
  }
  let wrote = false;
  for (const operation of operations) {
    if (operation.kind !== "create" && operation.kind !== "overwrite" && operation.kind !== "remove") continue;
    if (operation.asset === "rule" && operation.style === "file" && operation.kind !== "remove") {
      const rule = parseRule(await readFile(path.join(repoRoot, operation.source), "utf8"), operation.id);
      await writeTextAtomic(operation.destination, operation.root, renderRuleFile(rule));
      wrote = true;
      continue;
    }
    if (operation.asset === "rule" && operation.style === "block") {
      const rules = await loadRules(repoRoot);
      let existing = null;
      try {
        existing = await readFile(operation.destination, "utf8");
      } catch {
        existing = null;
      }
      const next = spliceRuleBlock(existing, rules);
      if (next === null) throw new SyncError(`Refusing to overwrite unmanaged ${operation.destination}`);
      await writeTextAtomic(operation.destination, operation.root, next);
      wrote = true;
      continue;
    }
    if (operation.asset === "memory") {
      if (existsSync(operation.destination)) continue;
      const template = await readFile(path.join(repoRoot, operation.source), "utf8");
      await writeTextAtomic(operation.destination, operation.root, template.endsWith("\n") ? template : `${template}\n`);
      wrote = true;
      continue;
    }
    if (operation.kind === "create" || operation.kind === "overwrite") {
      await installOne(repoRoot, operation);
      wrote = true;
    } else if (operation.kind === "remove") {
      if (!isInsideRoot(operation.root, operation.destination)) {
        throw new SyncError(`Refusing to remove outside ${operation.root}`);
      }
      await rm(operation.destination, { recursive: true, force: true });
      wrote = true;
    }
  }
  return wrote;
}

export function updateUpstream(repoRoot) {
  const result = spawnSync(
    "git",
    ["submodule", "update", "--init", "--remote", "--depth", "1", "--", ...UPSTREAM_PATHS],
    { cwd: repoRoot, encoding: "utf8" }
  );
  return {
    status: result.status ?? 1,
    stdout: result.stdout ?? "",
    stderr: result.stderr ?? result.error?.message ?? ""
  };
}

export function renderResult(result) {
  const lines = [`${result.command} wrote=${result.wrote}`];
  if (result.error) lines.push(result.error);
  for (const operation of result.operations ?? []) {
    lines.push([
      operation.kind,
      operation.target ?? "-",
      operation.id ?? "-",
      operation.destination ?? operation.source ?? "-",
      operation.reason ?? ""
    ].join("\t"));
  }
  return `${lines.join("\n")}\n`;
}

export async function run(argv) {
  try {
    const args = parseArgs(argv);
    if (args.command === "update-upstream") {
      const repoRoot = args.repo ?? findRepoRoot(path.dirname(fileURLToPath(import.meta.url)));
      const updated = updateUpstream(repoRoot);
      const ok = updated.status === 0;
      return {
        command: args.command,
        wrote: false,
        exitCode: ok ? 0 : 1,
        error: ok ? null : (updated.stderr || updated.stdout || "git submodule update failed").trim(),
        operations: UPSTREAM_PATHS.map((source) => ({ kind: ok ? "updated" : "failed", source, reason: "" })),
        json: args.json
      };
    }

    const manifestPath = args.manifest ?? path.join(findRepoRoot(path.dirname(fileURLToPath(import.meta.url))), "sync-manifest.yaml");
    const repoRoot = path.dirname(manifestPath);
    const skills = parseManifest(await readFile(manifestPath, "utf8"));
    const homes = resolveHomes(args);
    const operations = [
      ...await buildPlan({ repoRoot, skills, targets: args.targets, homes }),
      ...await buildPrinciplePlan({
        repoRoot,
        targets: args.targets,
        ruleHomes: resolveRuleHomes(args),
        memoryPaths: resolveMemoryPaths(args)
      })
    ];
    const apply = args.command === "apply" && args.yes;
    if (!apply) {
      return {
        command: args.command,
        wrote: false,
        exitCode: 0,
        error: args.command === "apply" ? "Preview only. Pass --yes to write." : null,
        operations,
        json: args.json
      };
    }
    const wrote = await applyPlan(repoRoot, operations);
    return { command: args.command, wrote, exitCode: 0, error: null, operations, json: args.json };
  } catch (error) {
    const exitCode = error instanceof SyncError ? error.exitCode : 1;
    return {
      command: "sync",
      wrote: false,
      exitCode,
      error: error instanceof Error ? error.message : String(error),
      operations: [],
      json: argv.includes("--json")
    };
  }
}

const invokedDirectly = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (invokedDirectly) {
  const result = await run(process.argv.slice(2));
  const body = result.json ? `${JSON.stringify(result, null, 2)}\n` : renderResult(result);
  process.stdout.write(body);
  if (result.error) process.stderr.write(`${result.error}\n`);
  process.exit(result.exitCode);
}
