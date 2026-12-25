import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import net from "node:net";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(__dirname, "..");
export const CONFIG_PATH = path.join(REPO_ROOT, "config.json");
export const LAUNCHER_PATH = path.join(REPO_ROOT, "scripts", "mcp.sh");
export const CLIENT_ID = "local-skills";

export function defaultConfig() {
  return {
    web: { host: "127.0.0.1", port: 3921 },
    server: { enabled: false, host: "127.0.0.1", port: 3922, token: "" },
    skills: {
      extraDirs: [],
      noDefaultDirs: false,
      noBuiltins: false,
      projectDirs: false,
      recursive: false,
      compact: false,
    },
  };
}

export function isLoopback(host) {
  return host === "127.0.0.1" || host === "localhost" || host === "::1";
}

function asBool(value, fallback) {
  return typeof value === "boolean" ? value : fallback;
}

export function normalizeConfig(input) {
  const base = defaultConfig();
  const raw = input && typeof input === "object" ? input : {};
  const web = raw.web && typeof raw.web === "object" ? raw.web : {};
  const server = raw.server && typeof raw.server === "object" ? raw.server : {};
  const skills = raw.skills && typeof raw.skills === "object" ? raw.skills : {};

  const host = typeof web.host === "string" ? web.host.trim() : base.web.host;
  const port = Number(web.port);
  const extraDirs = Array.isArray(skills.extraDirs)
    ? skills.extraDirs
        .filter((item) => typeof item === "string")
        .map((item) => item.trim())
        .filter(Boolean)
        .slice(0, 32)
    : [];

  const serverPort = Number(server.port);
  const serverToken = typeof server.token === "string" ? server.token.trim() : "";
  const serverHost = typeof server.host === "string" ? server.host.trim() : "";

  return {
    web: {
      host: isLoopback(host) ? host : base.web.host,
      port: Number.isInteger(port) && port >= 1 && port <= 65535 ? port : base.web.port,
    },
    server: {
      enabled: asBool(server.enabled, base.server.enabled),
      host: serverHost.length > 0 ? serverHost : base.server.host,
      port:
        Number.isInteger(serverPort) && serverPort >= 1 && serverPort <= 65535
          ? serverPort
          : base.server.port,
      token: /^mcp_[A-Za-z0-9]+$/.test(serverToken) ? serverToken : "",
    },
    skills: {
      extraDirs,
      noDefaultDirs: asBool(skills.noDefaultDirs, base.skills.noDefaultDirs),
      noBuiltins: asBool(skills.noBuiltins, base.skills.noBuiltins),
      projectDirs: asBool(skills.projectDirs, base.skills.projectDirs),
      recursive: asBool(skills.recursive, base.skills.recursive),
      compact: asBool(skills.compact, base.skills.compact),
    },
  };
}

export function loadConfig() {
  try {
    const text = fs.readFileSync(CONFIG_PATH, "utf8");
    return normalizeConfig(JSON.parse(text));
  } catch (error) {
    if (error && error.code === "ENOENT") {
      return defaultConfig();
    }
    if (error instanceof SyntaxError) {
      return defaultConfig();
    }
    throw error;
  }
}

export function saveConfig(config) {
  const normalized = normalizeConfig(config);
  const temporary = `${CONFIG_PATH}.tmp`;
  fs.writeFileSync(temporary, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  fs.renameSync(temporary, CONFIG_PATH);
  return normalized;
}

export function configToEnv(config) {
  const env = {};
  const skills = normalizeConfig(config).skills;
  if (skills.extraDirs.length > 0) {
    env.SKILLS_DIRS = skills.extraDirs.join(path.delimiter);
  }
  if (skills.noDefaultDirs) env.LOCAL_SKILLS_NO_DEFAULTS = "1";
  if (skills.noBuiltins) env.LOCAL_SKILLS_NO_BUILTINS = "1";
  if (skills.projectDirs) env.LOCAL_SKILLS_PROJECT_DIRS = "1";
  if (skills.recursive) env.LOCAL_SKILLS_RECURSIVE = "1";
  if (skills.compact) env.LOCAL_SKILLS_COMPACT = "1";
  return env;
}

function shellQuote(value) {
  return `'${String(value).replace(/'/g, `'\\''`)}'`;
}

export function shellExports(config, existing = process.env) {
  const desired = configToEnv(config);
  const lines = [];
  for (const [key, value] of Object.entries(desired)) {
    if (existing[key]) continue;
    lines.push(`export ${key}=${shellQuote(value)}`);
  }
  return lines.join("\n");
}

export function portFree(port, host = "127.0.0.1") {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.once("error", () => resolve(false));
    server.once("listening", () => {
      server.close(() => resolve(true));
    });
    server.listen(port, host);
  });
}

export async function findFreePort(start, span = 40, host = "127.0.0.1") {
  for (let offset = 0; offset < span; offset += 1) {
    const port = start + offset;
    if (port > 65535) break;
    if (await portFree(port, host)) return port;
  }
  throw new Error(`${start} ile ${start + span - 1} arasında boş port yok`);
}

function readJson(filePath) {
  return JSON.parse(fs.readFileSync(filePath, "utf8"));
}

function writeJson(filePath, value) {
  const backup = `${filePath}.bak-local-skills`;
  if (!fs.existsSync(backup)) {
    fs.copyFileSync(filePath, backup);
  }
  const temporary = `${filePath}.tmp-local-skills`;
  fs.writeFileSync(temporary, `${JSON.stringify(value, null, 2)}\n`, "utf8");
  fs.renameSync(temporary, filePath);
  return backup;
}

export function clientFiles(home = os.homedir()) {
  return [
    {
      id: "cursor",
      label: "Cursor",
      path: path.join(home, ".cursor", "mcp.json"),
      dir: path.join(home, ".cursor"),
    },
    {
      id: "claude",
      label: "Claude Code",
      path: path.join(home, ".claude.json"),
      dir: home,
    },
    {
      id: "opencode",
      label: "OpenCode",
      path: path.join(home, ".config", "opencode", "opencode.json"),
      dir: path.join(home, ".config", "opencode"),
    },
  ];
}

function entryRegistered(data, id) {
  if (id === "opencode") {
    return Boolean(data?.mcp?.servers?.[CLIENT_ID]);
  }
  return Boolean(data?.mcpServers?.[CLIENT_ID]);
}

export function inspectClients(home = os.homedir()) {
  return clientFiles(home).map((client) => {
    const present = fs.existsSync(client.path);
    let registered = false;
    let readable = present;
    if (present) {
      try {
        registered = entryRegistered(readJson(client.path), client.id);
      } catch {
        readable = false;
      }
    }
    return {
      id: client.id,
      label: client.label,
      path: client.path,
      present,
      readable,
      registered,
      available: client.id === "claude" ? present : fs.existsSync(client.dir),
    };
  });
}

function upsert(data, id, command, args) {
  if (id === "opencode") {
    data.mcp = data.mcp && typeof data.mcp === "object" ? data.mcp : {};
    data.mcp.servers =
      data.mcp.servers && typeof data.mcp.servers === "object" ? data.mcp.servers : {};
    data.mcp.servers[CLIENT_ID] = {
      type: "local",
      command: [command, ...args],
    };
    return data;
  }

  data.mcpServers =
    data.mcpServers && typeof data.mcpServers === "object" ? data.mcpServers : {};
  const previous =
    data.mcpServers[CLIENT_ID] && typeof data.mcpServers[CLIENT_ID] === "object"
      ? data.mcpServers[CLIENT_ID]
      : {};
  const next = {
    ...previous,
    command,
    args,
  };
  if (id === "claude") {
    next.type = "stdio";
    next.env = previous.env && typeof previous.env === "object" ? previous.env : {};
  }
  data.mcpServers[CLIENT_ID] = next;
  return data;
}

export function registerClients({
  home = os.homedir(),
  command = LAUNCHER_PATH,
  args = [],
  ids,
} = {}) {
  const selected = new Set(ids ?? ["cursor", "claude", "opencode"]);
  const updated = [];
  const skipped = [];
  const backups = [];

  for (const client of clientFiles(home)) {
    if (!selected.has(client.id)) continue;
    const available = client.id === "claude" ? fs.existsSync(client.path) : fs.existsSync(client.dir);
    if (!available) {
      skipped.push({ id: client.id, reason: "istemci kurulu değil" });
      continue;
    }

    let data = {};
    if (fs.existsSync(client.path)) {
      try {
        data = readJson(client.path);
      } catch (error) {
        skipped.push({
          id: client.id,
          reason: `ayar dosyası okunamadı: ${error.message}`,
        });
        continue;
      }
      if (!data || typeof data !== "object" || Array.isArray(data)) {
        skipped.push({ id: client.id, reason: "ayar dosyası nesne değil" });
        continue;
      }
      backups.push(writeJson(client.path, upsert(data, client.id, command, args)));
    } else {
      fs.mkdirSync(path.dirname(client.path), { recursive: true });
      const created = upsert({}, client.id, command, args);
      const temporary = `${client.path}.tmp-local-skills`;
      fs.writeFileSync(temporary, `${JSON.stringify(created, null, 2)}\n`, "utf8");
      fs.renameSync(temporary, client.path);
    }
    updated.push({ id: client.id, path: client.path });
  }

  return { updated, skipped, backups };
}

const invokedDirectly = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);

if (invokedDirectly) {
  const flag = process.argv[2];
  if (flag === "--print-env") {
    process.stdout.write(shellExports(loadConfig()));
    process.exit(0);
  }
  if (flag === "--register") {
    const result = registerClients();
    process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
    process.exit(0);
  }
  if (flag === "--ensure-token") {
    const next = ensureServerToken(loadConfig());
    saveConfig(next);
    process.stdout.write(`${next.server.token}\n`);
    process.exit(0);
  }
  if (flag === "--inspect") {
    process.stdout.write(`${JSON.stringify(inspectClients(), null, 2)}\n`);
    process.exit(0);
  }
  process.stderr.write("Kullanım: node web/lib.mjs --print-env|--register|--inspect|--ensure-token\n");
  process.exit(2);
}

export function mcpSnippets(command = LAUNCHER_PATH, args = []) {
  const argSuffix = args.length > 0 ? ` ${args.join(" ")}` : "";
  return {
    cursor: {
      mcpServers: {
        [CLIENT_ID]: { command, args },
      },
    },
    claude: {
      mcpServers: {
        [CLIENT_ID]: { type: "stdio", command, args, env: {} },
      },
    },
    claudeDesktop: {
      mcpServers: {
        [CLIENT_ID]: { command, args },
      },
    },
    opencode: {
      mcp: {
        servers: {
          [CLIENT_ID]: { type: "local", command: [command, ...args] },
        },
      },
    },
    claudeCli: `claude mcp add ${CLIENT_ID} -- ${command}${argSuffix}`,
    generic: {
      name: CLIENT_ID,
      transport: "stdio",
      command: `${command}${argSuffix}`,
    },
  };
}

export function generateToken() {
  return `mcp_${crypto.randomBytes(24).toString("hex")}`;
}

export function ensureServerToken(config) {
  const normalized = normalizeConfig(config);
  if (normalized.server.token.length > 0) return normalized;
  const next = normalizeConfig({
    ...normalized,
    server: { ...normalized.server, token: generateToken() },
  });
  return next;
}

export function tokenMatches(headerValue, token) {
  if (typeof headerValue !== "string" || typeof token !== "string" || token.length === 0) {
    return false;
  }
  const prefix = "Bearer ";
  if (!headerValue.startsWith(prefix)) return false;
  const provided = Buffer.from(headerValue.slice(prefix.length).trim(), "utf8");
  const expected = Buffer.from(token, "utf8");
  if (provided.length !== expected.length) return false;
  return crypto.timingSafeEqual(provided, expected);
}

function isContainerBridge(address) {
  const parts = address.split(".").map(Number);
  if (parts.length !== 4) return false;
  return parts[0] === 172 && parts[1] >= 17 && parts[1] <= 31;
}

function addressRank(address) {
  if (address.startsWith("192.168.")) return 0;
  if (address.startsWith("10.") && !address.startsWith("10.7.0.1")) return 1;
  if (address.startsWith("100.")) return 2;
  return 3;
}

export function lanAddresses() {
  const addresses = [];
  const interfaces = os.networkInterfaces();
  for (const entries of Object.values(interfaces)) {
    for (const entry of entries ?? []) {
      if (entry.family !== "IPv4" || entry.internal) continue;
      if (isContainerBridge(entry.address)) continue;
      if (entry.address.startsWith("10.7.0.1")) continue;
      addresses.push(entry.address);
    }
  }
  return [...new Set(addresses)].sort(
    (a, b) => addressRank(a) - addressRank(b) || a.localeCompare(b)
  );
}

export function serverConnection(config, interfaces = lanAddresses()) {
  const normalized = normalizeConfig(config);
  const { enabled, host, port, token } = normalized.server;
  const loopback = isLoopback(host);
  const hosts = loopback ? [host] : [...new Set([host, ...interfaces])].filter(Boolean);
  const urls = hosts
    .filter((item) => item !== "0.0.0.0")
    .map((item) => `http://${item}:${port}/mcp`);
  return {
    enabled,
    host,
    port,
    token,
    urls,
    primaryUrl: urls[0] ?? `http://127.0.0.1:${port}/mcp`,
  };
}
