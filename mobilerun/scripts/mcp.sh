#!/usr/bin/env bash
# stdio MCP (panel/istemciler icin)
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="/home/s/Oyunlar/scrcpy:$PATH"
export ADBUTILS_ADB_PATH="/home/s/Oyunlar/scrcpy/adb"
exec env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$ROOT/.venv/bin/python" "$ROOT/mobil_mcp.py" --stdio
