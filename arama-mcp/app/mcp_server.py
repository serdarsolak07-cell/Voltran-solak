from __future__ import annotations

from pathlib import Path
from typing import Any

from app.agents.channels import channel_catalog, channel_defaults
from app.agents.custom import CustomSourceRunner
from app.preferences import LIMITS, normalize
from app.runtime import graph, store
from app.search_service import format_results, run_query, slim_results

PROTOCOL_VERSION = "2025-06-18"
SERVER_NAME = "aramaajan"
SERVER_VERSION = "1.2.0"

SEARCH_TOOL = {
    "name": "search",
    "description": (
        "Çok kaynaklı arama: GitHub, Hugging Face (model/dataset/space), Ollama, OpenRouter, "
        "Docker Hub, GitLab, Codeberg, npm, crates.io, Stack Overflow, arXiv, OpenAlex, Zenodo, "
        "Wikipedia, Hacker News, genel web (yerel SearXNG) ve kullanıcının özel kaynakları. Sonuçlardan "
        "[1][2] kaynak numaralı kısa bir cevap üretir. Arayüzdeki ayarlar (açık kaynaklar, "
        "kaynak başına sonuç, minimum yıldız, gated filtresi, derin arama) bu araç için de geçerlidir."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Aranacak metin (Türkçe veya İngilizce)."},
            "deep": {
                "type": "boolean",
                "description": "Derin arama: ek sayfalar ve ek sıralamalar. Boş bırakılırsa ayar kullanılır.",
            },
            "sources": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Sadece bu kaynak kimliklerinde ara (ör. github, huggingface, arxiv).",
            },
        },
        "required": ["query"],
    },
}

SETTINGS_GET_TOOL = {
    "name": "settings_get",
    "description": "Sistemin genel ayarlarını ve arama kaynaklarının açık/kapalı durumunu döndürür.",
    "inputSchema": {"type": "object", "properties": {}},
}

SETTINGS_UPDATE_TOOL = {
    "name": "settings_update",
    "description": (
        "Genel ayarları günceller. Alanlar: results_per_source (1-25), total_results (10-200), "
        "min_stars, deep_search, auto_search, hide_gated, max_auto_download_mb, "
        "sources {kaynak: true/false}, mcp_enabled, a2a_enabled, public_base_url, mcp_auth_token."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "results_per_source": {"type": "integer"},
            "total_results": {"type": "integer"},
            "min_stars": {"type": "integer"},
            "deep_search": {"type": "boolean"},
            "auto_search": {"type": "boolean"},
            "hide_gated": {"type": "boolean"},
            "max_auto_download_mb": {"type": "integer"},
            "sources": {"type": "object", "additionalProperties": {"type": "boolean"}},
            "mcp_enabled": {"type": "boolean"},
            "a2a_enabled": {"type": "boolean"},
            "public_base_url": {"type": "string"},
            "mcp_auth_token": {"type": "string"},
        },
    },
}

SOURCES_LIST_TOOL = {
    "name": "sources_list",
    "description": "Yerleşik arama kaynaklarını (açık/kapalı) ve kullanıcının özel kaynaklarını listeler.",
    "inputSchema": {"type": "object", "properties": {}},
}

CUSTOM_SOURCE_TOOL = {
    "name": "custom_source_add",
    "description": (
        "Yeni özel arama kaynağı ekler. driver: json | rss | html. URL şablonunda {query} "
        "(ve isteğe bağlı {limit}) yer tutucusu olmalı. JSON için items_path/title_path/url_path/"
        "summary_path nokta yolu kabul eder (ör. results, display_name, doi)."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "driver": {"type": "string", "enum": ["json", "rss", "html"]},
            "url_template": {"type": "string"},
            "items_path": {"type": "string"},
            "title_path": {"type": "string"},
            "url_path": {"type": "string"},
            "summary_path": {"type": "string"},
            "limit": {"type": "integer"},
            "enabled": {"type": "boolean"},
        },
        "required": ["name", "url_template"],
    },
}

INSPECT_TOOL = {
    "name": "item_inspect",
    "description": "Bir arama sonucunun kartını/README'sini okur (ağırlık indirmez) ve özelliklerini özetler.",
    "inputSchema": {
        "type": "object",
        "properties": {"item": {"type": "object", "description": "search sonucundan gelen kayıt."}},
        "required": ["item"],
    },
}

TOOL_SCHEMAS = [
    SEARCH_TOOL,
    SETTINGS_GET_TOOL,
    SETTINGS_UPDATE_TOOL,
    SOURCES_LIST_TOOL,
    CUSTOM_SOURCE_TOOL,
    INSPECT_TOOL,
]
TOOL_NAMES = [tool["name"] for tool in TOOL_SCHEMAS]


class McpProtocol:
    """Model Context Protocol (streamable HTTP / stdio) implementation."""

    def __init__(self) -> None:
        self.custom = CustomSourceRunner()

    # ---- helpers -----------------------------------------------------
    @staticmethod
    def authorization_ok(prefs: dict[str, Any], header: str | None) -> bool:
        token = (prefs.get("mcp_auth_token") or "").strip()
        if not token:
            return True
        return (header or "").strip() == f"Bearer {token}"

    def describe(self, prefs: dict[str, Any]) -> dict[str, Any]:
        enabled = [cid for cid, on in prefs["sources"].items() if on]
        custom = [s for s in store.list_custom_sources() if s.get("enabled")]
        return {
            "name": SERVER_NAME,
            "version": SERVER_VERSION,
            "protocolVersion": PROTOCOL_VERSION,
            "tools": TOOL_NAMES,
            "enabled_sources": enabled,
            "custom_sources": [s["name"] for s in custom],
            "auth": bool((prefs.get("mcp_auth_token") or "").strip()),
        }

    # ---- tools -------------------------------------------------------
    async def _search(self, args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        query = str(args.get("query") or "").strip()
        if not query:
            raise ValueError("query zorunlu")
        deep = args.get("deep")
        sources = args.get("sources")
        override = self._source_override(sources) if isinstance(sources, list) and sources else None
        payload = await run_query(
            query,
            deep=deep if isinstance(deep, bool) else None,
            sources=override,
        )
        from app.sanitize import sanitize_items, sanitize_text

        results, _san = sanitize_items(payload.get("results") or [])
        payload = {**payload, "results": results}
        if isinstance(payload.get("answer"), dict) and payload["answer"].get("text"):
            payload["answer"] = {**payload["answer"], "text": sanitize_text(payload["answer"]["text"])[0]}
        text = format_results(payload)
        answer = payload.get("answer") or {}
        top = slim_results(results, limit=12)
        for i, item in enumerate(top, 1):
            item["n"] = i
            if item.get("summary"):
                item["summary"] = " ".join(str(item["summary"]).split())[:300]
        structured = {
            "query": (payload.get("intent") or {}).get("query") or query,
            "answer": (answer.get("text") if isinstance(answer, dict) else None) or "",
            "answer_model": (answer.get("model") if isinstance(answer, dict) else None) or "",
            "count": len(results),
            "sources": payload.get("sources") or {},
            "errors": payload.get("errors") or [],
            "results": top,
            "cross_check": (answer.get("cross_check") if isinstance(answer, dict) else None) or {},
            "injection_flags": int((payload.get("sanitize") or {}).get("injection_flags") or 0)
            + int((answer.get("injection_flags") if isinstance(answer, dict) else 0) or 0),
        }
        return text, structured

    @staticmethod
    def _source_override(source_ids: list[str]) -> dict[str, bool]:
        known = set(channel_defaults())
        selected = {sid for sid in source_ids if sid in known}
        if not selected:
            raise ValueError(f"bilinmeyen kaynaklar: {', '.join(source_ids)}")
        return {cid: cid in selected for cid in known}

    async def _settings_get(self, _args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        prefs = graph.preferences()
        channels = channel_catalog()
        structured = {"settings": prefs, "channels": channels, "limits": {k: list(v) for k, v in LIMITS.items()}}
        lines = [
            f"kaynak başına sonuç: {prefs['results_per_source']}",
            f"toplam sonuç: {prefs['total_results']}",
            f"minimum yıldız: {prefs['min_stars']}",
            f"derin arama: {prefs['deep_search']} · otomatik arama: {prefs['auto_search']}",
            f"gated gizle: {prefs['hide_gated']} · indirme sınırı: {prefs['max_auto_download_mb']} MB",
            "açık kaynaklar: " + ", ".join([cid for cid, on in prefs["sources"].items() if on]),
        ]
        return "\n".join(lines), structured

    @staticmethod
    def _require_token(args: dict[str, Any], prefs: dict[str, Any]) -> None:
        """Token tanimliysa ayar degistiren araclar token ister (stdio yolu dahil)."""
        token = (prefs.get("mcp_auth_token") or "").strip()
        if not token:
            return
        import hmac

        given = str((args or {}).get("token") or "").strip()
        if not hmac.compare_digest(given, token):
            raise PermissionError("bu işlem için geçerli token gerekli")

    async def _settings_update(self, args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        self._require_token(args, graph.preferences())
        current = graph.preferences()
        patch = {k: v for k, v in (args or {}).items() if k in current}
        if "sources" in patch and isinstance(patch["sources"], dict):
            patch["sources"] = {**current["sources"], **{k: bool(v) for k, v in patch["sources"].items()}}
        clean = normalize({**current, **patch}, channel_defaults())
        store.save_settings(clean)
        return "Ayarlar güncellendi.", {"settings": clean}

    async def _sources_list(self, _args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        prefs = graph.preferences()
        builtin = [
            {**channel, "enabled": prefs["sources"].get(channel["id"], channel["default"])}
            for channel in channel_catalog()
        ]
        custom = store.list_custom_sources()
        lines = ["Yerleşik kaynaklar:"]
        for channel in builtin:
            mark = "açık" if channel["enabled"] else "kapalı"
            lines.append(f"- {channel['id']} ({channel['label']}): {mark}")
        lines.append("Özel kaynaklar:")
        lines.extend(
            [f"- {s['name']} [{s['driver']}]: {'açık' if s['enabled'] else 'kapalı'}" for s in custom]
        ) or lines.append("- yok")
        return "\n".join(lines), {"channels": builtin, "custom_sources": custom}

    async def _custom_source_add(self, args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        self._require_token(args, graph.preferences())
        name = str(args.get("name") or "").strip()
        template = str(args.get("url_template") or "").strip()
        driver = str(args.get("driver") or "json").lower()
        if not name or not template:
            raise ValueError("name ve url_template zorunlu")
        if "{query}" not in template and "{q}" not in template:
            raise ValueError("url_template içinde {query} yer tutucusu olmalı")
        if not template.lower().startswith(("http://", "https://")):
            raise ValueError("url_template http(s) ile başlamalı")
        from app.ssrf import SSRFBlocked, check_url

        try:
            await check_url(CustomSourceRunner._build_url(template, "test", 1))
        except SSRFBlocked as exc:
            raise ValueError(f"iç ağ adresi özel kaynak olarak eklenemez: {exc}") from exc
        if driver not in {"json", "rss", "html"}:
            raise ValueError("driver json, rss veya html olmalı")
        saved = store.upsert_custom_source(
            {
                "name": name,
                "driver": driver,
                "url_template": template,
                "items_path": str(args.get("items_path") or ""),
                "title_path": str(args.get("title_path") or ""),
                "url_path": str(args.get("url_path") or ""),
                "summary_path": str(args.get("summary_path") or ""),
                "limit": int(args.get("limit") or 5),
                "enabled": bool(args.get("enabled", True)),
            }
        )
        return f"Özel kaynak eklendi: {saved.get('name')}", {"source": saved}

    async def _item_inspect(self, args: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        item = args.get("item")
        if not isinstance(item, dict) or not item:
            raise ValueError("item zorunlu")
        from app.sanitize import sanitize_item

        info = sanitize_item(await graph.inspect_item("mcp", item))
        text = "\n".join(
            [str(info.get("title") or item.get("title") or ""), str(info.get("url") or "")]
            + [f"- {feature}" for feature in (info.get("features") or [])]
        ).strip()
        return text, info

    # ---- JSON-RPC ----------------------------------------------------
    async def handle(self, message: dict[str, Any], prefs: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        message_id = message.get("id")
        is_notification = "id" not in message
        if is_notification:
            return None
        try:
            if method == "initialize":
                params = message.get("params") or {}
                return self._result(
                    message_id,
                    {
                        "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                        "instructions": (
                            "AramaAjan çok kaynaklı arama sunucusu. `search` aracı web arayüzündeki "
                            "ayarları (açık kaynaklar, sonuç sayısı, derin arama) kullanır."
                        ),
                    },
                )
            if method == "ping":
                return self._result(message_id, {})
            if method == "tools/list":
                return self._result(message_id, {"tools": TOOL_SCHEMAS})
            if method == "tools/call":
                params = message.get("params") or {}
                name = params.get("name")
                handler = getattr(self, f"_{name}", None)
                if name not in TOOL_NAMES or handler is None:
                    return self._error(message_id, -32602, f"bilinmeyen araç: {name}")
                text, structured = await handler(params.get("arguments") or {})
                return self._result(
                    message_id,
                    {
                        "content": [{"type": "text", "text": text}],
                        "structuredContent": structured,
                        "isError": False,
                    },
                )
            if method in {"resources/list", "resources/templates/list", "prompts/list"}:
                key = {"resources/list": "resources", "prompts/list": "prompts"}.get(method, "resourceTemplates")
                return self._result(message_id, {key: []})
            return self._error(message_id, -32601, f"desteklenmeyen metot: {method}")
        except Exception as exc:
            return self._error(message_id, -32603, str(exc)[:400])

    @staticmethod
    def _result(message_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": message_id, "result": result}

    @staticmethod
    def _error(message_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": message}}


mcp = McpProtocol()


def connection_info(base_url: str, prefs: dict[str, Any]) -> dict[str, Any]:
    base = (prefs.get("public_base_url") or base_url).rstrip("/")
    token = (prefs.get("mcp_auth_token") or "").strip()
    stdio_script = Path(__file__).resolve().parents[1] / "scripts" / "mcp_stdio.py"
    header_part = f' -H "Authorization: Bearer {token}"' if token else ""
    snippet = {
        "mcpServers": {
            "aramaajan": {
                "command": "npx",
                "args": ["-y", "mcp-remote", f"{base}/mcp"]
                + (["--header", f"Authorization: Bearer {token}"] if token else []),
            }
        }
    }
    return {
        "base_url": base,
        "mcp": {
            "enabled": prefs["mcp_enabled"],
            "url": f"{base}/mcp",
            "tools": TOOL_NAMES,
            "auth": bool(token),
            "protocol": PROTOCOL_VERSION,
        },
        "a2a": {
            "enabled": prefs["a2a_enabled"],
            "endpoint": f"{base}/a2a",
            "agent_card": f"{base}/.well-known/agent-card.json",
            "agent_card_legacy": f"{base}/.well-known/agent.json",
        },
        "clients": {
            "mcp_remote": f"npx -y mcp-remote {base}/mcp",
            "claude_desktop": snippet,
            "curl_initialize": (
                f'curl -s {base}/mcp -H "Content-Type: application/json" {header_part}'.rstrip()
                + ' -d \'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\''
            ),
            "curl_search": (
                f'curl -s {base}/mcp -H "Content-Type: application/json" {header_part}'.rstrip()
                + ' -d \'{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search",'
                '"arguments":{"query":"rag embedding model"}}}\''
            ),
            "a2a_curl": (
                f'curl -s {base}/a2a -H "Content-Type: application/json" {header_part}'.rstrip()
                + ' -d \'{"jsonrpc":"2.0","id":1,"method":"message/send","params":{"message":'
                '{"role":"user","parts":[{"kind":"text","text":"rag embedding model"}]}}}\''
            ),
            "stdio_command": f'python "{stdio_script}"',
            "claude_desktop_stdio": {
                "mcpServers": {
                    "aramaajan": {"command": "python", "args": [str(stdio_script)]}
                }
            },
        },
    }
