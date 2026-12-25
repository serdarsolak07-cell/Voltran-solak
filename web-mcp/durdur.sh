#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$ROOT/.run/web-mcp.pid" ]]; then
  kill "$(cat "$ROOT/.run/web-mcp.pid")" 2>/dev/null || true
  rm -f "$ROOT/.run/web-mcp.pid"
  echo "durduruldu"
else
  echo "calismiyor"
fi
