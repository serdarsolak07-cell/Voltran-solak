from __future__ import annotations

from typing import Any

import httpx

from app.config import settings


class HuggingFaceAgent:
    BASE = "https://huggingface.co/api"

    def __init__(self) -> None:
        self.token = settings.hf_token

    def _headers(self) -> dict[str, str]:
        headers = {"User-Agent": "AramaAjan/1.0"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def search(
        self,
        query: str,
        targets: list[str] | None = None,
        task: str = "",
        limit: int = 8,
    ) -> list[dict[str, Any]]:
        targets = targets or ["model"]
        results: list[dict[str, Any]] = []
        if "model" in targets or not targets:
            results.extend(await self._search_models(query, task, limit))
        if "dataset" in targets:
            results.extend(await self._search_datasets(query, limit // 2 or 4))
        return results

    async def _search_models(
        self,
        query: str,
        task: str,
        limit: int,
        sort: str = "downloads",
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "search": query,
            "limit": min(limit, 30),
            "sort": sort,
            "direction": -1,
            "full": "true",
        }
        if task:
            params["filter"] = task
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/models", headers=self._headers(), params=params)
            resp.raise_for_status()
            items = resp.json()
        out = []
        for m in items:
            model_id = m.get("id") or m.get("modelId")
            pipeline = m.get("pipeline_tag") or ""
            downloads = m.get("downloads") or 0
            likes = m.get("likes") or 0
            tags = m.get("tags") or []
            out.append(
                {
                    "source": "huggingface",
                    "kind": "model",
                    "id": model_id,
                    "title": model_id,
                    "url": f"https://huggingface.co/{model_id}",
                    "summary": self._summary(m),
                    "task": pipeline,
                    "downloads": downloads,
                    "likes": likes,
                    "tags": tags[:12],
                    "library": (m.get("library_name") or ""),
                    "gated": bool(m.get("gated")),
                    "private": bool(m.get("private")),
                    "downloadable": not bool(m.get("gated") or m.get("private")),
                    "ollama_hint": self._ollama_hint(model_id, tags),
                }
            )
        return out

    async def _search_datasets(self, query: str, limit: int, sort: str = "downloads") -> list[dict[str, Any]]:
        params = {"search": query, "limit": min(limit, 20), "sort": sort, "direction": -1}
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/datasets", headers=self._headers(), params=params)
            resp.raise_for_status()
            items = resp.json()
        out = []
        for d in items:
            did = d.get("id")
            out.append(
                {
                    "source": "huggingface",
                    "kind": "dataset",
                    "id": did,
                    "title": did,
                    "url": f"https://huggingface.co/datasets/{did}",
                    "summary": d.get("description") or "",
                    "downloads": d.get("downloads") or 0,
                    "likes": d.get("likes") or 0,
                    "downloadable": True,
                }
            )
        return out

    async def search_models(
        self,
        query: str,
        limit: int = 8,
        sort: str = "downloads",
        task: str = "",
    ) -> list[dict[str, Any]]:
        return await self._search_models(query, task, limit, sort=sort)

    async def search_datasets(self, query: str, limit: int = 6, sort: str = "downloads") -> list[dict[str, Any]]:
        return await self._search_datasets(query, limit, sort=sort)

    async def search_spaces(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "search": query,
            "limit": min(limit, 20),
            "sort": "likes",
            "direction": -1,
            "full": "true",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/spaces", headers=self._headers(), params=params)
            resp.raise_for_status()
            items = resp.json()
        out = []
        for sp in items:
            sid = sp.get("id") or sp.get("name")
            if not sid:
                continue
            out.append(
                {
                    "source": "hf_spaces",
                    "kind": "space",
                    "id": sid,
                    "title": sid,
                    "url": f"https://huggingface.co/spaces/{sid}",
                    "summary": (sp.get("cardData") or {}).get("title") or f"Demo alanı · {sp.get('sdk') or 'static'}",
                    "likes": sp.get("likes") or 0,
                    "sdk": sp.get("sdk"),
                    "downloadable": False,
                }
            )
        return out

    @staticmethod
    def _summary(m: dict[str, Any]) -> str:
        bits = []
        if m.get("pipeline_tag"):
            bits.append(str(m["pipeline_tag"]))
        if m.get("downloads"):
            bits.append(f"{m['downloads']:,} indirme")
        if m.get("likes"):
            bits.append(f"{m['likes']} beğeni")
        return " · ".join(bits)

    async def model_info(self, model_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/models/{model_id}", headers=self._headers())
            if resp.status_code == 404:
                return {"id": model_id, "siblings": []}
            resp.raise_for_status()
            return resp.json()

    async def dataset_info(self, dataset_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/datasets/{dataset_id}", headers=self._headers())
            if resp.status_code == 404:
                return {"id": dataset_id, "siblings": []}
            resp.raise_for_status()
            return resp.json()

    async def search_gguf(self, query: str, limit: int = 6) -> list[dict[str, Any]]:
        params: dict[str, Any] = {
            "search": query,
            "limit": min(limit, 15),
            "sort": "downloads",
            "direction": -1,
            "filter": "gguf",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(f"{self.BASE}/models", headers=self._headers(), params=params)
            resp.raise_for_status()
            items = resp.json()
        out = []
        for m in items:
            mid = m.get("id") or m.get("modelId")
            tags = [t.lower() for t in (m.get("tags") or [])]
            name = (mid or "").lower()
            if "gguf" not in tags and "gguf" not in name:
                continue
            out.append(
                {
                    "id": mid,
                    "url": f"https://huggingface.co/{mid}",
                    "downloads": m.get("downloads") or 0,
                    "tags": (m.get("tags") or [])[:8],
                }
            )
        return out

    @staticmethod
    def _ollama_hint(model_id: str, tags: list[str]) -> str | None:
        joined = " ".join(tags).lower()
        if "gguf" in joined or "ollama" in joined:
            return f"ollama pull hf.co/{model_id}"
        if model_id.lower().startswith("ollama/"):
            return f"ollama pull {model_id.split('/', 1)[-1]}"
        return None
