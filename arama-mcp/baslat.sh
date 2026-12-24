#!/usr/bin/env bash
# arama-mcp: Voltran web arama modulu (arama-ajan kopyasi). 127.0.0.1:3938, --reload yok.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$ROOT/.run"
LOG="$ROOT/.run/arama-mcp.log"
PIDF="$ROOT/.run/arama-mcp.pid"
PORT=3938
PY() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$ROOT/.venv/bin/python" "$@"; }
healthy() { PY -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:$PORT/api/health',timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:$PORT (zaten calisiyor)"; exit 0; fi
if [[ ! -x "$ROOT/.venv/bin/python" ]]; then echo ".venv yok. Once ./install.sh calistirin."; exit 1; fi
# Log boyut siniri: 2 MB ustunde .1 olarak dondur (silinmez)
if [[ -f "$LOG" ]] && (( $(stat -c%s "$LOG") > 2097152 )); then
  mv -f "$LOG" "$LOG.1"
fi
cd "$ROOT"
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH PYTHONPATH="$ROOT" \
  "$ROOT/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" >>"$LOG" 2>&1 < /dev/null &
echo $! > "$PIDF"
for _ in $(seq 1 80); do healthy && break; sleep 0.25; done
healthy
echo "http://127.0.0.1:$PORT"
