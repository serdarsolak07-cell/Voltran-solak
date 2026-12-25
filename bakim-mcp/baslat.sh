#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p "$ROOT/.run"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3941/saglik',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3941 (zaten calisiyor)"; exit 0; fi
PY="$ROOT/../ortak/.venv/bin/python"; [ -x "$PY" ] || PY=python3
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$PY" "$ROOT/bakim_mcp.py" >>"$ROOT/.run/bakim-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/bakim-mcp.pid"
for _ in $(seq 1 40); do healthy && break; sleep 0.25; done
healthy && echo "http://127.0.0.1:3941"
