#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$ROOT/.run" "$ROOT/durum"
PY() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$@"; }
healthy() { PY -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3930/api/health',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3930 (zaten calisiyor)"; exit 0; fi
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$ROOT/gozcu_mcp.py" serve >"$ROOT/.run/gozcu-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/gozcu-mcp.pid"
for _ in $(seq 1 40); do healthy && break; sleep 0.25; done
healthy
echo "http://127.0.0.1:3930"
if [[ "${1:-}" != "--no-browser" && -n "${DISPLAY:-${WAYLAND_DISPLAY:-}}" ]] && command -v xdg-open >/dev/null; then
  xdg-open http://127.0.0.1:3930 >/dev/null 2>&1 || true
fi
