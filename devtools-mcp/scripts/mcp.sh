#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec node "$ROOT/node_modules/chrome-devtools-mcp/out/Default/gen/src/bin/chrome-devtools-mcp.js" --slim --headless --isolated --executablePath=/usr/bin/google-chrome --no-usage-statistics --no-performance-crux --chromeArg=--no-sandbox
