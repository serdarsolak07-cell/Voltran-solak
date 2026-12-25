from __future__ import annotations

import asyncio

# One local-GPU job at a time. 6 GB and 16 GB both use this lock.
# 16 GB may later allow a second concurrent *cloud* job; local Ollama still serial.
LOCK = asyncio.Lock()
