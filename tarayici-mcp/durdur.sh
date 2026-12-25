#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$ROOT/.run/tarayici-mcp.pid" ]; then kill "$(cat "$ROOT/.run/tarayici-mcp.pid")" 2>/dev/null || true; rm -f "$ROOT/.run/tarayici-mcp.pid"; fi
echo "tarayici-mcp durduruldu"
