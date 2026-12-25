#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$ROOT/.run/devtools-mcp.pid" ]; then kill "$(cat "$ROOT/.run/devtools-mcp.pid")" 2>/dev/null || true; rm -f "$ROOT/.run/devtools-mcp.pid"; fi
echo "devtools-mcp durduruldu"
