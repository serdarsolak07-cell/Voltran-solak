#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec node "$ROOT/node_modules/@playwright/mcp/cli.js" --headless --isolated --no-sandbox --browser chrome --executable-path /usr/bin/google-chrome --output-dir "$ROOT/cikti"
