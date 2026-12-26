#!/usr/bin/env bash
# Voltran film-mcp: web + MCP ayni port (127.0.0.1:3946). Asil proje: ../../film mcp
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p "$ROOT/.run"
healthy() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import json,urllib.request; d=json.load(urllib.request.urlopen('http://127.0.0.1:3946/api/health',timeout=2)); raise SystemExit(0 if d.get('status')=='ok' else 1)" >/dev/null 2>&1; }
port_open() { env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 -c "import socket;socket.create_connection(('127.0.0.1',3946),timeout=2)" >/dev/null 2>&1; }
if healthy; then echo "http://127.0.0.1:3946 (zaten calisiyor)"; exit 0; fi
if port_open; then echo "3946 portu baska servis kullaniyor" >&2; exit 1; fi
BIN="$ROOT/../../film mcp/.venv/bin/film-mcp-web"
[ -x "$BIN" ] || { echo "film-mcp bulunamadi: $BIN" >&2; exit 1; }
setsid nohup env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH FILM_MCP_LANGUAGE=tr "$BIN" --host 127.0.0.1 --port 3946 --no-open --language tr >>"$ROOT/.run/film-mcp.log" 2>&1 < /dev/null &
echo $! > "$ROOT/.run/film-mcp.pid"
for _ in $(seq 1 60); do healthy && break; sleep 0.25; done
healthy && echo "http://127.0.0.1:3946"
