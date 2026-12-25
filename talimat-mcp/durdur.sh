#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PIDF="$ROOT/.run/talimat-mcp.pid"
if [[ -f "$PIDF" ]]; then
  pid="$(cat "$PIDF")"
  if [[ -n "$pid" ]] && tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "mcp_sunucu.py"; then
    kill "$pid" 2>/dev/null || true
  fi
  rm -f "$PIDF"; echo "durduruldu"
else echo "calismiyor"; fi
