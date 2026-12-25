#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PIDF="$ROOT/.run/arama-mcp.pid"
if [[ -f "$PIDF" ]]; then
  pid="$(cat "$PIDF")"
  # Sadece bu modulun surecini durdur
  if [[ -n "$pid" ]] && tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -q "uvicorn app.main:app"; then
    kill "$pid" 2>/dev/null || true
  fi
  mv -f "$PIDF" "$PIDF.durduruldu" 2>/dev/null || true
  echo "durduruldu"
else
  echo "calismiyor"
fi
