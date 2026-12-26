#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$ROOT/.run/beyin-mcp.pid" ]]; then
  kill "$(cat "$ROOT/.run/beyin-mcp.pid")" 2>/dev/null || true
  rm -f "$ROOT/.run/beyin-mcp.pid"
fi
# pid dosyasi yoksa portlari tutan sureci kapat (yetim surec)
fuser -k 3936/tcp 3937/tcp 2>/dev/null || true
echo "durduruldu"
