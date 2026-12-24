from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.config import settings
from app.llm.deepseek import DeepSeekClient
from app.llm.ollama_client import OllamaClient


class LLMRouter:
    """Routes streaming and completion calls to DeepSeek cloud or local Ollama."""

    def __init__(self) -> None:
        self.deepseek = DeepSeekClient()
        self.ollama = OllamaClient()

    async def catalog(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        if self.deepseek.available():
            items.append(
                {
                    "id": f"deepseek:{settings.deepseek_model}",
                    "label": f"DeepSeek Cloud · {settings.deepseek_model}",
                    "provider": "deepseek",
                    "model": settings.deepseek_model,
                    "ready": True,
                }
            )
        else:
            items.append(
                {
                    "id": f"deepseek:{settings.deepseek_model}",
                    "label": f"DeepSeek Cloud · {settings.deepseek_model} (API anahtarı yok)",
                    "provider": "deepseek",
                    "model": settings.deepseek_model,
                    "ready": False,
                }
            )
        for m in await self.ollama.list_models():
            items.append(
                {
                    "id": f"ollama:{m['id']}",
                    "label": f"Ollama · {m['id']}"
                    + (f" ({m['parameter_size']})" if m.get("parameter_size") else ""),
                    "provider": "ollama",
                    "model": m["id"],
                    "ready": True,
                    "meta": m,
                }
            )
        return items

    def parse_model_ref(self, model_ref: str | None) -> tuple[str, str]:
        if not model_ref:
            if self.deepseek.available():
                return "deepseek", settings.deepseek_model
            return "ollama", ""
        if ":" in model_ref and model_ref.split(":", 1)[0] in {"deepseek", "ollama"}:
            provider, model = model_ref.split(":", 1)
            return provider, model
        if model_ref.startswith("deepseek"):
            return "deepseek", settings.deepseek_model
        return "ollama", model_ref

    async def stream(
        self,
        model_ref: str | None,
        messages: list[dict[str, str]],
        *,
        thinking: bool = False,
    ) -> AsyncIterator[dict[str, Any]]:
        provider, model = self.parse_model_ref(model_ref)
        if provider == "deepseek":
            async for ev in self.deepseek.stream(messages, thinking=thinking):
                yield ev
            return
        if not model:
            models = await self.ollama.list_models()
            if not models:
                yield {
                    "type": "error",
                    "text": "Ollama modeli bulunamadı. `ollama serve` çalışıyor mu ve en az bir model çekilmiş mi?",
                }
                return
            model = models[0]["id"]
        async for ev in self.ollama.stream(model, messages):
            yield ev

    async def complete_json(self, messages: list[dict[str, str]], model_ref: str | None = None) -> str:
        provider, model = self.parse_model_ref(model_ref)
        if provider == "deepseek" and self.deepseek.available():
            return await self.deepseek.complete(messages, json_mode=True)
        # Fallback: collect stream from ollama and hope for JSON
        chunks: list[str] = []
        if not model:
            models = await self.ollama.list_models()
            if not models:
                raise RuntimeError("Tamamlama için ne DeepSeek anahtarı ne de Ollama modeli var.")
            model = models[0]["id"]
        async for ev in self.ollama.stream(model, messages):
            if ev.get("type") == "token":
                chunks.append(ev["text"])
            elif ev.get("type") == "error":
                raise RuntimeError(ev["text"])
        return "".join(chunks)
