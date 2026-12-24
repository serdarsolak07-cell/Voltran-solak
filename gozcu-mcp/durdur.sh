#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$ROOT/.run/gozcu-mcp.pid" ]]; then
  kill "$(cat "$ROOT/.run/gozcu-mcp.pid")" 2>/dev/null || true
  rm -f "$ROOT/.run/gozcu-mcp.pid"
  echo "durduruldu"
else
  echo "calismiyor"
fi
