#!/usr/bin/env bash
# stdio MCP: talimat-mcp
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$ROOT/mcp_sunucu.py" --stdio
