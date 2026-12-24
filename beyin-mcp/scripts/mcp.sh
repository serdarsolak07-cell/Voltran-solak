#!/usr/bin/env bash
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/beyin_mcp.py" stdio
