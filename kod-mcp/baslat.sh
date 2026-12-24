#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$ROOT/.run"
PY() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$@"; }
healthy() { PY -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3928/api/health',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3928 (zaten calisiyor)"; exit 0; fi
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$ROOT/kod_mcp.py" serve >"$ROOT/.run/kod-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/kod-mcp.pid"
for _ in $(seq 1 40); do healthy && break; sleep 0.25; done
healthy
echo "http://127.0.0.1:3928"
if [[ "${1:-}" != "--no-browser" && -n "${DISPLAY:-${WAYLAND_DISPLAY:-}}" ]] && command -v xdg-open >/dev/null; then
  xdg-open http://127.0.0.1:3928 >/dev/null 2>&1 || true
fi
