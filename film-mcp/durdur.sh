#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$ROOT/.run/film-mcp.pid" ]; then kill "$(cat "$ROOT/.run/film-mcp.pid")" 2>/dev/null || true; rm -f "$ROOT/.run/film-mcp.pid"; fi
echo "film-mcp durduruldu"
