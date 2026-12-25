import http from "node:http";
import path from "node:path";
import { REPO_ROOT, loadConfig, normalizeConfig, tokenMatches } from "./lib.mjs";

const MAX_BODY = 512 * 1024;

async function readJsonBody(request) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > MAX_BODY) throw new Error("İstek 512 KB sınırını aşıyor");
    chunks.push(chunk);
  }
  if (chunks.length === 0) return undefined;
  const text = Buffer.concat(chunks).toString("utf8").trim();
  if (text.length === 0) return undefined;
  return JSON.parse(text);
}

function reply(response, status, payload, headers = {}) {
  const body = Buffer.isBuffer(payload) || typeof payload === "string" ? payload : JSON.stringify(payload);
  response.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    ...headers,
  });
  response.end(body);
}

export async function startMcpHttp(configInput, { log = () => {} } = {}) {
  const { StreamableHTTPServerTransport } = await import(
    "@modelcontextprotocol/sdk/server/streamableHttp.js"
  );
  const { LocalSkillsServer, getAllSkillsDirectories } = await import("../dist/index.js");

  const config = normalizeConfig(configInput);
  const { host, port, token } = config.server;
  if (token.length === 0) {
    throw new Error("HTTP sunucusu için token yok; ./install.sh ile üretin");
  }

  const buildServer = () => {
    const dirs = getAllSkillsDirectories({
      cwd: REPO_ROOT,
      dirs: config.skills.extraDirs,
      noDefaultDirs: config.skills.noDefaultDirs,
      noBuiltins: config.skills.noBuiltins,
      projectDirs: config.skills.projectDirs,
      env: {},
    });
    return new LocalSkillsServer(dirs, {
      recursive: config.skills.recursive,
      compact: config.skills.compact,
      skipProcessGuards: true,
    });
  };

  const server = http.createServer(async (request, response) => {
    const url = new URL(request.url ?? "/", "http://127.0.0.1");
    if (url.pathname === "/health") {
      reply(response, 200, { ok: true, name: "local-skills-mcp", transport: "http" });
      return;
    }
    if (url.pathname !== "/mcp") {
      reply(response, 404, { error: "Bilinmeyen yol" });
      return;
    }
    if (!tokenMatches(request.headers.authorization, token)) {
      reply(
        response,
        401,
        { error: "Yetkisiz. Authorization: Bearer <token> başlığı gerekli." },
        { "www-authenticate": 'Bearer realm="local-skills"' }
      );
      return;
    }

    const skills = buildServer();
    const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
    response.on("close", () => {
      void transport.close().catch(() => {});
      void skills.close().catch(() => {});
    });

    try {
      await skills.getServer().connect(transport);
      const body = request.method === "POST" ? await readJsonBody(request) : undefined;
      await transport.handleRequest(request, response, body);
    } catch (error) {
      log(`[MCP HTTP] istek hatası: ${error.message}`);
      if (!response.headersSent) {
        reply(response, 500, {
          jsonrpc: "2.0",
          error: { code: -32603, message: "Sunucu hatası" },
          id: null,
        });
      }
    }
  });

  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(port, host, resolve);
  });

  const display = host === "0.0.0.0" || host === "::" ? "tüm arayüzler" : host;
  log(`MCP HTTP ${display}:${port}/mcp`);
  return { server, port, host, close: () => new Promise((resolve) => server.close(resolve)) };
}

export function mcpHttpFromConfig() {
  const config = loadConfig();
  return startMcpHttp(config, { log: (line) => process.stdout.write(`${line}\n`) });
}

if (process.argv[1] && path.resolve(process.argv[1]) === new URL(import.meta.url).pathname) {
  await mcpHttpFromConfig();
}
