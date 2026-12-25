from __future__ import annotations

import asyncio
import math
import re
import time
from collections.abc import AsyncIterator
from typing import Any

from app.agents.arena import ArenaAgent
from app.agents.channels import (
    CHANNELS,
    WEIGHTS,
    ChannelRegistry,
    SearchQuery,
    channel_defaults,
)
from app.agents.custom import CustomSourceRunner
from app.agents.download import DownloadAgent
from app.agents.gguf import GGUFAgent
from app.agents.huggingface import HuggingFaceAgent
from app.agents.inspect import InspectAgent
from app.agents.intent import IntentAgent
from app.agents.training_pack import TrainingPackAgent
from app.agents.memory import MemoryAgent, provider_of
from app.llm.router import LLMRouter
from app.preferences import normalize
from app.store.db import Store


class SearchGraph:
    """Parallel search graph:

    ingest → intent → (clarify | fan-out over every enabled source)
                       ├─ github / huggingface / hf_datasets / hf_spaces
                       ├─ ollama_lib / dockerhub / openrouter
                       ├─ gitlab / codeberg / npm / crates / stackoverflow
                       ├─ arxiv / openalex / zenodo / wikipedia / hackernews
                       └─ custom sources (user defined)
                     → merge_rank → persist → respond
    Side branches: download | gguf_resolve → gguf_pull
    Memory: memory_recall (read) / memory_write (write), lane-isolated
    """

    NODES = (
        "ingest",
        "intent",
        "clarify",
        "merge_rank",
        "persist",
        "respond",
        "download",
        "gguf_resolve",
        "gguf_pull",
        "memory_recall",
        "memory_write",
        "pack_sources",
        "pack_summarize",
    ) + tuple(c.id for c in CHANNELS)

    def __init__(self, store: Store, router: LLMRouter) -> None:
        self.store = store
        self.router = router
        self.intent = IntentAgent(router)
        self.hf = HuggingFaceAgent()
        self.downloader = DownloadAgent()
        self.gguf = GGUFAgent(self.hf, router.ollama)
        self.memory = MemoryAgent(store)
        self.channels = ChannelRegistry()
        self.custom = CustomSourceRunner()
        self.inspector = InspectAgent()
        self.arena = ArenaAgent(router, store)
        self.packer = TrainingPackAgent(router, self.inspector)

    def preferences(self) -> dict[str, Any]:
        return normalize(self.store.get_settings(), channel_defaults())

    async def run_search(
        self,
        session_id: str,
        messages: list[dict[str, str]],
        model_ref: str | None,
        force: bool = True,
        deep: bool | None = None,
        sources_override: dict[str, bool] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        t0 = time.time()
        prefs = self.preferences()
        deep = prefs["deep_search"] if deep is None else bool(deep)

        yield self._event("ingest", "start", {"message_count": len(messages)})
        self.store.add_trace(session_id, "ingest", "ok", {"n": len(messages)})

        yield self._event("intent", "start", {})
        intent = await self.intent.extract(
            messages,
            model_ref=model_ref,
            force=force,
            timeout=float(prefs["intent_timeout_seconds"]),
        )
        yield self._event("intent", "ok", intent)
        self.store.add_trace(session_id, "intent", "ok", intent)

        if not intent.get("ready") or not (intent.get("query") or "").strip():
            yield self._event(
                "clarify",
                "need_input",
                {
                    "question": intent.get("clarifying_question"),
                    "summary_tr": intent.get("summary_tr"),
                },
            )
            yield self._event("respond", "done", {"mode": "clarify", "intent": intent, "elapsed": time.time() - t0})
            return

        query = intent.get("query") or ""
        per_source = prefs["results_per_source"]
        limit = min(25, per_source * (2 if deep else 1))
        q = SearchQuery(
            query=query,
            github_query=intent.get("github_query") or query,
            hf_query=intent.get("hf_query") or query,
            language=intent.get("language") or "",
            task=intent.get("task") or "",
            limit=limit,
            min_stars=prefs["min_stars"],
            deep=deep,
            original=next(
                (str(mm.get("content") or "") for mm in reversed(messages) if mm.get("role") == "user"),
                query,
            ).strip()[:300],
        )

        enabled_map = dict(prefs["sources"])
        if sources_override:
            enabled_map.update({k: bool(v) for k, v in sources_override.items() if k in enabled_map})
        tasks: dict[asyncio.Task[Any], str] = {}
        for channel in self.channels.enabled(enabled_map):
            tasks[asyncio.create_task(self.channels.search_one(channel.id, q))] = channel.id
        for source in self.store.list_custom_sources():
            if not source.get("enabled"):
                continue
            src_limit = min(int(source.get("limit") or 5), limit)
            tasks[asyncio.create_task(self.custom.search(source, query, src_limit))] = (
                f"custom:{source['id']}"
            )

        for node in tasks.values():
            yield self._event(node, "start", {"query": query})

        collected: list[dict[str, Any]] = []
        errors: list[str] = []
        per_source_counts: dict[str, int] = {}
        pending = set(tasks)
        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                node = tasks[task]
                try:
                    items = task.result() or []
                except Exception as exc:
                    errors.append(f"{node}: {str(exc)[:140]}")
                    yield self._event(node, "error", {"error": str(exc)[:220]})
                    self.store.add_trace(session_id, node, "error", {"error": str(exc)[:220]})
                    continue
                per_source_counts[node] = len(items)
                collected.extend(items)
                yield self._event(node, "ok", {"count": len(items)})
                self.store.add_trace(session_id, node, "ok", {"count": len(items)})

        if prefs["hide_gated"]:
            collected = [i for i in collected if not i.get("gated")]
        if prefs["min_stars"] > 0:
            floor = prefs["min_stars"]
            collected = [
                i
                for i in collected
                if not i.get("stars")
                or float(i.get("stars") or 0) >= floor
                or i.get("kind") not in {"repo", "package"}
            ]

        merged = self._rank(collected, query, prefs["total_results"], {**(intent or {}), "original": q.original})
        rerank_info = await self._semantic_rerank(merged, q.original or query)
        merged = self._pin_fresh(merged, q.original or query)
        # SIM-47: prompt enjeksiyon korumasi - dis web icerigi modele ve cagirana gitmeden temizlenir
        from app.sanitize import sanitize_items

        merged, sanitize_stats = sanitize_items(merged)
        try:
            from app.fresh import classify as _cls, diversify_by_domain

            if _cls(q.original or query) == "fiyat":
                # tek site ust sonuclari doldurmasin; yapisal taze kaynaklar (Yahoo/ECB/CoinGecko) basta kalir
                n_struct = 0
                for m in merged:
                    if m.get("fresh") and m.get("source") in {"yahoo", "fiyat"}:
                        n_struct += 1
                    else:
                        break
                merged = diversify_by_domain(merged, per_domain=1, keep_first=n_struct)
        except Exception:
            pass
        answer = None
        if prefs.get("answer_enabled", True) and merged:
            from app.answer import synthesize

            answer = await synthesize(q.original or query, merged)
        yield self._event("merge_rank", "ok", {
            "count": len(merged),
            "raw": len(collected),
            "sources": per_source_counts,
        })

        tags = ",".join((intent.get("hf_query") or query).split()[:4])
        title = (intent.get("summary_tr") or query)[:48]
        self.store.set_session_meta(session_id, title=title or None, tags=tags)

        search_id = self.store.save_search(session_id, query, intent, merged)
        yield self._event("persist", "ok", {"search_id": search_id})

        yield self._event(
            "respond",
            "done",
            {
                "mode": "results",
                "search_id": search_id,
                "intent": intent,
                "results": merged,
                "errors": errors,
                "sources": per_source_counts,
                "answer": answer,
                "rerank": rerank_info,
                "sanitize": sanitize_stats,
                "deep": deep,
                "elapsed": round(time.time() - t0, 3),
            },
        )

    async def run_gguf(
        self,
        session_id: str,
        item: dict[str, Any],
        prefer: str = "",
        pull: bool = False,
    ) -> AsyncIterator[dict[str, Any]]:
        yield self._event("gguf_resolve", "start", {"id": item.get("id")})
        try:
            resolved = await self.gguf.resolve(item, prefer=prefer)
        except Exception as exc:
            self.store.add_trace(session_id, "gguf_resolve", "error", {"error": str(exc)})
            yield self._event("gguf_resolve", "error", {"error": str(exc)})
            return
        status = "ok" if resolved.get("ok") else "skipped"
        self.store.add_trace(session_id, "gguf_resolve", status, resolved)
        yield self._event("gguf_resolve", status, resolved)
        if not resolved.get("ok") or not pull:
            yield self._event("respond", "done", {"mode": "gguf", "resolved": resolved})
            return
        job_id = f"gguf-{int(time.time())}-{resolved.get('quant') or 'latest'}"
        self.store.upsert_job(job_id, "gguf_pull", "running", resolved)
        yield self._event("gguf_pull", "start", {"job_id": job_id, "ollama_ref": resolved.get("ollama_ref")})
        log: list[str] = []
        final_status = "ok"
        async for ev in self.gguf.pull(resolved):
            if ev.get("type") == "progress":
                line = f"{ev.get('status') or ''} {ev.get('percent') or ''}%"
                log.append(line)
                yield self._event("gguf_pull", "progress", ev)
            elif ev.get("type") == "error":
                final_status = "error"
                log.append(ev.get("text") or "hata")
                yield self._event("gguf_pull", "error", ev)
            elif ev.get("type") == "done":
                yield self._event("gguf_pull", "ok", ev)
        self.store.upsert_job(job_id, "gguf_pull", final_status, resolved, "\n".join(log[-40:]))
        yield self._event(
            "respond",
            "done",
            {"mode": "gguf", "resolved": resolved, "job_id": job_id, "pull_status": final_status},
        )

    async def build_pack(
        self,
        session_id: str,
        item: dict[str, Any],
        model_ref: str | None = None,
        summarize: bool = True,
        confirm_weights: bool = False,
    ) -> dict[str, Any]:
        self.store.add_trace(session_id, "pack_sources", "start", {"id": item.get("id")})
        result = await self.packer.build(
            item,
            model_ref=model_ref,
            summarize=summarize,
            confirm_weights=confirm_weights,
        )
        self.store.add_trace(session_id, "pack_summarize", "ok" if result.get("summary") else "skipped", result)
        return result

    async def inspect_item(self, session_id: str, item: dict[str, Any]) -> dict[str, Any]:
        self.store.add_trace(session_id, "inspect", "start", {"id": item.get("id")})
        info = await self.inspector.inspect(item)
        self.store.add_trace(session_id, "inspect", "ok", {"title": info.get("title")})
        from app.sanitize import sanitize_item

        return sanitize_item(info) if isinstance(info, dict) else info

    async def run_arena(self, session_id: str, prompt: str, models: list[str]) -> list[dict[str, Any]]:
        self.store.add_trace(session_id, "arena", "start", {"n": len(models)})
        rows = await self.arena.run(session_id, prompt, models)
        self.store.add_trace(session_id, "arena", "ok", {"n": len(rows)})
        return rows

    def recall_memory(self, session_id: str, model_ref: str | None, query: str) -> dict[str, Any]:
        provider = provider_of(model_ref)
        recalled = self.memory.recall(session_id, provider, query)
        self.store.add_trace(session_id, "memory_recall", "ok", {"provider": provider, "n": len(recalled.get("similar") or [])})
        return recalled

    def write_memory(self, session_id: str, model_ref: str | None, user_text: str, assistant_text: str) -> None:
        provider = provider_of(model_ref)
        self.memory.write_turn(session_id, provider, user_text, assistant_text)
        self.store.add_trace(session_id, "memory_write", "ok", {"provider": provider})

    async def download(self, session_id: str, item: dict[str, Any], confirm_large: bool = False) -> dict[str, Any]:
        self.store.add_trace(session_id, "download", "start", {"id": item.get("id")})
        result = await self.downloader.fetch(item, confirm_large=confirm_large)
        status = "ok" if result.get("ok") else "skipped" if result.get("skipped") else "error"
        self.store.add_trace(session_id, "download", status, result)
        return result

    @staticmethod
    def _rank(
        items: list[dict[str, Any]],
        query: str,
        total: int,
        intent: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        tokens = [t for t in re.split(r"\W+", (query or "").lower()) if len(t) > 2]
        task = (intent or {}).get("task") or ""

        unique: dict[str, dict[str, Any]] = {}
        for item in items:
            url = (item.get("url") or "").strip().lower().rstrip("/")
            key = url or f"{item.get('source')}:{item.get('id')}"
            if key in unique:
                existing = unique[key]
                if item.get("fresh") and not existing.get("fresh"):
                    # Ayni adres: taze veri kaynagi (or. CoinGecko API) eski web ozetini gecersiz kilar.
                    unique[key] = {**existing, **item}
                    continue
                if existing.get("fresh") and not item.get("fresh"):
                    continue
                if float(item.get("stars") or item.get("downloads") or 0) > float(
                    existing.get("stars") or existing.get("downloads") or 0
                ):
                    unique[key] = {**existing, **item}
                continue
            unique[key] = item

        # Genel (teknik olmayan) sorgularda web sonuclari one cikar, teknik kaynaklar geri cekilir.
        original = str((intent or {}).get("original") or query or "")
        general = SearchGraph._is_general(original, intent)
        try:
            from app.fresh import classify as _fresh_classify

            fresh_kind = _fresh_classify(original) or _fresh_classify(query)
        except Exception:
            fresh_kind = None
        scored: list[dict[str, Any]] = []
        for item in unique.values():
            source = str(item.get("source") or "")
            weight = WEIGHTS.get(source.split(":")[0], 0.90)
            web_bonus = 0.0
            if item.get("fresh") and fresh_kind and item.get("fresh_kind", fresh_kind) == fresh_kind:
                # Taze kaynak (Open-Meteo / haber / fiyat) ilgili sorguda one cikar.
                web_bonus = 1.6 if source in {"openmeteo", "fiyat", "yahoo"} else 1.1
            elif general:
                if source == "searxng":
                    web_bonus = 0.9 - 0.03 * float(item.get("web_rank") or 0)
                elif source not in {"wikipedia"}:
                    weight -= 0.35
            popularity = float(
                item.get("stars") or item.get("downloads") or item.get("likes") or item.get("score") or 0
            )
            pop = math.log10(1 + max(popularity, 0.0)) / 5.0
            blob = f"{item.get('title') or ''} {item.get('summary') or ''} {item.get('id') or ''}".lower()
            hits = sum(1 for token in tokens if re.search(rf"\b{re.escape(token)}", blob))
            relevance = min(1.0, hits / max(1, len(tokens)))
            task_bonus = 0.25 if task and task in blob else 0.0
            scored.append(
                {
                    **item,
                    "score": round(weight + pop * 0.9 + relevance * 1.6 + task_bonus + web_bonus, 3),
                    "match": round(relevance, 2),
                }
            )
        scored.sort(key=lambda x: -float(x.get("score") or 0))
        # Sınırlı çeşitlilik: puan sırası korunur; ilk 10 sonuçta aynı kaynaktan
        # en fazla 4 sonuç olur (eskiden her kaynaktan bir sonuç en üste alınıyordu).
        head_size, per_source_cap = 10, 4
        head: list[dict[str, Any]] = []
        deferred: list[dict[str, Any]] = []
        counts: dict[str, int] = {}
        for item in scored:
            src = str(item.get("source") or "")
            if len(head) < head_size and counts.get(src, 0) < per_source_cap:
                counts[src] = counts.get(src, 0) + 1
                head.append(item)
            else:
                deferred.append(item)
        return (head + deferred)[:total]

    _GENERAL_HINTS = re.compile(
        r"\b(hava|durumu|weather|haber|haberleri|news|fiyat|fiyatı|price|tarif|tarifi|recipe|"
        r"nedir|nasıl|nasil|kimdir|nerede|kaç|saat|maç|skor|sonuçları|sonuclari|bugün|bugun|"
        r"yarın|dolar|euro|borsa|film|dizi|otel|uçak|ucak|bilet|eczane|nöbetçi)\b",
        re.I,
    )
    _TECH_HINTS = re.compile(
        r"\b(model|models|modeli|gguf|lora|repo|github|huggingface|python|rust|npm|crate|"
        r"docker|ollama|dataset|kod|code|library|kütüphane|api|mcp|llm|embedding|rag|"
        r"fine-?tune|training|eğitim|agent|ajan)\b",
        re.I,
    )

    @staticmethod
    def _is_general(original: str, intent: dict[str, Any] | None) -> bool:
        text = original or ""
        if SearchGraph._TECH_HINTS.search(text):
            return False
        return bool(SearchGraph._GENERAL_HINTS.search(text))

    @staticmethod
    def _pin_fresh(merged: list[dict[str, Any]], original: str) -> list[dict[str, Any]]:
        """Hava/fiyat/haber sorgusunda taze kaynaklari one alir (yeniden siralamadan sonra).
        Hava: Open-Meteo ilk sirada. Fiyat: CoinGecko/ECB ilk sirada. Haber: taze haberler
        ilk 6 icinde en az 4 tane olacak sekilde one alinir."""
        try:
            from app.fresh import classify
        except Exception:
            return merged
        kind = classify(original)
        if not kind or not merged:
            return merged
        fresh_items = [m for m in merged if m.get("fresh")]
        if not fresh_items:
            return merged
        rest = [m for m in merged if not m.get("fresh")]
        if kind in {"hava", "fiyat"}:
            primary = [m for m in fresh_items if m.get("source") in {"openmeteo", "fiyat", "yahoo"}]
            secondary = [m for m in fresh_items if m.get("source") not in {"openmeteo", "fiyat", "yahoo"}]
            if kind == "fiyat":
                # Yahoo canli veri en uste, ardindan ECB/CoinGecko
                primary = [m for m in primary if m.get("source") == "yahoo"] + \
                          [m for m in primary if m.get("source") != "yahoo"]
            return primary + secondary + rest
        head = fresh_items[:4]
        return head + rest[:2] + fresh_items[4:] + rest[2:]

    @staticmethod
    async def _semantic_rerank(merged: list[dict[str, Any]], query: str) -> str:
        """İlk sonuçları bge-m3 (Ollama) ile yeniden sıralar; yavaşsa/hata olursa dokunmaz."""
        import os

        import httpx

        if os.environ.get("ARAMA_SEMANTIC_RERANK", "1") == "0" or len(merged) < 2 or not query:
            return "lexical"
        n = min(len(merged), 24)
        # Sicakken ~0.1 sn; soguk yuklemede ~3 sn. Butce soguk yuklemeyi de kapsar.
        budget = float(os.environ.get("ARAMA_RERANK_TIMEOUT", "6"))
        docs = [
            f"{it.get('title') or ''}. {str(it.get('summary') or '')[:300]}"
            for it in merged[:n]
        ]
        base = os.environ.get("ARAMA_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=budget) as client:
                resp = await client.post(
                    f"{base}/api/embed",
                    json={"model": "bge-m3", "input": [query] + docs, "keep_alive": "10m"},
                )
                resp.raise_for_status()
                vecs = resp.json().get("embeddings") or []
        except Exception:
            return "lexical"
        if len(vecs) != n + 1:
            return "lexical"

        def cos(a: list[float], b: list[float]) -> float:
            dot = sum(x * y for x, y in zip(a, b))
            na = math.sqrt(sum(x * x for x in a)) or 1.0
            nb = math.sqrt(sum(y * y for y in b)) or 1.0
            return dot / (na * nb)

        qv = vecs[0]
        rescored = []
        for idx, item in enumerate(merged[:n]):
            sim = cos(qv, vecs[idx + 1])
            base_score = float(item.get("score") or 0)
            rescored.append(({**item, "semantic": round(sim, 3),
                              "score": round(base_score * 0.45 + sim * 3.0 + (n - idx) / n * 0.3, 3)}, idx))
        rescored.sort(key=lambda t: (-float(t[0]["score"]), t[1]))
        reordered = [it for it, _ in rescored]
        # Ayni sinirli cesitlilik kurali yeniden uygulanan siralamada da gecerli olsun.
        head: list[dict[str, Any]] = []
        deferred: list[dict[str, Any]] = []
        counts: dict[str, int] = {}
        for item in reordered:
            src = str(item.get("source") or "")
            if len(head) < 10 and counts.get(src, 0) < 4:
                counts[src] = counts.get(src, 0) + 1
                head.append(item)
            else:
                deferred.append(item)
        merged[:n] = head + deferred
        return "bge-m3"

    @staticmethod
    def _event(node: str, status: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"node": node, "status": status, "payload": payload}
