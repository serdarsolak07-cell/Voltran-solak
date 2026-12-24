import http from "node:http";
import fs from "node:fs/promises";
import { constants as fsConstants } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  CONFIG_PATH,
  LAUNCHER_PATH,
  REPO_ROOT,
  findFreePort,
  generateToken,
  inspectClients,
  isLoopback,
  loadConfig,
  mcpSnippets,
  registerClients,
  saveConfig,
  serverConnection,
} from "./lib.mjs";
import { startMcpHttp } from "./mcp-http.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(__dirname, "public");
const PACKAGE_SKILLS = path.join(REPO_ROOT, "skills");
const MAX_BODY = 256 * 1024;

const { SkillLoader } = await import("../dist/skill-loader.js");
const { getAllSkillsDirectories, requireSkillName } = await import("../dist/index.js");
const { validateSkillContent } = await import("../dist/skill-validator.js");
const packageJson = JSON.parse(
  await fs.readFile(path.join(REPO_ROOT, "package.json"), "utf8")
);

function send(response, status, body, type = "application/json; charset=utf-8") {
  const payload = Buffer.isBuffer(body) || typeof body === "string" ? body : JSON.stringify(body);
  response.writeHead(status, {
    "content-type": type,
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
  });
  response.end(payload);
}

function fail(response, status, message) {
  send(response, status, { error: message });
}

async function readBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > MAX_BODY) {
      throw new Error("İstek 256 KB sınırını aşıyor");
    }
    chunks.push(chunk);
  }
  if (chunks.length === 0) return {};
  const text = Buffer.concat(chunks).toString("utf8");
  try {
    return JSON.parse(text);
  } catch {
    throw new Error("İstek JSON değil");
  }
}

function loaderFor(config) {
  const dirs = getAllSkillsDirectories({
    cwd: REPO_ROOT,
    dirs: config.skills.extraDirs,
    noDefaultDirs: config.skills.noDefaultDirs,
    noBuiltins: config.skills.noBuiltins,
    projectDirs: config.skills.projectDirs,
    env: {},
  });
  return {
    dirs,
    loader: new SkillLoader(dirs, { recursive: config.skills.recursive }),
  };
}

async function directoryFacts(dirs) {
  const facts = [];
  const seen = new Set();
  for (const dir of dirs) {
    let real = dir;
    let exists = false;
    try {
      real = await fs.realpath(dir);
      exists = true;
    } catch {
      exists = false;
    }
    if (seen.has(real)) continue;
    seen.add(real);
    let writable = false;
    if (exists) {
      try {
        await fs.access(real, fsConstants.W_OK);
        writable = true;
      } catch {
        writable = false;
      }
    }
    let kind = "ek";
    if (path.resolve(dir) === path.resolve(PACKAGE_SKILLS)) kind = "proje";
    else if (dir.includes(`${path.sep}.claude${path.sep}skills`)) kind = "claude";
    facts.push({ path: dir, exists, writable, kind });
  }
  return facts;
}

async function listSkillFiles(skillDir) {
  const files = [];
  async function walk(current, prefix, depth) {
    if (depth > 4 || files.length >= 200) return;
    let entries;
    try {
      entries = await fs.readdir(current, { withFileTypes: true });
    } catch {
      return;
    }
    entries.sort((a, b) => a.name.localeCompare(b.name));
    for (const entry of entries) {
      if (entry.name.startsWith(".") || entry.name === "node_modules") continue;
      const relative = prefix ? `${prefix}/${entry.name}` : entry.name;
      if (entry.isDirectory()) {
        await walk(path.join(current, entry.name), relative, depth + 1);
      } else if (entry.isFile()) {
        files.push(relative);
      }
    }
  }
  await walk(skillDir, "", 0);
  return files;
}

function skillRecord(skill, location, validation, files) {
  const shipped = path.resolve(location.source) === path.resolve(PACKAGE_SKILLS);
  return {
    name: skill.name,
    title: skill.title,
    description: skill.description,
    content: skill.content,
    path: skill.path,
    source: skill.source,
    shipped,
    validation,
    files,
  };
}

async function skillDetail(loader, name) {
  const skillName = requireSkillName(name);
  const location = await loader.getSkillLocation(skillName);
  const raw = await fs.readFile(path.join(location.path, "SKILL.md"), "utf8");
  const validation = validateSkillContent(raw);
  let skill;
  try {
    skill = await loader.loadSkill(skillName);
  } catch {
    skill = {
      name: skillName,
      title: skillName,
      description: "",
      content: raw,
      path: location.path,
      source: location.source,
    };
  }
  const files = await listSkillFiles(location.path);
  return { ...skillRecord(skill, location, validation, files), raw };
}

function assertWritableTarget(targetDir, dirs) {
  const resolved = path.resolve(targetDir);
  const allowed = dirs.some((dir) => path.resolve(dir) === resolved);
  if (!allowed) {
    throw new Error("Hedef dizin kayıtlı beceri dizinlerinden biri değil");
  }
  return resolved;
}

function buildSkillMarkdown(name, description, body) {
  const cleanBody = typeof body === "string" ? body.trim() : "";
  return `---\nname: ${name}\ndescription: ${JSON.stringify(description)}\n---\n\n${cleanBody}\n`;
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json; charset=utf-8",
};

async function serveStatic(response, urlPath) {
  const relative = urlPath === "/" ? "index.html" : urlPath.replace(/^\/+/, "");
  const filePath = path.resolve(PUBLIC_DIR, relative);
  if (!filePath.startsWith(PUBLIC_DIR + path.sep) && filePath !== path.join(PUBLIC_DIR, "index.html")) {
    fail(response, 403, "Yol reddedildi");
    return;
  }
  try {
    const body = await fs.readFile(filePath);
    send(response, 200, body, MIME[path.extname(filePath)] ?? "application/octet-stream");
  } catch {
    fail(response, 404, "Dosya yok");
  }
}

async function handleApi(request, response, url) {
  // x-voltran-csrf: cross-site POST engeli (Origin varsa ayni origin olmali)
  if (request.method === "POST") {
    const origin = request.headers.origin;
    if (origin) {
      let ok=false; try { ok = new URL(origin).host === request.headers.host; } catch {}
      if (!ok) { fail(response, 403, "Origin reddedildi"); return; }
    }
  }
  const config = loadConfig();
  const { dirs, loader } = loaderFor(config);
  const route = url.pathname;

  if (request.method === "GET" && route === "/api/health") {
    send(response, 200, { ok: true, version: packageJson.version });
    return;
  }

  if (request.method === "GET" && route === "/api/overview") {
    const names = await loader.discoverSkills();
    const directories = await directoryFacts(dirs);
    send(response, 200, {
      version: packageJson.version,
      host: config.web.host,
      port: config.web.port,
      configPath: CONFIG_PATH,
      skillCount: names.length,
      directories,
      config,
      clients: inspectClients(),
      server: serverConnection(config),
      launcher: LAUNCHER_PATH,
      snippets: mcpSnippets(LAUNCHER_PATH, []),
      embedding: null,
    });
    return;
  }

  if (request.method === "GET" && route === "/api/skills") {
    const query = url.searchParams.get("q") ?? "";
    const requested = Number(url.searchParams.get("limit") ?? 500);
    const limit = Number.isFinite(requested) ? Math.max(1, Math.floor(requested)) : 500;
    if (query.trim().length === 0) {
      const names = (await loader.discoverSkills()).sort((a, b) => a.localeCompare(b));
      const skills = [];
      for (const name of names.slice(0, limit)) {
        try {
          const metadata = await loader.getSkillMetadata(name);
          skills.push({
            name,
            description:
              metadata.description.length > 240
                ? `${metadata.description.slice(0, 237)}...`
                : metadata.description,
            source: metadata.source,
          });
        } catch {
          skills.push({ name, description: "", source: "" });
        }
      }
      send(response, 200, { skills, total: names.length });
      return;
    }
    const skills = await loader.searchSkills(query, Math.min(limit, 200));
    send(response, 200, { skills, total: (await loader.discoverSkills()).length });
    return;
  }

  const skillMatch = route.match(/^\/api\/skills\/([^/]+)$/);
  const fileMatch = route.match(/^\/api\/skills\/([^/]+)\/file$/);

  if (fileMatch && request.method === "GET") {
    const name = decodeURIComponent(fileMatch[1]);
    const relativePath = url.searchParams.get("path") ?? "";
    const file = await loader.readSkillFile(name, relativePath);
    send(response, 200, file);
    return;
  }

  if (skillMatch && request.method === "GET") {
    send(response, 200, await skillDetail(loader, decodeURIComponent(skillMatch[1])));
    return;
  }

  if (request.method === "POST" && route === "/api/skills") {
    const body = await readBody(request);
    const name = requireSkillName(body.name);
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(name)) {
      fail(response, 400, "Beceri adı kebab-case olmalı: kucuk-harf-ve-tire");
      return;
    }
    const description = typeof body.description === "string" ? body.description.trim() : "";
    const target = assertWritableTarget(body.targetDir, dirs);
    const skillDir = path.join(target, name);
    try {
      await fs.mkdir(skillDir);
    } catch (error) {
      if (error.code === "EEXIST") {
        fail(response, 409, "Bu adda bir beceri zaten var");
        return;
      }
      throw error;
    }
    const markdown = buildSkillMarkdown(name, description, body.body);
    const validation = validateSkillContent(markdown);
    if (!validation.valid) {
      await fs.rm(skillDir, { recursive: true, force: true });
      send(response, 400, { error: "Beceri doğrulanamadı", validation });
      return;
    }
    await fs.writeFile(path.join(skillDir, "SKILL.md"), markdown, "utf8");
    send(response, 201, await skillDetail(loader, name));
    return;
  }

  if (skillMatch && request.method === "PUT") {
    const name = requireSkillName(decodeURIComponent(skillMatch[1]));
    const body = await readBody(request);
    if (typeof body.raw !== "string" || body.raw.length === 0) {
      fail(response, 400, "raw alanı SKILL.md içeriği olmalı");
      return;
    }
    const validation = validateSkillContent(body.raw);
    if (!validation.valid) {
      send(response, 400, { error: "Beceri doğrulanamadı", validation });
      return;
    }
    const location = await loader.getSkillLocation(name);
    await fs.access(location.path, fsConstants.W_OK);
    await fs.writeFile(path.join(location.path, "SKILL.md"), body.raw.endsWith("\n") ? body.raw : `${body.raw}\n`, "utf8");
    send(response, 200, await skillDetail(loader, name));
    return;
  }

  if (skillMatch && request.method === "DELETE") {
    const name = requireSkillName(decodeURIComponent(skillMatch[1]));
    const location = await loader.getSkillLocation(name);
    const skillDir = path.resolve(location.path);
    const source = path.resolve(location.source);
    if (!skillDir.startsWith(source + path.sep)) {
      fail(response, 400, "Beceri dizini kaynak dizinin dışında");
      return;
    }
    await fs.access(path.join(skillDir, "SKILL.md"));
    await fs.rm(skillDir, { recursive: true, force: false });
    send(response, 200, { deleted: name });
    return;
  }

  if (request.method === "PUT" && route === "/api/settings") {
    const body = await readBody(request);
    const next = saveConfig({
      web: { ...config.web, ...(body.web ?? {}) },
      server: { ...config.server, ...(body.server ?? {}) },
      skills: { ...config.skills, ...(body.skills ?? {}) },
    });
    const restartRequired =
      next.web.port !== config.web.port ||
      next.web.host !== config.web.host ||
      next.server.enabled !== config.server.enabled ||
      next.server.port !== config.server.port ||
      next.server.host !== config.server.host ||
      next.server.token !== config.server.token;
    send(response, 200, { config: next, restartRequired });
    return;
  }

  if (request.method === "POST" && route === "/api/server/token") {
    const next = saveConfig({
      ...config,
      server: { ...config.server, token: generateToken() },
    });
    send(response, 200, { token: next.server.token, restartRequired: next.server.enabled });
    return;
  }

  if (request.method === "POST" && route === "/api/clients/register") {
    const body = await readBody(request);
    const ids = Array.isArray(body.ids) ? body.ids : undefined;
    send(response, 200, registerClients({ ids }));
    return;
  }

  fail(response, 404, "Bilinmeyen istek");
}

const server = http.createServer(async (request, response) => {
  try {
    const host = request.headers.host ?? "";
    if (!isLoopback(host.split(":")[0] || "127.0.0.1") && host !== "") {
      fail(response, 403, "Panel yalnız yerel makineden açılır");
      return;
    }
    const url = new URL(request.url ?? "/", "http://127.0.0.1");
    if (url.pathname.startsWith("/api/")) {
      await handleApi(request, response, url);
      return;
    }
    if (request.method !== "GET" && request.method !== "HEAD") {
      fail(response, 405, "Yöntem desteklenmiyor");
      return;
    }
    await serveStatic(response, url.pathname);
  } catch (error) {
    fail(response, 400, error instanceof Error ? error.message : String(error));
  }
});

const config = loadConfig();
const port = await findFreePort(config.web.port, 40, config.web.host);
if (port !== config.web.port) {
  saveConfig({ ...config, web: { ...config.web, port } });
}

server.listen(port, config.web.host, () => {
  const line = `http://${config.web.host}:${port}`;
  process.stdout.write(`local-skills panel ${line}\n`);
});

if (config.server.enabled) {
  try {
    await startMcpHttp(config, { log: (line) => process.stdout.write(`${line}\n`) });
  } catch (error) {
    process.stdout.write(`[MCP HTTP] başlatılamadı: ${error.message}\n`);
  }
}
