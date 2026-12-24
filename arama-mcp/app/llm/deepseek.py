from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.config import settings


class DeepSeekClient:
    def __init__(self) -> None:
        self.base = settings.deepseek_base_url.rstrip("/")
        self.model = settings.deepseek_model
        self.api_key = settings.deepseek_api_key

    def available(self) -> bool:
        return bool(self.api_key)

    async def stream(
        self,
        messages: list[dict[str, str]],
        *,
        thinking: bool = False,
    ) -> AsyncIterator[dict[str, Any]]:
        if not self.api_key:
            yield {"type": "error", "text": "DEEPSEEK_API_KEY tanımlı değil. .env dosyasına ekleyin."}
            return

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "thinking": {"type": "enabled" if thinking else "disabled"},
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self.base}/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                async with client.stream("POST", url, headers=headers, json=payload) as resp:
                    if resp.status_code >= 400:
                        body = await resp.aread()
                        yield {
                            "type": "error",
                            "text": f"DeepSeek HTTP {resp.status_code}: {body.decode('utf-8', 'replace')[:800]}",
                        }
                        return
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            yield {"type": "done"}
                            return
                        try:
                            import json

                            chunk = json.loads(data)
                        except Exception:
                            continue
                        choice = (chunk.get("choices") or [{}])[0]
                        delta = choice.get("delta") or {}
                        if delta.get("reasoning_content"):
                            yield {"type": "reasoning", "text": delta["reasoning_content"]}
                        if delta.get("content"):
                            yield {"type": "token", "text": delta["content"]}
        except httpx.HTTPError as exc:
            yield {"type": "error", "text": f"DeepSeek bağlantı hatası: {exc}"}

    async def complete(self, messages: list[dict[str, str]], *, json_mode: bool = False) -> str:
        if not self.api_key:
            raise RuntimeError("DEEPSEEK_API_KEY yok")
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "thinking": {"type": "disabled"},
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(f"{self.base}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return (((data.get("choices") or [{}])[0].get("message") or {}).get("content")) or ""
