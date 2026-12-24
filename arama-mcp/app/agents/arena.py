from __future__ import annotations

from typing import Any

from app.llm.gpu import LOCK
from app.llm.router import LLMRouter
from app.store.db import Store


class ArenaAgent:
    """Run the same prompt on several Ollama models one-by-one.

    Never loads two local models at once — 6 GB cards freeze otherwise.
    Cloud DeepSeek can run without the GPU lock.
    """

    def __init__(self, router: LLMRouter, store: Store) -> None:
        self.router = router
        self.store = store

    async def run(self, session_id: str, prompt: str, model_refs: list[str]) -> list[dict[str, Any]]:
        seen: list[str] = []
        for ref in model_refs:
            if ref and ref not in seen:
                seen.append(ref)
        results: list[dict[str, Any]] = []
        for ref in seen[:4]:
            provider = "deepseek" if str(ref).startswith("deepseek") else "ollama"
            if provider == "ollama":
                async with LOCK:
                    row = await self._one(ref, prompt)
            else:
                row = await self._one(ref, prompt)
            results.append(row)
            self.store.add_comparison(session_id, prompt, row)
        return results

    async def _one(self, model_ref: str, prompt: str) -> dict[str, Any]:
        chunks: list[str] = []
        err = ""
        async for ev in self.router.stream(model_ref, [{"role": "user", "content": prompt}]):
            if ev.get("type") == "token":
                chunks.append(ev["text"])
            elif ev.get("type") == "error":
                err = ev.get("text") or "hata"
        text = "".join(chunks).strip()
        return {
            "model": model_ref,
            "ok": bool(text) and not err,
            "text": text[:2000],
            "error": err,
        }
