from __future__ import annotations

import uuid
from typing import Any

from app.runtime import graph

SOURCE_LABELS = {
    "huggingface": "HF",
    "hf_datasets": "HF-DS",
    "hf_spaces": "HF-Space",
    "github": "GH",
    "ollama_lib": "Ollama",
    "dockerhub": "Docker",
    "zenodo": "Zenodo",
    "gitlab": "GL",
    "codeberg": "CB",
    "npm": "npm",
    "crates": "crates",
    "stackoverflow": "SO",
    "arxiv": "arXiv",
    "openalex": "OpenAlex",
    "wikipedia": "Wiki",
    "hackernews": "HN",
    "openrouter": "OR",
    "searxng": "Web",
    "openmeteo": "Hava",
    "gnews": "Haber",
    "searxng_news": "Haber",
    "fiyat": "Fiyat",
    "fiyat_web": "Fiyat-web",
    "yahoo": "Yahoo",
}


async def run_query(
    text: str,
    deep: bool | None = None,
    sources: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Run the standard search graph for one free-text query.

    This is the single entry point shared by the HTTP API, the MCP server and the
    A2A server, so every caller obeys the same stored settings.
    """
    session_id = f"api-{uuid.uuid4().hex[:10]}"
    messages = [{"role": "user", "content": text}]
    payload: dict[str, Any] = {}
    async for event in graph.run_search(
        session_id, messages, None, force=True, deep=deep, sources_override=sources
    ):
        if event["node"] == "respond" and event["status"] == "done":
            payload = event["payload"]
    return payload


def label_for(item: dict[str, Any]) -> str:
    return SOURCE_LABELS.get(str(item.get("source")), item.get("source_label") or "?")


def format_results(payload: dict[str, Any]) -> str:
    if payload.get("mode") == "clarify":
        return payload.get("question") or "Ne aradığını bir cümleyle netleştirir misin?"
    intent = payload.get("intent") or {}
    results = payload.get("results") or []
    errors = payload.get("errors") or []
    lines: list[str] = []
    summary = intent.get("summary_tr") or intent.get("query") or ""
    if summary:
        lines.append(f"Anladığım istek: {summary}")
    lines.append(f"Sorgu: {intent.get('query') or '—'}")
    if errors:
        lines.append("Uyarılar: " + " ; ".join(errors))
    if not results:
        lines.append("Sonuç bulunamadı. Sorguyu daha spesifik dener misin?")
        return "\n".join(lines)
    answer = payload.get("answer") or {}
    if isinstance(answer, dict) and answer.get("text"):
        lines.append("")
        lines.append("Cevap: " + str(answer["text"]).strip())
        lines.append("")
    lines.append(f"{len(results)} sonuç:")
    for index, item in enumerate(results[:12], 1):
        extra = ""
        if item.get("stars"):
            extra = f" ★{item['stars']}"
        elif item.get("downloads"):
            extra = f" ↓{item['downloads']}"
        lines.append(f"[{index}] [{label_for(item)}] {item.get('title')}{extra}\n   {item.get('url')}")
        snippet = " ".join(str(item.get("summary") or "").split())
        if snippet:
            lines.append(f"   {snippet[:240]}")
        if item.get("ollama_hint"):
            lines.append(f"   Ollama: {item['ollama_hint']}")
    lines.append("Kartlardan linki kopyalayabilir, inceleyebilir veya boyutu uygunsa indirebilirsin.")
    return "\n".join(lines)


def slim_results(results: list[dict[str, Any]], limit: int = 20) -> list[dict[str, Any]]:
    keys = (
        "source",
        "source_label",
        "kind",
        "title",
        "url",
        "summary",
        "stars",
        "downloads",
        "likes",
        "language",
        "published",
        "version",
        "ollama_hint",
        "score",
    )
    return [{k: item.get(k) for k in keys if item.get(k) is not None} for item in results[:limit]]
