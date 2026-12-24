from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.a2a_server import A2A_PROTOCOL_VERSION, a2a
from app.agents.channels import channel_catalog, channel_defaults
from app.agents.custom import CustomSourceRunner
from app.agents.memory import provider_of
from app.config import settings
from app.mcp_server import TOOL_NAMES, connection_info, mcp
from app.preferences import LIMITS, normalize
from app.runtime import graph, router, store
from app.search_service import format_results as _format_results

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(title="AramaAjan", version="1.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$",
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)
app.mount("/assets", StaticFiles(directory=STATIC), name="assets")


class ChatIn(BaseModel):
    session_id: str | None = None
    message: str
    model: str | None = None
    thinking: bool = False
    search_now: bool = False
    deep: bool | None = None


class SearchIn(BaseModel):
    session_id: str
    model: str | None = None
    force: bool = True
    deep: bool | None = None


class DownloadIn(BaseModel):
    session_id: str
    item: dict[str, Any]
    confirm_large: bool = False


class RateIn(BaseModel):
    search_id: str
    score: int = Field(ge=1, le=5)
    note: str = ""


class GGUFIn(BaseModel):
    session_id: str
    item: dict[str, Any]
    prefer: str = "Q4_K_M"
    pull: bool = True


class InspectIn(BaseModel):
    session_id: str
    item: dict[str, Any]


class ArenaIn(BaseModel):
    session_id: str
    prompt: str
    models: list[str] = Field(default_factory=list)


class PackIn(BaseModel):
    session_id: str
    item: dict[str, Any]
    model: str | None = None
    summarize: bool = True
    confirm_weights: bool = False


class OllamaPullIn(BaseModel):
    name: str


class CustomSourceIn(BaseModel):
    id: str | None = None
    name: str = ""
    driver: str = "json"
    url_template: str = ""
    items_path: str = ""
    title_path: str = ""
    url_path: str = ""
    summary_path: str = ""
    limit: int = 5
    enabled: bool = True


class CustomTestIn(CustomSourceIn):
    query: str = "llama"


class SettingsIn(BaseModel):
    results_per_source: int | None = None
    total_results: int | None = None
    min_stars: int | None = None
    deep_search: bool | None = None
    auto_search: bool | None = None
    hide_gated: bool | None = None
    max_auto_download_mb: int | None = None
    intent_timeout_seconds: int | None = None
    sources: dict[str, bool] | None = None
    mcp_enabled: bool | None = None
    a2a_enabled: bool | None = None
    public_base_url: str | None = None
    mcp_auth_token: str | None = None


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
async def health() -> dict[str, Any]:
    ollama = await router.ollama.health()
    return {
        "ok": True,
        "deepseek": {
            "configured": router.deepseek.available(),
            "model": settings.deepseek_model,
            "base_url": settings.deepseek_base_url,
        },
        "ollama": ollama,
        "github_token": bool(settings.github_token),
        "hf_token": bool(settings.hf_token),
        "max_auto_download_bytes": settings.max_auto_download_bytes,
        "graph_nodes": list(graph.NODES),
        "vram_gb": settings.vram_gb,
        "vram_vision_min_gb": settings.vram_vision_min_gb,
        "vision_door": settings.vram_gb >= settings.vram_vision_min_gb and bool(settings.vision_model),
        "training_dir": str(settings.training_dir),
        "channels": channel_catalog(),
        "protocols": _protocol_status(),
        "settings": graph.preferences(),
        "custom_sources": len(store.list_custom_sources()),
        "memory": graph.memory.stats(),
    }


@app.get("/api/models")
async def models() -> dict[str, Any]:
    catalog = await router.catalog()
    return {"models": catalog, "ollama": await router.ollama.health()}


@app.post("/api/ollama/pull")
async def ollama_pull(body: OllamaPullIn) -> StreamingResponse:
    name = (body.name or "").strip()
    if not name:
        raise HTTPException(400, "model adı boş")

    async def event_stream():
        async for ev in router.ollama.pull(name):
            yield _sse(ev)
        yield _sse({"type": "catalog", "models": await router.catalog()})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/api/sessions")
async def create_session() -> dict[str, str]:
    return {"session_id": store.new_session()}


@app.get("/api/sessions")
async def list_sessions() -> dict[str, Any]:
    return {"sessions": store.list_sessions()}


@app.get("/api/sessions/{session_id}/messages")
async def get_messages(session_id: str) -> dict[str, Any]:
    return {"messages": store.session_messages(session_id)}


@app.post("/api/chat")
async def chat(body: ChatIn) -> StreamingResponse:
    session_id = body.session_id or store.new_session()
    lane = provider_of(body.model)
    store.add_message(session_id, "user", body.message, body.model or "", provider=lane)

    recalled = graph.recall_memory(session_id, body.model, body.message)
    history = store.session_messages(session_id, provider=lane)
    messages = [{"role": m["role"], "content": m["content"]} for m in history if m.get("role") in {"user", "assistant"}]
    messages = _with_system(messages, memory_prompt=recalled.get("prompt") or "")

    async def event_stream():
        yield _sse({"type": "session", "session_id": session_id})
        yield _sse({"type": "graph", "node": "memory_recall", "status": "ok", "payload": {
            "provider": recalled.get("provider"),
            "same": len(recalled.get("same_session") or []),
            "similar": len(recalled.get("similar") or []),
        }})
        prefs = graph.preferences()
        intent_preview = await graph.intent.extract(
            messages[1:],
            body.model,
            force=body.search_now,
            timeout=float(prefs["intent_timeout_seconds"]),
        )
        auto_search = body.search_now or (prefs["auto_search"] and bool(intent_preview.get("ready")))
        if auto_search:
            yield _sse({"type": "graph", "node": "intent", "status": "ok", "payload": intent_preview})
            async for ev in graph.run_search(session_id, messages[1:], body.model, force=True, deep=body.deep):
                yield _sse({"type": "graph", **ev})
                if ev["node"] == "respond" and ev["status"] == "done":
                    payload = ev["payload"]
                    if payload.get("mode") == "results":
                        text = _format_results(payload)
                    else:
                        text = payload.get("question") or payload.get("intent", {}).get("clarifying_question") or "Biraz daha netleştirir misin?"
                    store.add_message(session_id, "assistant", text, body.model or "", provider=lane)
                    graph.write_memory(session_id, body.model, body.message, text)
                    yield _sse({"type": "final", "text": text, "payload": payload, "memory": recalled})
            return

        collected: list[str] = []
        async for ev in router.stream(body.model, messages, thinking=body.thinking):
            if ev.get("type") == "token":
                collected.append(ev["text"])
            yield _sse(ev)
        text = "".join(collected).strip()
        if text:
            store.add_message(session_id, "assistant", text, body.model or "", provider=lane)
            graph.write_memory(session_id, body.model, body.message, text)
        yield _sse({"type": "final", "text": text, "memory": recalled})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/api/search")
async def search(body: SearchIn) -> StreamingResponse:
    history = store.session_messages(body.session_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in history]

    async def event_stream():
        final_payload = None
        async for ev in graph.run_search(body.session_id, messages, body.model, force=body.force, deep=body.deep):
            yield _sse({"type": "graph", **ev})
            if ev["node"] == "respond" and ev["status"] == "done":
                final_payload = ev["payload"]
        if final_payload:
            if final_payload.get("mode") == "results":
                text = _format_results(final_payload)
            else:
                text = (
                    (final_payload.get("payload") or {}).get("question")
                    if False
                    else (final_payload.get("question") or "Niyet henüz net değil.")
                )
                # clarify payload is nested in the clarify event; respond.done has question only if we put it
                text = _format_results(final_payload) if final_payload.get("results") else (
                    final_payload.get("intent", {}).get("clarifying_question")
                    or "Aramadan önce isteği biraz daha netleştir."
                )
            store.add_message(body.session_id, "assistant", text, body.model or "")
            yield _sse({"type": "final", "text": text, "payload": final_payload})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/api/download")
async def download(body: DownloadIn) -> dict[str, Any]:
    result = await graph.download(body.session_id, body.item, confirm_large=body.confirm_large)
    return result


@app.post("/api/gguf")
async def gguf_pull(body: GGUFIn) -> StreamingResponse:
    async def event_stream():
        async for ev in graph.run_gguf(body.session_id, body.item, prefer=body.prefer, pull=body.pull):
            yield _sse({"type": "graph", **ev})
            if ev["node"] == "respond" and ev["status"] == "done":
                resolved = (ev.get("payload") or {}).get("resolved") or {}
                if resolved.get("ok") and ev["payload"].get("pull_status") == "ok":
                    text = (
                        f"GGUF Ollama'ya alındı: {resolved.get('ollama_ref')}\n"
                        f"Komut: {resolved.get('ollama_cmd')}"
                    )
                elif resolved.get("ok"):
                    text = (
                        f"GGUF bulundu: {resolved.get('gguf_repo')} ({resolved.get('quant')})\n"
                        f"{resolved.get('ollama_cmd')}\n"
                        f"{resolved.get('url')}"
                    )
                else:
                    text = resolved.get("message") or resolved.get("error") or "GGUF bulunamadı."
                store.add_message(body.session_id, "assistant", text, provider="ollama")
                yield _sse({"type": "final", "text": text, "payload": ev["payload"]})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/api/memory")
async def memory_stats() -> dict[str, Any]:
    return graph.memory.stats()


@app.get("/api/memory/{session_id}")
async def memory_preview(session_id: str, model: str = "deepseek:deepseek-v4-flash", q: str = "") -> dict[str, Any]:
    return graph.recall_memory(session_id, model, q or "genel bağlam")


@app.post("/api/rate")
async def rate(body: RateIn) -> dict[str, str]:
    store.rate_search(body.search_id, body.score, body.note)
    return {"status": "ok"}


@app.get("/api/eval")
async def eval_hook() -> dict[str, Any]:
    ratings = store.recent_ratings()
    if not ratings:
        return {"count": 0, "avg": None, "hint": "Henüz değerlendirme yok."}
    avg = sum(r["score"] for r in ratings) / len(ratings)
    return {"count": len(ratings), "avg": round(avg, 2), "recent": ratings[:8]}


@app.post("/api/inspect")
async def inspect(body: InspectIn) -> dict[str, Any]:
    return await graph.inspect_item(body.session_id, body.item)


@app.post("/api/pack")
async def pack(body: PackIn) -> dict[str, Any]:
    return await graph.build_pack(
        body.session_id,
        body.item,
        model_ref=body.model,
        summarize=body.summarize,
        confirm_weights=body.confirm_weights,
    )


@app.get("/api/packs")
async def packs() -> dict[str, Any]:
    return {"items": graph.packer.list_packs()}


@app.post("/api/arena")
async def arena(body: ArenaIn) -> dict[str, Any]:
    models = body.models or [m["id"] for m in await router.catalog() if m.get("ready")][:3]
    rows = await graph.run_arena(body.session_id, body.prompt, models)
    return {"ok": True, "sequential": True, "vram_gb": settings.vram_gb, "results": rows}


@app.get("/api/comparisons")
async def comparisons() -> dict[str, Any]:
    return {"items": store.list_comparisons()}


@app.get("/api/hardware")
async def hardware() -> dict[str, Any]:
    from app.agents.hardware import recommend_quant

    return recommend_quant({})


@app.get("/api/settings")
async def get_settings() -> dict[str, Any]:
    return {
        "settings": graph.preferences(),
        "channels": channel_catalog(),
        "custom_sources": store.list_custom_sources(),
        "limits": {key: list(bounds) for key, bounds in LIMITS.items()},
    }


@app.put("/api/settings")
async def put_settings(body: SettingsIn, request: Request) -> dict[str, Any]:
    _require_settings_token(request)
    current = graph.preferences()
    patch = {k: v for k, v in body.model_dump().items() if v is not None}
    if "sources" in patch:
        patch["sources"] = {**current["sources"], **patch["sources"]}
    clean = normalize({**current, **patch}, channel_defaults())
    store.save_settings(clean)
    return {"ok": True, "settings": clean}


@app.post("/api/settings/reset")
async def reset_settings(request: Request) -> dict[str, Any]:
    _require_settings_token(request)
    from app.preferences import defaults_for

    defaults = normalize(defaults_for(channel_catalog()), channel_defaults())
    store.save_settings(defaults)
    return {"ok": True, "settings": defaults}


async def _check_custom_url(template: str) -> None:
    from app.agents.custom import CustomSourceRunner
    from app.ssrf import SSRFBlocked, check_url

    try:
        await check_url(CustomSourceRunner._build_url(template, "test", 1))
    except SSRFBlocked as exc:
        raise HTTPException(400, f"iç ağ adresi özel kaynak olarak eklenemez: {exc}") from exc


def _require_settings_token(request: Request) -> None:
    """mcp_auth_token tanımlıysa ayar/özel kaynak değiştiren HTTP uçları token ister."""
    token = (graph.preferences().get("mcp_auth_token") or "").strip()
    if token and not mcp.authorization_ok(graph.preferences(), request.headers.get("authorization")):
        raise HTTPException(401, "yetkisiz istek", headers={"WWW-Authenticate": "Bearer"})


def _clean_source(body: CustomSourceIn) -> dict[str, Any]:
    driver = (body.driver or "json").lower()
    if driver not in {"json", "rss", "html"}:
        raise HTTPException(400, "driver json, rss veya html olmalı")
    name = (body.name or "").strip()
    url_template = (body.url_template or "").strip()
    if not name:
        raise HTTPException(400, "kaynak adı boş olamaz")
    if "{query}" not in url_template and "{q}" not in url_template:
        raise HTTPException(400, "URL şablonunda {query} yer tutucusu olmalı")
    if not url_template.lower().startswith(("http://", "https://")):
        raise HTTPException(400, "URL http(s) ile başlamalı")
    return {
        "id": (body.id or "").strip(),
        "name": name[:80],
        "driver": driver,
        "url_template": url_template,
        "items_path": (body.items_path or "").strip(),
        "title_path": (body.title_path or "").strip(),
        "url_path": (body.url_path or "").strip(),
        "summary_path": (body.summary_path or "").strip(),
        "limit": max(1, min(25, int(body.limit or 5))),
        "enabled": bool(body.enabled),
    }


@app.post("/api/sources/custom")
async def create_custom_source(body: CustomSourceIn, request: Request) -> dict[str, Any]:
    _require_settings_token(request)
    payload = _clean_source(body)
    await _check_custom_url(payload["url_template"])
    saved = store.upsert_custom_source(payload)
    return {"ok": True, "source": saved, "custom_sources": store.list_custom_sources()}


@app.put("/api/sources/custom/{source_id}")
async def update_custom_source(source_id: str, body: CustomSourceIn, request: Request) -> dict[str, Any]:
    _require_settings_token(request)
    if not store.get_custom_source(source_id):
        raise HTTPException(404, "kaynak bulunamadı")
    payload = _clean_source(body)
    await _check_custom_url(payload["url_template"])
    payload["id"] = source_id
    saved = store.upsert_custom_source(payload)
    return {"ok": True, "source": saved, "custom_sources": store.list_custom_sources()}


@app.delete("/api/sources/custom/{source_id}")
async def delete_custom_source(source_id: str, request: Request) -> dict[str, Any]:
    _require_settings_token(request)
    removed = store.delete_custom_source(source_id)
    return {"ok": removed, "custom_sources": store.list_custom_sources()}


@app.post("/api/sources/custom/test")
async def test_custom_source(body: CustomTestIn, request: Request) -> dict[str, Any]:
    _require_settings_token(request)
    payload = _clean_source(body)
    runner = CustomSourceRunner()
    try:
        items = await runner.search(payload, (body.query or "llama").strip(), payload["limit"])
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"[:300], "items": []}
    return {"ok": True, "count": len(items), "items": items[: payload["limit"]]}


def _base_url(request: Request) -> str:
    prefs = graph.preferences()
    published = prefs.get("public_base_url") or ""
    return (published or str(request.base_url)).rstrip("/")


def _client_is_local(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in {"127.0.0.1", "::1", "localhost", "testclient"}


def _protocol_status() -> dict[str, Any]:
    prefs = graph.preferences()
    return {
        "mcp": {
            "enabled": prefs["mcp_enabled"],
            "tools": TOOL_NAMES,
            "auth": bool((prefs.get("mcp_auth_token") or "").strip()),
        },
        "a2a": {
            "enabled": prefs["a2a_enabled"],
            "protocolVersion": A2A_PROTOCOL_VERSION,
        },
    }


def _guard_protocol(request: Request, prefs: dict[str, Any], kind: str) -> None:
    if not prefs.get(f"{kind}_enabled"):
        raise HTTPException(404, f"{kind.upper()} sunucusu ayarlardan kapalı")
    if not mcp.authorization_ok(prefs, request.headers.get("authorization")):
        raise HTTPException(401, "yetkisiz istek", headers={"WWW-Authenticate": "Bearer"})


@app.get("/api/protocols")
async def protocols_info(request: Request) -> dict[str, Any]:
    prefs = graph.preferences()
    info = connection_info(_base_url(request), prefs)
    token = (prefs.get("mcp_auth_token") or "").strip()
    if token and not _client_is_local(request):
        info = json.loads(json.dumps(info).replace(token, "***"))
    info["status"] = _protocol_status()
    info["local_client"] = _client_is_local(request)
    return info


@app.post("/mcp")
async def mcp_call(request: Request) -> Any:
    prefs = graph.preferences()
    _guard_protocol(request, prefs, "mcp")
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(400, f"geçersiz JSON gövdesi: {exc}") from exc

    batch = isinstance(body, list)
    messages = body if batch else [body]
    responses: list[dict[str, Any]] = []
    session_id: str | None = None
    for message in messages:
        if not isinstance(message, dict):
            continue
        if message.get("method") == "initialize":
            session_id = request.headers.get("mcp-session-id") or f"mcp-{uuid.uuid4().hex[:16]}"
        response = await mcp.handle(message, prefs)
        if response is not None:
            responses.append(response)

    if not responses:
        return Response(status_code=202)
    payload: Any = responses if batch else responses[0]
    headers = {"Mcp-Session-Id": session_id} if session_id else {}
    return JSONResponse(payload, headers=headers)


@app.get("/mcp")
async def mcp_get(request: Request) -> Response:
    prefs = graph.preferences()
    _guard_protocol(request, prefs, "mcp")
    return JSONResponse(
        {
            "ok": True,
            "transport": "streamable-http",
            "use": "POST JSON-RPC 2.0",
            "tools": TOOL_NAMES,
            "protocolVersion": mcp.describe(prefs)["protocolVersion"],
        },
        status_code=405,
        headers={"Allow": "POST, DELETE"},
    )


@app.delete("/mcp")
async def mcp_close(request: Request) -> dict[str, Any]:
    prefs = graph.preferences()
    _guard_protocol(request, prefs, "mcp")
    return {"ok": True, "message": "oturum kapatıldı"}


@app.get("/.well-known/agent-card.json")
@app.get("/.well-known/agent.json")
async def a2a_agent_card(request: Request) -> dict[str, Any]:
    prefs = graph.preferences()
    if not prefs["a2a_enabled"]:
        raise HTTPException(404, "A2A sunucusu ayarlardan kapalı")
    return a2a.agent_card(_base_url(request), prefs)


@app.get("/a2a")
async def a2a_info(request: Request) -> dict[str, Any]:
    prefs = graph.preferences()
    _guard_protocol(request, prefs, "a2a")
    base = _base_url(request)
    return {
        "ok": True,
        "protocolVersion": A2A_PROTOCOL_VERSION,
        "endpoint": f"{base}/a2a",
        "agent_card": f"{base}/.well-known/agent-card.json",
        "methods": ["message/send", "message/stream", "tasks/get", "tasks/cancel"],
    }


@app.post("/a2a")
async def a2a_rpc(request: Request) -> Any:
    prefs = graph.preferences()
    _guard_protocol(request, prefs, "a2a")
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(400, f"geçersiz JSON gövdesi: {exc}") from exc
    if not isinstance(body, dict):
        raise HTTPException(400, "JSON-RPC nesnesi bekleniyor")

    base = _base_url(request)
    if body.get("method") == "message/stream":
        async def event_stream():
            async for event in a2a.stream(body, prefs, base):
                yield _sse(event)

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    result = await a2a.handle(body, prefs, base)
    if result is None:
        return Response(status_code=202)
    return JSONResponse(result)


def _with_system(messages: list[dict[str, str]], memory_prompt: str = "") -> list[dict[str, str]]:
    system = (
        "Sen AramaAjan asistanısın. Kullanıcı GitHub, Hugging Face, npm, crates.io, Stack Overflow, "
        "arXiv, OpenAlex, Wikipedia ve kullanıcının eklediği özel kaynaklarda model, dataset veya kod arıyor. "
        "Kısa, net ve Türkçe cevap ver. Kullanıcı hazır olduğunda "
        "aramayı arayüzdeki 'Sitelerde Ara' düğmesi çalıştırır. Kendin uydurma link üretme; "
        "gerçek sonuçlar arama grafından gelir. Ollama'da yüklü modelleri sohbet için kullanabilirsin. "
        "Sana verilen hafıza bloğu yalnızca aktif model havuzuna aittir; diğer havuzu yok say. "
        "Kullanıcı model, LoRA, örnek veya repo istiyorsa soru yağdırma; arama grafı sonuç getirecek."
    )
    if memory_prompt:
        system += "\n\n" + memory_prompt
    return [{"role": "system", "content": system}, *messages]


def _sse(obj: dict[str, Any]) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"
