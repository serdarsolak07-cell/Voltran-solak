#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$ROOT/.run/bakim-mcp.pid" ]; then kill "$(cat "$ROOT/.run/bakim-mcp.pid")" 2>/dev/null || true; rm -f "$ROOT/.run/bakim-mcp.pid"; fi
echo "bakim-mcp durduruldu"
