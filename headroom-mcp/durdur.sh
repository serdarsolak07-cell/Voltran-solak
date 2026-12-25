#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$ROOT/.run/headroom-mcp.pid" ]; then kill "$(cat "$ROOT/.run/headroom-mcp.pid")" 2>/dev/null || true; rm -f "$ROOT/.run/headroom-mcp.pid"; fi
echo "headroom-mcp durduruldu"
