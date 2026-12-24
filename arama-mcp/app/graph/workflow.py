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

        merged = self._rank(collected, query, prefs["total_results"], intent)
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
        return info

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
                if float(item.get("stars") or item.get("downloads") or 0) > float(
                    existing.get("stars") or existing.get("downloads") or 0
                ):
                    unique[key] = {**existing, **item}
                continue
            unique[key] = item

        scored: list[dict[str, Any]] = []
        for item in unique.values():
            source = str(item.get("source") or "")
            weight = WEIGHTS.get(source.split(":")[0], 0.90)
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
                    "score": round(weight + pop * 0.9 + relevance * 1.6 + task_bonus, 3),
                    "match": round(relevance, 2),
                }
            )
        scored.sort(key=lambda x: -float(x.get("score") or 0))
        # guarana: her kaynaktan en az bir sonuç üst sıralarda görünsün
        top: list[dict[str, Any]] = []
        seen_sources: set[str] = set()
        leftovers: list[dict[str, Any]] = []
        for item in scored:
            src = str(item.get("source") or "")
            if src in seen_sources:
                leftovers.append(item)
                continue
            seen_sources.add(src)
            top.append(item)
        return (top + leftovers)[:total]

    @staticmethod
    def _event(node: str, status: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {"node": node, "status": status, "payload": payload}
