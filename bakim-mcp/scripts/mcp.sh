#!/usr/bin/env bash
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT/../ortak/.venv/bin/python"; [ -x "$PY" ] || PY=python3
exec env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$PY" "$ROOT/bakim_mcp.py" --stdio
