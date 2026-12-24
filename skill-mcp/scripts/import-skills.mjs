import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SKILLS_DIR = path.join(__dirname, "..", "skills");
const SKIP_DIRS = new Set(["node_modules", ".git", "__pycache__", "venv", ".tools"]);

export function parseSkillName(raw) {
  if (!raw.startsWith("---\n")) return null;
  const end = raw.indexOf("\n---\n", 4);
  if (end === -1) return null;
  const match = raw.slice(4, end).match(/^name:\s*(.+)$/m);
  if (!match) return null;
  return match[1].trim().replace(/^["']|["']$/g, "");
}

async function findSkillDirs(root) {
  const results = [];
  async function walk(current, depth) {
    if (depth > 8) return;
    let entries;
    try {
      entries = await fs.readdir(current, { withFileTypes: true });
    } catch {
      return;
    }
    const names = new Set(entries.filter((e) => e.isFile()).map((e) => e.name));
    if (names.has("SKILL.md")) {
      results.push(current);
      return;
    }
    for (const entry of entries) {
      if (!entry.isDirectory() || entry.name.startsWith(".") || SKIP_DIRS.has(entry.name)) continue;
      await walk(path.join(current, entry.name), depth + 1);
    }
  }
  await walk(root, 0);
  return results;
}

function rank(relativePath) {
  return [relativePath.split(path.sep).length, relativePath.length, relativePath];
}

async function main() {
  const sourceRoot = process.argv[2];
  if (!sourceRoot) {
    console.error("Kullanım: node scripts/import-skills.mjs <kaynak-klasör>");
    process.exitCode = 2;
    return;
  }

  const root = path.resolve(sourceRoot);
  const skillDirs = await findSkillDirs(root);
  const byName = new Map();
  const unnamed = [];

  for (const dir of skillDirs) {
    const relative = path.relative(root, dir);
    let name = null;
    try {
      name = parseSkillName(await fs.readFile(path.join(dir, "SKILL.md"), "utf8"));
    } catch {
      name = null;
    }
    if (!name) {
      unnamed.push(relative);
      continue;
    }
    const candidates = byName.get(name) ?? [];
    candidates.push({ dir, relative });
    byName.set(name, candidates);
  }

  const imported = [];
  const skippedExisting = [];
  const duplicates = [];

  for (const [name, candidates] of [...byName].sort(([a], [b]) => a.localeCompare(b))) {
    candidates.sort((a, b) => {
      const ra = rank(a.relative);
      const rb = rank(b.relative);
      for (let i = 0; i < ra.length; i++) {
        if (ra[i] < rb[i]) return -1;
        if (ra[i] > rb[i]) return 1;
      }
      return 0;
    });

    const target = path.join(SKILLS_DIR, name);
    let exists = false;
    try {
      await fs.access(path.join(target, "SKILL.md"));
      exists = true;
    } catch {
      exists = false;
    }
    if (exists) {
      skippedExisting.push(name);
      continue;
    }

    await fs.mkdir(target, { recursive: true });
    await fs.cp(candidates[0].dir, target, { recursive: true, verbatimSymlinks: true });
    imported.push(name);
    if (candidates.length > 1) {
      duplicates.push({ name, kept: candidates[0].relative, ignored: candidates.slice(1).map((c) => c.relative) });
    }
  }

  console.log(`import-skills: ${imported.length} beceri eklendi, ${skippedExisting.length} zaten vardı`);
  if (duplicates.length) {
    console.log(`  aynı adı taşıyan ${duplicates.length} beceri için en kısa yol tutuldu`);
    for (const item of duplicates) console.log(`  - ${item.name}: ${item.kept}`);
  }
  if (unnamed.length) {
    console.log(`  ${unnamed.length} SKILL.md dosyasında geçerli name yok:`);
    for (const item of unnamed.slice(0, 10)) console.log(`  - ${item}`);
  }
  if (skippedExisting.length) console.log(`  atlananlar: ${skippedExisting.join(", ")}`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await main();
}
