from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.config import settings


class OllamaClient:
    def __init__(self) -> None:
        self.base = settings.ollama_base_url.rstrip("/")
        self.timeout = settings.ollama_timeout_seconds

    async def list_models(self) -> list[dict[str, Any]]:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base}/api/tags")
                resp.raise_for_status()
                models = resp.json().get("models") or []
        except httpx.HTTPError:
            return []
        out = []
        for m in models:
            details = m.get("details") or {}
            out.append(
                {
                    "id": m.get("name") or m.get("model"),
                    "name": m.get("name") or m.get("model"),
                    "size": m.get("size"),
                    "family": details.get("family"),
                    "parameter_size": details.get("parameter_size"),
                    "quantization": details.get("quantization_level"),
                    "modified_at": m.get("modified_at"),
                    "provider": "ollama",
                }
            )
        return out

    async def health(self) -> dict[str, Any]:
        models = await self.list_models()
        return {
            "ok": bool(models) or await self._ping(),
            "base_url": self.base,
            "model_count": len(models),
            "models": [m["id"] for m in models],
        }

    async def _ping(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(self.base)
                return resp.status_code < 500
        except httpx.HTTPError:
            return False

    async def stream(self, model: str, messages: list[dict[str, str]]) -> AsyncIterator[dict[str, Any]]:
        payload = {"model": model, "messages": messages, "stream": True}
        try:
            async with httpx.AsyncClient(timeout=float(self.timeout)) as client:
                async with client.stream("POST", f"{self.base}/api/chat", json=payload) as resp:
                    if resp.status_code >= 400:
                        body = await resp.aread()
                        yield {
                            "type": "error",
                            "text": f"Ollama HTTP {resp.status_code}: {body.decode('utf-8', 'replace')[:800]}",
                        }
                        return
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        try:
                            import json

                            chunk = json.loads(line)
                        except Exception:
                            continue
                        msg = chunk.get("message") or {}
                        if msg.get("content"):
                            yield {"type": "token", "text": msg["content"]}
                        if chunk.get("done"):
                            yield {"type": "done"}
                            return
        except httpx.HTTPError as exc:
            yield {"type": "error", "text": f"Ollama bağlantı hatası: {exc}"}

    async def pull(self, model: str) -> AsyncIterator[dict[str, Any]]:
        payload = {"name": model, "stream": True}
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("POST", f"{self.base}/api/pull", json=payload) as resp:
                    if resp.status_code >= 400:
                        body = await resp.aread()
                        yield {
                            "type": "error",
                            "text": f"Ollama pull HTTP {resp.status_code}: {body.decode('utf-8', 'replace')[:800]}",
                        }
                        return
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        try:
                            import json

                            chunk = json.loads(line)
                        except Exception:
                            yield {"type": "log", "text": line[:300]}
                            continue
                        if chunk.get("error"):
                            yield {"type": "error", "text": str(chunk["error"])}
                            return
                        total = float(chunk.get("total") or 0)
                        completed = float(chunk.get("completed") or 0)
                        pct = round(100.0 * completed / total, 1) if total else None
                        yield {
                            "type": "progress",
                            "status": chunk.get("status") or "",
                            "digest": chunk.get("digest") or "",
                            "total": total,
                            "completed": completed,
                            "percent": pct,
                        }
                    yield {"type": "done", "model": model}
        except httpx.HTTPError as exc:
            yield {"type": "error", "text": f"Ollama pull bağlantı hatası: {exc}"}
