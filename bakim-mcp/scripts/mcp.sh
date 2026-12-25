#!/usr/bin/env bash
exec env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/bakim_mcp.py" --stdio
