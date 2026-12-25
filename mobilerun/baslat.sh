#!/usr/bin/env bash
# mobil-mcp (Mobilerun tabanli telefon kontrolu): 127.0.0.1:3940 (MCP /mcp, saglik /saglik)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$ROOT/.run"
PY="$ROOT/.venv/bin/python"
export PATH="/home/s/Oyunlar/scrcpy:$PATH"
export ADBUTILS_ADB_PATH="/home/s/Oyunlar/scrcpy/adb"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3940/saglik',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3940 (zaten calisiyor)"; exit 0; fi
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$PY" "$ROOT/mobil_mcp.py" --port 3940 >>"$ROOT/.run/mobil-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/mobil-mcp.pid"
for _ in $(seq 1 40); do healthy && break; sleep 0.25; done
healthy
echo "http://127.0.0.1:3940"
