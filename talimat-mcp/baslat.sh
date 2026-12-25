#!/usr/bin/env bash
# talimat-mcp: Voltran SpecKit talimat/sartname modulu. 127.0.0.1:3939 (panel+MCP ayni port)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$ROOT/.run"
PY() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$@"; }
healthy() { PY -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3939/saglik',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3939 (zaten calisiyor)"; exit 0; fi
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$ROOT/mcp_sunucu.py" --port 3939 >>"$ROOT/.run/talimat-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/talimat-mcp.pid"
for _ in $(seq 1 40); do healthy && break; sleep 0.25; done
healthy
echo "http://127.0.0.1:3939"
