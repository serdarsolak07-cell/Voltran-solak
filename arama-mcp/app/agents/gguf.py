from __future__ import annotations

import re
from typing import Any

import httpx

from app.agents.huggingface import HuggingFaceAgent
from app.llm.ollama_client import OllamaClient

QUANT_ORDER = [
    "Q4_K_M",
    "Q5_K_M",
    "Q4_K_S",
    "IQ4_XS",
    "Q5_K_S",
    "Q3_K_M",
    "Q6_K",
    "Q8_0",
    "Q4_0",
    "Q2_K",
]


class GGUFAgent:
    """Resolve a Hugging Face model to an existing GGUF artifact, then pull via Ollama.

    Does not convert safetensors locally. If no GGUF exists, returns links only.
    """

    def __init__(self, hf: HuggingFaceAgent | None = None, ollama: OllamaClient | None = None) -> None:
        self.hf = hf or HuggingFaceAgent()
        self.ollama = ollama or OllamaClient()

    async def resolve(self, item: dict[str, Any], prefer: str = "") -> dict[str, Any]:
        model_id = (item.get("id") or item.get("title") or "").strip()
        if not model_id:
            return {"ok": False, "error": "Model id yok"}
        info = await self.hf.model_info(model_id)
        files = self._gguf_files(info.get("siblings") or [])
        repo_id = model_id
        source = "self"
        if not files:
            siblings = await self._find_gguf_repos(model_id)
            if siblings:
                source = "sibling"
                repo_id = siblings[0]["id"]
                info = await self.hf.model_info(repo_id)
                files = self._gguf_files(info.get("siblings") or [])
        if not files:
            return {
                "ok": False,
                "reason": "no-gguf",
                "model_id": model_id,
                "url": f"https://huggingface.co/{model_id}",
                "message": (
                    "Bu kartın hazır GGUF ağırlığı yok. Yerelde safetensors→GGUF dönüşümü "
                    "yapılmıyor (saatler + on GB RAM). GGUF etiketli bir varyant arayın."
                ),
                "candidates": [],
            }
        chosen = self._pick_quant(files, prefer)
        quant = chosen["quant"]
        ollama_ref = f"hf.co/{repo_id}:{quant}" if quant else f"hf.co/{repo_id}"
        return {
            "ok": True,
            "model_id": model_id,
            "gguf_repo": repo_id,
            "source": source,
            "url": f"https://huggingface.co/{repo_id}",
            "quant": quant,
            "filename": chosen.get("filename"),
            "size_bytes": chosen.get("size"),
            "ollama_ref": ollama_ref,
            "ollama_cmd": f"ollama pull {ollama_ref}",
            "files": files[:12],
        }

    async def pull(self, resolved: dict[str, Any]) -> Any:
        ref = resolved.get("ollama_ref")
        if not ref:
            raise RuntimeError("ollama_ref yok; önce resolve edin")
        async for ev in self.ollama.pull(ref):
            yield ev

    async def _find_gguf_repos(self, model_id: str) -> list[dict[str, Any]]:
        name = model_id.split("/")[-1]
        name = re.sub(r"(?i)(-instruct|-chat|-base|-hf)$", "", name)
        queries = [f"{name} GGUF", f"{model_id} GGUF", name]
        seen: set[str] = set()
        found: list[dict[str, Any]] = []
        for q in queries:
            items = await self.hf.search_gguf(q, limit=6)
            for it in items:
                mid = it.get("id")
                if not mid or mid in seen:
                    continue
                seen.add(mid)
                found.append(it)
            if found:
                break
        return found

    @staticmethod
    def _gguf_files(siblings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for sib in siblings:
            name = sib.get("rfilename") or sib.get("filename") or ""
            if not name.lower().endswith(".gguf"):
                continue
            quant = GGUFAgent._quant_of(name)
            out.append(
                {
                    "filename": name,
                    "size": sib.get("size"),
                    "quant": quant,
                }
            )
        return out

    @staticmethod
    def _quant_of(filename: str) -> str:
        upper = filename.upper()
        for q in QUANT_ORDER + ["F16", "F32", "BF16"]:
            if q in upper:
                return q
        m = re.search(r"\.(Q[0-9][A-Z0-9_]+)\.GGUF$", upper)
        return m.group(1) if m else ""

    @staticmethod
    def _pick_quant(files: list[dict[str, Any]], prefer: str) -> dict[str, Any]:
        if prefer:
            for f in files:
                if (f.get("quant") or "").upper() == prefer.upper():
                    return f
        for wanted in QUANT_ORDER:
            for f in files:
                if (f.get("quant") or "").upper() == wanted:
                    return f
        return files[0]
