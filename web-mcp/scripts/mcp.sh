#!/usr/bin/env bash
exec python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/web_mcp.py" stdio
