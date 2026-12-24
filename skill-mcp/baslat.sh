#!/usr/bin/env bash
# Paneli başlatır. Zaten doğru portta çalışıyorsa tarayıcıyı açar.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
mkdir -p "$ROOT/.run"

NODE="$ROOT/.tools/node/bin/node"
if [[ ! -x "$NODE" ]]; then
  NODE="$(command -v node || true)"
fi
if [[ -z "$NODE" || ! -f "$ROOT/dist/index.js" ]]; then
  echo "Kurulum eksik. Önce ./install.sh çalıştırın." >&2
  exit 1
fi

read_config() {
  "$NODE" --input-type=module -e "import { loadConfig } from './web/lib.mjs'; const c = loadConfig(); process.stdout.write(String(c.web.${1}))"
}
PORT="$(read_config port)"
HOST="$(read_config host)"
URL="http://${HOST}:${PORT}"

healthy() {
  curl -fsS "${URL}/api/health" >/dev/null 2>&1
}

if [[ -f "$ROOT/.run/web.pid" ]]; then
  OLD_PID="$(cat "$ROOT/.run/web.pid" || true)"
  if [[ -n "$OLD_PID" ]] && kill -0 "$OLD_PID" 2>/dev/null && ! healthy; then
    kill "$OLD_PID" 2>/dev/null || true
    sleep 0.3
  fi
fi

if ! healthy; then
  nohup "$NODE" "$ROOT/web/server.mjs" >"$ROOT/.run/web.log" 2>&1 &
  echo $! >"$ROOT/.run/web.pid"
  for _ in $(seq 1 40); do
    PORT="$(read_config port)"
    URL="http://${HOST}:${PORT}"
    if healthy; then
      break
    fi
    sleep 0.25
  done
fi

if ! healthy; then
  echo "Panel açılmadı. Günlük: $ROOT/.run/web.log" >&2
  exit 1
fi

echo "$URL"
if [[ "${1:-}" != "--no-browser" && -n "${DISPLAY:-${WAYLAND_DISPLAY:-}}" ]] && command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 || true
fi
