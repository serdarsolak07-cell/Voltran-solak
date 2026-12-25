import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {
  configToEnv,
  defaultConfig,
  normalizeConfig,
  registerClients,
  shellExports,
} from "./lib.mjs";

test("normalizeConfig keeps loopback and drops a public host", () => {
  const config = normalizeConfig({
    web: { host: "0.0.0.0", port: 3921 },
    skills: { extraDirs: [" ~/skills ", ""], recursive: true },
  });
  assert.equal(config.web.host, "127.0.0.1");
  assert.equal(config.web.port, 3921);
  assert.deepEqual(config.skills.extraDirs, ["~/skills"]);
  assert.equal(config.skills.recursive, true);
  assert.equal(config.skills.compact, false);
});

test("configToEnv only emits enabled flags", () => {
  const env = configToEnv({
    ...defaultConfig(),
    skills: { ...defaultConfig().skills, extraDirs: ["a", "b"], recursive: true },
  });
  assert.equal(env.SKILLS_DIRS, `a${path.delimiter}b`);
  assert.equal(env.LOCAL_SKILLS_RECURSIVE, "1");
  assert.equal(env.LOCAL_SKILLS_COMPACT, undefined);
});

test("shellExports does not override an existing variable", () => {
  const config = defaultConfig();
  config.skills.recursive = true;
  config.skills.extraDirs = ["a b"];
  const text = shellExports(config, { LOCAL_SKILLS_RECURSIVE: "1" });
  assert.equal(text.includes("LOCAL_SKILLS_RECURSIVE"), false);
  assert.match(text, /SKILLS_DIRS='a b'/);
});

test("registerClients writes only the local-skills entry and keeps the rest", () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "lsmcp-"));
  const cursor = path.join(home, ".cursor");
  fs.mkdirSync(cursor);
  fs.writeFileSync(
    path.join(cursor, "mcp.json"),
    JSON.stringify({ mcpServers: { other: { command: "keep" } } })
  );

  const result = registerClients({
    home,
    command: "/opt/local-skills/scripts/mcp.sh",
    args: [],
    ids: ["cursor", "claude", "opencode"],
  });

  assert.deepEqual(result.updated.map((item) => item.id), ["cursor"]);
  assert.equal(result.skipped.some((item) => item.id === "claude"), true);
  const written = JSON.parse(fs.readFileSync(path.join(cursor, "mcp.json"), "utf8"));
  assert.equal(written.mcpServers.other.command, "keep");
  assert.equal(written.mcpServers["local-skills"].command, "/opt/local-skills/scripts/mcp.sh");
  assert.equal(fs.existsSync(path.join(cursor, "mcp.json.bak-local-skills")), true);
});
