from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from typing import Any

from app.mcp_server import McpProtocol
from app.search_service import format_results, run_query, slim_results

A2A_PROTOCOL_VERSION = "0.2.5"
SERVER_VERSION = "1.2.0"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _message_text(message: dict[str, Any]) -> str:
    chunks: list[str] = []
    for part in message.get("parts") or []:
        if isinstance(part, dict):
            if part.get("kind") in (None, "text") and part.get("text"):
                chunks.append(str(part["text"]))
    return "\n".join(chunks).strip()


class A2AProtocol:
    """Agent2Agent server: agent card, message/send, message/stream, tasks/get and cancel."""

    def __init__(self) -> None:
        self.tasks: dict[str, dict[str, Any]] = {}
        self._cancelled: set[str] = set()

    # ---- agent card --------------------------------------------------
    def agent_card(self, base_url: str, prefs: dict[str, Any]) -> dict[str, Any]:
        base = (prefs.get("public_base_url") or base_url).rstrip("/")
        enabled = [cid for cid, on in prefs["sources"].items() if on]
        custom = [s["name"] for s in _custom_names()]
        return {
            "name": "AramaAjan",
            "description": (
                "Çok kaynaklı arama ajanı: GitHub, Hugging Face, Ollama, OpenRouter, Docker Hub, GitLab, "
                "Codeberg, npm, crates.io, Stack Overflow, arXiv, OpenAlex, Zenodo, Wikipedia, "
                "Hacker News ve özel kaynaklar."
            ),
            "url": f"{base}/a2a",
            "version": SERVER_VERSION,
            "protocolVersion": A2A_PROTOCOL_VERSION,
            "provider": {"organization": "AramaAjan", "url": base},
            "capabilities": {"streaming": True, "pushNotifications": False, "stateTransitionHistory": False},
            "defaultInputModes": ["text/plain"],
            "defaultOutputModes": ["text/plain", "application/json"],
            "skills": [
                {
                    "id": "multi-source-search",
                    "name": "Çok kaynaklı arama",
                    "description": (
                        "Serbest metin sorgusunu açık olan tüm kaynaklarda paralel arar, sonuçları "
                        "tekilleştirir ve kaynak ağırlığı + alaka puanına göre sıralar. Web arayüzündeki "
                        "ayarlar bu beceri için de geçerlidir."
                    ),
                    "tags": [
                        "search", "github", "huggingface", "arxiv", "npm", "stackoverflow", "models",
                    ],
                    "examples": [
                        "rag için küçük embedding modeli bul",
                        "türkçe lora eğitim kodu örnekleri",
                        "gguf olarak çalışan uncensored model",
                    ],
                    "inputModes": ["text/plain"],
                    "outputModes": ["text/plain", "application/json"],
                }
            ],
            "metadata": {
                "enabled_sources": enabled,
                "custom_sources": custom,
                "server_version": SERVER_VERSION,
            },
        }

    # ---- json-rpc ----------------------------------------------------
    async def handle(
        self,
        message: dict[str, Any],
        prefs: dict[str, Any],
        base_url: str,
    ) -> dict[str, Any] | None:
        method = message.get("method")
        message_id = message.get("id")
        if "id" not in message:
            return None
        params = message.get("params") or {}
        try:
            if method == "message/send":
                return self._result(message_id, await self.send(params))
            if method == "tasks/get":
                task = self.tasks.get(str(params.get("id") or ""))
                if not task:
                    return self._error(message_id, -32001, "görev bulunamadı")
                return self._result(message_id, task)
            if method == "tasks/cancel":
                task = self._cancel(str(params.get("id") or ""))
                if not task:
                    return self._error(message_id, -32001, "görev bulunamadı")
                return self._result(message_id, task)
            if method in {"agent/getCard", "agent/getAuthenticatedExtendedCard"}:
                return self._result(message_id, self.agent_card(base_url, prefs))
            return self._error(message_id, -32601, f"desteklenmeyen metot: {method}")
        except Exception as exc:
            return self._error(message_id, -32603, str(exc)[:400])

    async def send(self, params: dict[str, Any]) -> dict[str, Any]:
        message = params.get("message") or {}
        text = _message_text(message)
        if not text:
            raise ValueError("mesaj metni boş")
        task_id = str(params.get("taskId") or uuid.uuid4())
        context_id = str(params.get("contextId") or uuid.uuid4())
        self.tasks[task_id] = self._new_task(task_id, context_id, message)
        payload = await run_query(text)
        return self._finish(task_id, payload)

    async def stream(
        self,
        message: dict[str, Any],
        prefs: dict[str, Any],
        base_url: str,
    ) -> AsyncIterator[dict[str, Any]]:
        params = message.get("params") or {}
        inbound = params.get("message") or {}
        text = _message_text(inbound)
        message_id = message.get("id")
        task_id = str(params.get("taskId") or uuid.uuid4())
        context_id = str(params.get("contextId") or uuid.uuid4())
        task = self._new_task(task_id, context_id, inbound)
        self.tasks[task_id] = task

        yield self._result(message_id, task)
        if not text:
            task["status"] = {"state": "failed", "timestamp": _now(), "message": {"parts": [{"kind": "text", "text": "mesaj metni boş"}]}}
            yield self._status_event(message_id, task, final=True)
            return

        task["status"] = {"state": "working", "timestamp": _now()}
        yield self._status_event(message_id, task, final=False)

        payload = await run_query(text)
        self._finish(task_id, payload)
        if task_id in self._cancelled:
            return
        yield self._result(
            message_id,
            {
                "kind": "artifact-update",
                "taskId": task_id,
                "contextId": context_id,
                "artifact": task["artifacts"][0],
                "final": False,
            },
        )
        yield self._status_event(message_id, task, final=True)

    # ---- helpers -----------------------------------------------------
    @staticmethod
    def _new_task(task_id: str, context_id: str, inbound: dict[str, Any]) -> dict[str, Any]:
        return {
            "kind": "task",
            "id": task_id,
            "contextId": context_id,
            "status": {"state": "submitted", "timestamp": _now()},
            "artifacts": [],
            "history": [inbound] if inbound else [],
        }

    def _finish(self, task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        task = self.tasks[task_id]
        text = format_results(payload)
        results = payload.get("results") or []
        task["artifacts"] = [
            {
                "artifactId": f"{task_id}-text",
                "name": "arama-ozeti",
                "parts": [{"kind": "text", "text": text}],
            },
            {
                "artifactId": f"{task_id}-data",
                "name": "arama-sonuclari",
                "parts": [
                    {
                        "kind": "data",
                        "data": {
                            "query": (payload.get("intent") or {}).get("query") or "",
                            "count": len(results),
                            "sources": payload.get("sources") or {},
                            "deep": bool(payload.get("deep")),
                            "results": slim_results(results),
                        },
                    }
                ],
            },
        ]
        task["status"] = {"state": "completed", "timestamp": _now()}
        return task

    def _cancel(self, task_id: str) -> dict[str, Any] | None:
        task = self.tasks.get(task_id)
        if not task:
            return None
        if task["status"]["state"] in {"submitted", "working"}:
            task["status"] = {"state": "canceled", "timestamp": _now()}
            self._cancelled.add(task_id)
        return task

    def _status_event(self, message_id: Any, task: dict[str, Any], final: bool) -> dict[str, Any]:
        return self._result(
            message_id,
            {
                "kind": "status-update",
                "taskId": task["id"],
                "contextId": task["contextId"],
                "status": task["status"],
                "final": final,
            },
        )

    @staticmethod
    def _result(message_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": message_id, "result": result}

    @staticmethod
    def _error(message_id: Any, code: int, text: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": text}}


def _custom_names() -> list[dict[str, Any]]:
    from app.runtime import store

    return store.list_custom_sources()


a2a = A2AProtocol()
