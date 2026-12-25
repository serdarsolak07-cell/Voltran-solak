#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$ROOT/.run/plugin-mcp.pid" ]]; then
  kill "$(cat "$ROOT/.run/plugin-mcp.pid")" 2>/dev/null || true
  rm -f "$ROOT/.run/plugin-mcp.pid"
  echo "durduruldu"
else
  echo "calismiyor"
fi
