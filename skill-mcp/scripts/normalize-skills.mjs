import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import YAML from "yaml";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SKILLS_DIR = path.join(__dirname, "..", "skills");

function splitFrontmatter(raw) {
  if (!raw.startsWith("---\n")) return null;
  const end = raw.indexOf("\n---\n", 4);
  if (end === -1) return null;
  return { frontmatter: raw.slice(4, end), rest: raw.slice(end + 5) };
}

function escapeDescription(lines) {
  let changed = false;
  const next = lines.map((line) => {
    const match = line.match(/^description:(.*)$/);
    if (!match) return line;
    const escaped = match[1].replace(/</g, "&lt;").replace(/>/g, "&gt;");
    if (escaped !== match[1]) changed = true;
    return `description:${escaped}`;
  });
  return { lines: next, changed };
}

function quoteBrokenScalars(lines) {
  let changed = false;
  const next = lines.map((line) => {
    const match = line.match(/^([A-Za-z_][\w-]*):[ \t]+(.+)$/);
    if (!match) return line;
    const value = match[2];
    if (!/^[[{]/.test(value)) return line;
    changed = true;
    return `${match[1]}: ${JSON.stringify(value)}`;
  });
  return { lines: next, changed };
}

export function normalizeSkillMarkdown(raw) {
  const parts = splitFrontmatter(raw);
  if (!parts) return raw;

  let lines = parts.frontmatter.split("\n");
  let changed = false;

  const escaped = escapeDescription(lines);
  lines = escaped.lines;
  changed = changed || escaped.changed;

  try {
    YAML.parse(lines.join("\n"));
  } catch {
    const quoted = quoteBrokenScalars(lines);
    lines = quoted.lines;
    changed = changed || quoted.changed;
    try {
      YAML.parse(lines.join("\n"));
    } catch (error) {
      throw new Error(`${error.message}`);
    }
  }

  return changed ? `---\n${lines.join("\n")}\n---\n${parts.rest}` : raw;
}

async function main() {
  let directories;
  try {
    directories = await fs.readdir(SKILLS_DIR, { withFileTypes: true });
  } catch (error) {
    console.error(`skills dizini okunamadı: ${error.message}`);
    process.exitCode = 1;
    return;
  }

  const touched = [];
  const failed = [];
  for (const entry of directories) {
    if (!entry.isDirectory()) continue;
    const file = path.join(SKILLS_DIR, entry.name, "SKILL.md");
    let raw;
    try {
      raw = await fs.readFile(file, "utf8");
    } catch {
      continue;
    }
    let normalized;
    try {
      normalized = normalizeSkillMarkdown(raw);
    } catch (error) {
      failed.push([entry.name, error.message]);
      continue;
    }
    if (normalized !== raw) {
      await fs.writeFile(file, normalized, "utf8");
      touched.push(entry.name);
    }
  }

  console.log(`normalize-skills: ${touched.length} dosya güncellendi`);
  for (const name of touched) console.log(`  - ${name}`);
  if (failed.length) {
    console.log(`  ${failed.length} dosyanın frontmatter'ı onarılamadı:`);
    for (const [name, message] of failed) console.log(`  - ${name}: ${message}`);
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await main();
}
