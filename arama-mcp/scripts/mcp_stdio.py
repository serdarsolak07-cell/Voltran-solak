#!/usr/bin/env python3
"""MCP stdio sunucusu — AramaAjan'ı masaüstü istemcilerine (Claude Desktop, Cursor…) bağlar.

Kullanım:
    python scripts/mcp_stdio.py

İstemci yapılandırması:
    {"mcpServers": {"aramaajan": {"command": "python", "args": ["/tam/yol/scripts/mcp_stdio.py"]}}}

Protokol çıktısı stdout'a, günlükler stderr'e yazılır.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.mcp_server import SERVER_VERSION, mcp  # noqa: E402
from app.runtime import graph  # noqa: E402


def write(payload: dict | list | None) -> None:
    if payload is None:
        return
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


async def handle(raw: str) -> None:
    try:
        message = json.loads(raw)
    except json.JSONDecodeError as exc:
        write({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"ayrıştırma hatası: {exc}"}})
        return

    prefs = graph.preferences()
    if isinstance(message, list):
        responses = []
        for item in message:
            if isinstance(item, dict):
                response = await mcp.handle(item, prefs)
                if response is not None:
                    responses.append(response)
        write(responses or None)
        return

    if isinstance(message, dict):
        write(await mcp.handle(message, prefs))


async def main() -> int:
    loop = asyncio.get_running_loop()
    print(f"AramaAjan MCP stdio {SERVER_VERSION} hazır", file=sys.stderr)
    while True:
        line = await loop.run_in_executor(None, sys.stdin.readline)
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        await handle(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
