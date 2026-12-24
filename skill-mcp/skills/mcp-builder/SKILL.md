---
name: mcp-builder
description: "Build an MCP (Model Context Protocol) server with tools, resources, and prompts. Follows the official MCP spec and best practices."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Write, Bash, Glob
---

# MCP Builder

Scaffold and implement a complete MCP server based on the requirement in $ARGUMENTS.

## STEP 1: UNDERSTAND THE REQUIREMENT

Parse $ARGUMENTS to determine:
- What service or capability the MCP server exposes
- Which transport to use: stdio (for local CLI tools, default), SSE or HTTP (for server deployments)
- Target runtime: Node.js (TypeScript), Python, or other

If not specified, default to stdio transport with Node.js/TypeScript.

## STEP 2: DESIGN THE API SURFACE

Before writing code, design the tool/resource/prompt API:

**Tools** — actions the model can invoke (e.g., `send_email`, `query_database`)
**Resources** — data the model can read (e.g., `file://`, `db://table`)
**Prompts** — reusable prompt templates

For each tool, define:
- Name (snake_case)
- Description (1 sentence — this is what the model reads to decide when to call it)
- Input schema (JSON Schema)
- Return type and format

## STEP 3: SCAFFOLD THE PROJECT

Create the project structure:
```
mcp-{name}/
  src/
    index.ts        # Entry point — creates and starts the server
    tools/          # One file per tool
    resources/      # One file per resource (if any)
  package.json
  tsconfig.json
  README.md
```

Use `@modelcontextprotocol/sdk` (npm) for Node.js. Use `mcp` (pip) for Python.

## STEP 4: IMPLEMENT TOOLS

For each tool:
- Validate inputs with Zod (TypeScript) or Pydantic (Python) — never trust raw inputs
- Return structured results using MCP's `CallToolResult` format
- Handle errors explicitly — return `isError: true` with a user-readable message, never throw unhandled exceptions
- Keep each tool focused on one operation

## STEP 5: IMPLEMENT SERVER ENTRY POINT

Wire up the MCP server:
- Register all tools, resources, and prompts
- Configure transport (stdio or SSE)
- Add graceful error handling for the server lifecycle

## STEP 6: TEST

Run the server and verify:
- It starts without errors
- Tool schemas are valid JSON Schema
- At least one tool can be called and returns a result

Provide the test command in the README.

## ANTI-PATTERNS

- Tools that do too many things (one tool = one operation)
- Vague tool descriptions that won't help the model decide when to call
- No input validation
- Swallowing errors silently instead of returning `isError: true`
- Hardcoding credentials in the server — use environment variables
