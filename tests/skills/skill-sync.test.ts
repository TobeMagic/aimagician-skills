import { execFileSync, spawnSync } from "node:child_process";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import {
  isInsideRoot,
  parseManifest,
  run,
  shouldCopy,
  UPSTREAM_PATHS
} from "../../skills/owned/skill-sync/scripts/sync.mjs";

const script = path.join(process.cwd(), "skills", "owned", "skill-sync", "scripts", "sync.mjs");
const tempDirectories: string[] = [];

afterEach(async () => {
  await Promise.all(tempDirectories.splice(0).map((directory) => rm(directory, { recursive: true, force: true })));
});

describe("skill-sync", () => {
  it("keeps the install manifest to owned skills plus the two upstream submodules", async () => {
    const text = await readFile(path.join(process.cwd(), "sync-manifest.yaml"), "utf8");
    const skills = parseManifest(text);
    expect(skills.map((skill) => skill.id)).toEqual([
      "aimagician-superpower",
      "system-prompt-engineering",
      "github-readme-highstar",
      "academic-paper-workflow",
      "deep-research-system",
      "opensource-architecture-research",
      "repo-interview-playbook",
      "llm-know-how-wiki",
      "gcloud-ops-workflow",
      "skill-sync",
      "huashu-design",
      "nuwa-skill"
    ]);
    expect(skills.find((skill) => skill.id === "huashu-design")?.source).toBe("upstream/huashu-design");
    expect(skills.find((skill) => skill.id === "nuwa-skill")?.source).toBe("upstream/nuwa-skill");
    expect(UPSTREAM_PATHS).toEqual(["upstream/huashu-design", "upstream/nuwa-skill"]);
  });

  it("rejects an unknown target without writing", async () => {
    const home = await makeTemp();
    const manifest = await writeFixture(home);
    const result = await run(["plan", "--target", "windsurf", "--home", home, "--manifest", manifest, "--json"]);
    expect(result.exitCode).toBe(2);
    expect(result.wrote).toBe(false);
    await expect(readFile(path.join(home, ".cursor", "skills", "demo", "SKILL.md"), "utf8")).rejects.toThrow();
  });

  it("plans and previews without writing, then copies only managed content", async () => {
    const home = await makeTemp();
    const { manifest, sourceRoot } = await writeSkillSet(home);
    const unmanaged = path.join(home, ".cursor", "skills", "dingtalk-chat");
    await mkdir(unmanaged, { recursive: true });
    await writeFile(path.join(unmanaged, "SKILL.md"), "leave me\n");
    const manual = path.join(home, ".cursor", "skills", "demo");
    await mkdir(manual, { recursive: true });
    await writeFile(path.join(manual, "SKILL.md"), "manual copy\n");

    const planned = await run(["plan", "--target", "cursor", "--home", home, "--manifest", manifest, "--json"]);
    expect(planned.exitCode).toBe(0);
    expect(planned.wrote).toBe(false);
    expect(planned.operations).toEqual(expect.arrayContaining([
      expect.objectContaining({ kind: "skip", id: "demo", reason: "unmanaged" })
    ]));
    expect(await readFile(path.join(manual, "SKILL.md"), "utf8")).toBe("manual copy\n");

    const preview = await run(["apply", "--target", "cursor", "--home", home, "--manifest", manifest]);
    expect(preview.exitCode).toBe(0);
    expect(preview.wrote).toBe(false);
    expect(await readFile(path.join(manual, "SKILL.md"), "utf8")).toBe("manual copy\n");

    await rm(manual, { recursive: true, force: true });
    const applied = await run(["apply", "--yes", "--target", "cursor", "--home", home, "--manifest", manifest, "--json"]);
    expect(applied.exitCode).toBe(0);
    expect(applied.wrote).toBe(true);
    expect(await readFile(path.join(home, ".cursor", "skills", "demo", "SKILL.md"), "utf8")).toContain("version one");
    expect(await readFile(path.join(home, ".cursor", "skills", "demo", "keep.txt"), "utf8")).toBe("keep\n");
    await expect(readFile(path.join(home, ".cursor", "skills", "demo", ".git", "config"), "utf8")).rejects.toThrow();
    await expect(readFile(path.join(home, ".cursor", "skills", "demo", "node_modules", "pkg", "index.js"), "utf8")).rejects.toThrow();
    await expect(readFile(path.join(home, ".cursor", "skills", "demo", "references", "_external_repos", "secret.txt"), "utf8")).rejects.toThrow();
    expect(await readFile(path.join(unmanaged, "SKILL.md"), "utf8")).toBe("leave me\n");

    await writeFile(path.join(sourceRoot, "SKILL.md"), "---\nname: demo\n---\nversion two\n");
    const updated = await run(["apply", "--yes", "--target", "cursor", "--home", home, "--manifest", manifest, "--json"]);
    expect(updated.operations).toEqual(expect.arrayContaining([
      expect.objectContaining({ kind: "overwrite", id: "demo", target: "cursor" })
    ]));
    expect(await readFile(path.join(home, ".cursor", "skills", "demo", "SKILL.md"), "utf8")).toContain("version two");
    expect(await readFile(path.join(unmanaged, "SKILL.md"), "utf8")).toBe("leave me\n");
  });

  it("removes only a previously managed skill that left the manifest", async () => {
    const home = await makeTemp();
    const root = path.join(home, "repo");
    const alpha = path.join(root, "alpha");
    const beta = path.join(root, "beta");
    await writeSkill(alpha, "alpha");
    await writeSkill(beta, "beta");
    const both = path.join(root, "both.yaml");
    const one = path.join(root, "one.yaml");
    await writeFile(both, "skills:\n  - id: alpha\n    source: alpha\n  - id: beta\n    source: beta\n");
    await writeFile(one, "skills:\n  - id: alpha\n    source: alpha\n");
    const unmanaged = path.join(home, ".codex", "skills", "dingtalk-chat");
    await mkdir(unmanaged, { recursive: true });
    await writeFile(path.join(unmanaged, "SKILL.md"), "unmanaged\n");

    expect((await run(["apply", "--yes", "--target", "codex", "--home", home, "--manifest", both])).exitCode).toBe(0);
    expect((await run(["apply", "--yes", "--target", "codex", "--home", home, "--manifest", one])).exitCode).toBe(0);
    expect(await readFile(path.join(home, ".codex", "skills", "alpha", "SKILL.md"), "utf8")).toContain("alpha");
    await expect(readFile(path.join(home, ".codex", "skills", "beta", "SKILL.md"), "utf8")).rejects.toThrow();
    expect(await readFile(path.join(unmanaged, "SKILL.md"), "utf8")).toBe("unmanaged\n");
  });

  it("wraps Gemini installs as extensions and refuses a missing source", async () => {
    const home = await makeTemp();
    const { manifest } = await writeSkillSet(home);
    const applied = await run(["apply", "--yes", "--target", "gemini", "--home", home, "--manifest", manifest, "--json"]);
    expect(applied.exitCode).toBe(0);
    const extension = path.join(home, ".gemini", "extensions", "demo");
    const gemini = JSON.parse(await readFile(path.join(extension, "gemini-extension.json"), "utf8")) as { name: string; contextFileName: string };
    expect(gemini).toMatchObject({ name: "demo", contextFileName: "GEMINI.md" });
    expect(await readFile(path.join(extension, "GEMINI.md"), "utf8")).toContain("version one");
    expect(await readFile(path.join(extension, "skills", "demo", "SKILL.md"), "utf8")).toContain("version one");

    const broken = path.join(home, "broken.yaml");
    await writeFile(broken, "skills:\n  - id: missing\n    source: missing\n");
    const refused = await run(["apply", "--yes", "--target", "cursor", "--home", home, "--manifest", broken, "--json"]);
    expect(refused.exitCode).toBe(1);
    expect(refused.wrote).toBe(false);
    await expect(readFile(path.join(home, ".cursor", "skills", "missing", "SKILL.md"), "utf8")).rejects.toThrow();
  });

  it("exposes the same preview through the executable script", () => {
    const home = execFileSync("mktemp", ["-d"], { encoding: "utf8" }).trim();
    tempDirectories.push(home);
    const manifest = path.join(home, "manifest.yaml");
    const source = path.join(home, "demo");
    execFileSync("mkdir", ["-p", source]);
    execFileSync("bash", ["-lc", `printf '%s\n' '---' 'name: demo' '---' 'hello' > ${JSON.stringify(path.join(source, "SKILL.md"))}`]);
    execFileSync("bash", ["-lc", `printf '%s\n' 'skills:' '  - id: demo' '    source: demo' > ${JSON.stringify(manifest)}`]);
    const result = spawnSync(process.execPath, [
      script,
      "plan",
      "--target",
      "claude",
      "--home",
      home,
      "--manifest",
      manifest,
      "--json"
    ], { encoding: "utf8" });
    expect(result.status).toBe(0);
    const payload = JSON.parse(result.stdout) as { wrote: boolean; operations: Array<{ kind: string; target: string }> };
    expect(payload.wrote).toBe(false);
    expect(payload.operations[0]).toMatchObject({ kind: "create", target: "claude" });
  });

  it("fails update-upstream outside a checkout that has the two submodules", async () => {
    const repo = await makeTemp();
    execFileSync("git", ["init"], { cwd: repo });
    const result = await run(["update-upstream", "--repo", repo, "--json"]);
    expect(result.exitCode).toBe(1);
    expect(result.wrote).toBe(false);
  });

  it("projects owned rules and seeds only a missing memory file", async () => {
    const home = await makeTemp();
    const repo = path.join(home, "repo");
    const source = path.join(repo, "demo");
    await writeSkill(source, "version one");
    await mkdir(path.join(repo, "rules", "owned", "code-guidelines"), { recursive: true });
    await writeFile(path.join(repo, "rules", "owned", "code-guidelines", "RULE.md"), [
      "---",
      "name: code-guidelines",
      "description: Default coding discipline",
      "alwaysApply: true",
      "---",
      "",
      "Think before coding.",
      ""
    ].join("\n"));
    await mkdir(path.join(repo, "memory", "owned", "project-memory-policy", "templates"), { recursive: true });
    await writeFile(path.join(repo, "memory", "owned", "project-memory-policy", "templates", "user-memory.md"), "# User Memory\n");
    await writeFile(path.join(repo, "manifest.yaml"), "skills:\n  - id: demo\n    source: demo\n");
    const host = path.join(home, "host");
    const unmanaged = path.join(host, ".cursor", "rules", "local.mdc");
    await mkdir(path.dirname(unmanaged), { recursive: true });
    await writeFile(unmanaged, "local principle\n");
    const occupied = path.join(host, ".cursor", "rules", "code-guidelines.mdc");
    await writeFile(occupied, "hand written\n");
    const gemini = path.join(host, ".gemini", "GEMINI.md");
    await mkdir(path.dirname(gemini), { recursive: true });
    await writeFile(gemini, "keep my gemini notes\n");
    const memory = path.join(host, ".skillbird", "memory", "memory.md");
    await mkdir(path.dirname(memory), { recursive: true });
    await writeFile(memory, "existing memory\n");

    const preview = await run(["plan", "--target", "cursor", "--target", "gemini", "--home", host, "--manifest", path.join(repo, "manifest.yaml"), "--json"]);
    expect(preview.operations).toEqual(expect.arrayContaining([
      expect.objectContaining({ kind: "skip", asset: "rule", id: "code-guidelines", reason: "unmanaged", target: "cursor" }),
      expect.objectContaining({ kind: "skip", asset: "rule", id: "rules", reason: "unmanaged", target: "gemini" }),
      expect.objectContaining({ kind: "skip", asset: "memory", id: "user-memory", reason: "exists" })
    ]));

    await rm(occupied, { force: true });
    await rm(gemini, { force: true });
    await rm(memory, { force: true });
    const applied = await run(["apply", "--yes", "--target", "cursor", "--target", "gemini", "--home", host, "--manifest", path.join(repo, "manifest.yaml"), "--json"]);
    expect(applied.exitCode).toBe(0);
    const cursorRule = await readFile(path.join(host, ".cursor", "rules", "code-guidelines.mdc"), "utf8");
    expect(cursorRule).toContain("alwaysApply: true");
    expect(cursorRule).toContain("Think before coding.");
    expect(cursorRule).toContain("<!-- skill-sync:code-guidelines -->");
    expect(await readFile(unmanaged, "utf8")).toBe("local principle\n");
    const geminiText = await readFile(path.join(host, ".gemini", "GEMINI.md"), "utf8");
    expect(geminiText).toContain("<!-- skill-sync:rules:start -->");
    expect(geminiText).toContain("Think before coding.");
    expect(geminiText).toContain("<!-- skill-sync:rules:end -->");
    expect(await readFile(path.join(host, ".skillbird", "memory", "memory.md"), "utf8")).toBe("# User Memory\n");

    await writeFile(memory, "existing memory\n");
    await run(["apply", "--yes", "--target", "cursor", "--home", host, "--manifest", path.join(repo, "manifest.yaml")]);
    expect(await readFile(memory, "utf8")).toBe("existing memory\n");
  });

  it("drops dependency and cache paths and stays inside the host root", () => {
    expect(shouldCopy("/tmp/skill/.git/config")).toBe(false);
    expect(shouldCopy("/tmp/skill/node_modules/pkg/index.js")).toBe(false);
    expect(shouldCopy("/tmp/skill/references/_external_repos/secret.txt")).toBe(false);
    expect(shouldCopy("/tmp/skill/SKILL.md")).toBe(true);
    expect(isInsideRoot("/tmp/home/.cursor/skills", "/tmp/home/.cursor/skills/demo")).toBe(true);
    expect(isInsideRoot("/tmp/home/.cursor/skills", "/tmp/home/.cursor/skills")).toBe(false);
    expect(isInsideRoot("/tmp/home/.cursor/skills", "/tmp/other/demo")).toBe(false);
  });
});

async function makeTemp(): Promise<string> {
  const directory = await mkdtemp(path.join(tmpdir(), "skill-sync-"));
  tempDirectories.push(directory);
  return directory;
}

async function writeSkill(directory: string, body: string): Promise<void> {
  await mkdir(path.join(directory, ".git"), { recursive: true });
  await mkdir(path.join(directory, "node_modules", "pkg"), { recursive: true });
  await mkdir(path.join(directory, "references", "_external_repos"), { recursive: true });
  await writeFile(path.join(directory, "SKILL.md"), `---\nname: demo\n---\n${body}\n`);
  await writeFile(path.join(directory, "keep.txt"), "keep\n");
  await writeFile(path.join(directory, ".git", "config"), "git\n");
  await writeFile(path.join(directory, "node_modules", "pkg", "index.js"), "module\n");
  await writeFile(path.join(directory, "references", "_external_repos", "secret.txt"), "secret\n");
}

async function writeSkillSet(home: string): Promise<{ manifest: string; sourceRoot: string }> {
  const sourceRoot = path.join(home, "demo");
  await writeSkill(sourceRoot, "version one");
  const manifest = path.join(home, "manifest.yaml");
  await writeFile(manifest, "skills:\n  - id: demo\n    source: demo\n");
  return { manifest, sourceRoot };
}

async function writeFixture(home: string): Promise<string> {
  return (await writeSkillSet(home)).manifest;
}
