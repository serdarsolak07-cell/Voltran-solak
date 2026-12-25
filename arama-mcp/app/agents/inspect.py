from __future__ import annotations

import re
from typing import Any

import httpx

from app.agents.hardware import recommend_quant
from app.agents.huggingface import HuggingFaceAgent


class InspectAgent:
    """Read README / model card features. Does not load weights onto the GPU."""

    def __init__(self) -> None:
        self.hf = HuggingFaceAgent()

    async def inspect(self, item: dict[str, Any]) -> dict[str, Any]:
        source = item.get("source")
        if source in {"huggingface", "hf_datasets"}:
            return await self._hf(item)
        if source in {"github", "gitlab"}:
            return await self._repo(item)
        if source == "ollama_lib":
            return await self._ollama(item)
        return {
            "ok": True,
            "title": item.get("title"),
            "url": item.get("url"),
            "features": self._features_from_text((item.get("summary") or "") + " " + (item.get("title") or "")),
            "summary": item.get("summary") or "",
            "quant": recommend_quant(item),
        }

    async def _hf(self, item: dict[str, Any]) -> dict[str, Any]:
        mid = item.get("id")
        is_dataset = item.get("source") == "hf_datasets" or item.get("kind") == "dataset"
        info = await (self.hf.dataset_info(mid) if is_dataset else self.hf.model_info(mid))
        card = info.get("cardData") or {}
        tags = info.get("tags") or item.get("tags") or []
        text = " ".join(
            [
                str(card.get("description") or ""),
                " ".join(tags),
                item.get("summary") or "",
            ]
        )
        readme_prefix = "https://huggingface.co/datasets" if is_dataset else "https://huggingface.co"
        readme = await self._raw(f"{readme_prefix}/{mid}/raw/main/README.md")
        if readme:
            text = readme[:4000] + "\n" + text
        feats = self._features_from_text(text)
        if card.get("pipeline_tag"):
            feats.insert(0, f"görev: {card.get('pipeline_tag')}")
        if card.get("license"):
            feats.append(f"lisans: {card.get('license')}")
        return {
            "ok": True,
            "title": mid,
            "url": item.get("url"),
            "features": list(dict.fromkeys(feats))[:16],
            "summary": (readme or item.get("summary") or "")[:600],
            "tags": tags[:12],
            "gated": bool(info.get("gated")),
            "quant": recommend_quant({**item, "tags": tags, "summary": text}),
        }

    async def _repo(self, item: dict[str, Any]) -> dict[str, Any]:
        url = item.get("url") or ""
        raw = ""
        if item.get("source") == "github" and item.get("id") and "/" in str(item.get("id")):
            owner, repo = str(item["id"]).split("/", 1)
            raw = await self._raw(f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/README.md")
            if not raw:
                raw = await self._raw(f"https://raw.githubusercontent.com/{owner}/{repo}/master/README.md")
        feats = self._features_from_text((raw or "") + " " + (item.get("summary") or ""))
        return {
            "ok": True,
            "title": item.get("title"),
            "url": url,
            "features": feats[:16],
            "summary": (raw or item.get("summary") or "")[:600],
            "language": item.get("language"),
            "stars": item.get("stars"),
            "quant": recommend_quant(item),
        }

    async def _ollama(self, item: dict[str, Any]) -> dict[str, Any]:
        name = item.get("id")
        text = item.get("summary") or ""
        return {
            "ok": True,
            "title": name,
            "url": item.get("url"),
            "features": self._features_from_text(text + " " + str(name)),
            "summary": text,
            "ollama_hint": item.get("ollama_hint") or f"ollama pull {name}",
            "quant": recommend_quant(item),
        }

    @staticmethod
    async def _raw(url: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code >= 400:
                    return ""
                return resp.text
        except Exception:
            return ""

    @staticmethod
    def _features_from_text(text: str) -> list[str]:
        t = (text or "").lower()
        catalog = [
            ("abliterated / uncensored", r"abliterat|uncensor|unfiltered"),
            ("LoRA / PEFT / QLoRA", r"\blora\b|qlora|\bpeft\b"),
            ("GGUF / Ollama", r"gguf|ollama"),
            ("kod / code", r"coding|code llama|coder|starcoder"),
            ("instruct / chat", r"instruct|chat|conversation"),
            ("vision", r"vision|multimodal|vlm"),
            ("embedding / RAG", r"embed|rag|retrieval"),
            ("MoE", r"\bmoe\b|mixture of experts"),
            ("Türkçe", r"turkish|türkçe|turkce"),
            ("eğitim scripti", r"train|finetune|fine-tune"),
            ("Apache / MIT lisans", r"apache-2|mit license|\bmit\b"),
        ]
        hits = [label for label, pat in catalog if re.search(pat, t)]
        size = re.search(r"(\d+\.?\d*)\s*[bB]\b", text or "")
        if size:
            hits.append(f"boyut ipucu: {size.group(0)}")
        return hits or ["kart / README özeti (etiket çıkmadı)"]
