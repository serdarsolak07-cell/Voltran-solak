#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$ROOT/.run/parcalayici-mcp.pid" ]; then kill "$(cat "$ROOT/.run/parcalayici-mcp.pid")" 2>/dev/null || true; rm -f "$ROOT/.run/parcalayici-mcp.pid"; fi
echo "parcalayici-mcp durduruldu"
