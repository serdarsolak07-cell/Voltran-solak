#!/usr/bin/env python3
"""Offline structural check — no live API keys required."""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REQUIRED = [
    ROOT / "app/main.py",
    ROOT / "app/graph/workflow.py",
    ROOT / "app/agents/intent.py",
    ROOT / "app/agents/github.py",
    ROOT / "app/agents/huggingface.py",
    ROOT / "app/agents/download.py",
    ROOT / "app/agents/gguf.py",
    ROOT / "app/agents/memory.py",
    ROOT / "app/llm/router.py",
    ROOT / "app/static/index.html",
    ROOT / "install.sh",
    ROOT / "run.sh",
]


def main() -> int:
    missing = [str(p) for p in REQUIRED if not p.exists()]
    if missing:
        print("EKSİK:", missing)
        return 1
    for path in ROOT.rglob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    from app.graph.workflow import SearchGraph
    from app.agents.intent import IntentAgent

    intent = IntentAgent(router=None)  # type: ignore[arg-type]
    parsed = intent.heuristic(
        [{"role": "user", "content": "huggingface üzerinde rag embedding modeli bul"}],
        force=True,
    )
    assert parsed["ready"] is True
    assert "rag" in parsed["query"].lower() or "embedding" in parsed["query"].lower()
    lora = intent.heuristic(
        [{"role": "user", "content": "lora adapter ile calisan model orneklerini ver egtimi kod yazan Abliterated"}],
        force=False,
    )
    assert lora["ready"] is True
    blob = (lora.get("hf_query") or "") + " " + (lora.get("query") or "")
    assert "abliterated" in blob.lower()
    assert "intent" in SearchGraph.NODES
    assert "github" in SearchGraph.NODES
    assert "huggingface" in SearchGraph.NODES
    assert "arxiv" in SearchGraph.NODES
    assert "stackoverflow" in SearchGraph.NODES
    assert "merge_rank" in SearchGraph.NODES
    assert "gguf_resolve" in SearchGraph.NODES
    assert "gguf_pull" in SearchGraph.NODES
    assert "memory_recall" in SearchGraph.NODES
    assert "memory_write" in SearchGraph.NODES
    from app.agents.memory import MemoryAgent, provider_of
    from app.store.db import Store
    from pathlib import Path
    import tempfile
    db = Store(Path(tempfile.gettempdir()) / "arama-selfcheck.db")
    mem = MemoryAgent(db)
    sid_a = db.new_session()
    sid_b = db.new_session()
    mem.write_turn(sid_a, "deepseek", "rag embedding istiyorum", "HF modelleri listeledim")
    mem.write_turn(sid_b, "ollama", "yerel llama sohbet", "Ollama yanıtı")
    rec_ds = mem.recall(sid_a, "deepseek", "embedding rag")
    rec_ol = mem.recall(sid_b, "ollama", "llama sohbet")
    assert rec_ds["provider"] == "deepseek"
    assert rec_ol["provider"] == "ollama"
    assert all(x.get("provider") != "ollama" for x in rec_ds["similar"])
    assert all(x.get("provider") != "deepseek" for x in rec_ol["similar"])
    assert provider_of("ollama:llama3") == "ollama"
    from app.agents.channels import channel_catalog, channel_defaults, channel_ids
    from app.agents.custom import CustomSourceRunner
    from app.preferences import normalize

    ids = channel_ids()
    assert len(ids) >= 15, ids
    assert len({c["id"] for c in channel_catalog()}) == len(ids)
    prefs = normalize({"results_per_source": 999, "sources": {"github": False}}, channel_defaults())
    assert prefs["results_per_source"] == 25
    assert prefs["sources"]["github"] is False
    assert prefs["sources"]["huggingface"] is True
    assert prefs["sources"]["codeberg"] is False

    runner = CustomSourceRunner()
    sample = '{"results": [{"name": "ornek", "link": "https://x.dev/a", "desc": "aciklama"}]}'
    parsed = runner._parse_json(
        sample,
        {"items_path": "results", "title_path": "name", "url_path": "link", "summary_path": "desc"},
        "https://x.dev/",
        5,
    )
    assert parsed and parsed[0]["title"] == "ornek" and parsed[0]["url"].startswith("https://x.dev")
    assert runner._build_url("https://a.dev/s?q={query}", "llama lora", 5).startswith("https://a.dev/s?q=llama+lora")

    from app.mcp_server import TOOL_NAMES, connection_info, mcp
    from app.a2a_server import a2a
    import asyncio

    prefs = normalize({}, channel_defaults())
    init = asyncio.run(
        mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, prefs)
    )
    assert init["result"]["serverInfo"]["name"] == "aramaajan"
    listing = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, prefs))
    assert "search" in [t["name"] for t in listing["result"]["tools"]]
    assert set(TOOL_NAMES) <= {t["name"] for t in listing["result"]["tools"]}
    card = a2a.agent_card("http://127.0.0.1:1111", prefs)
    assert card["skills"][0]["id"] == "multi-source-search"
    assert card["capabilities"]["streaming"] is True
    info = connection_info("http://127.0.0.1:1111", prefs)
    assert info["mcp"]["url"].endswith("/mcp")
    assert info["a2a"]["endpoint"].endswith("/a2a")
    assert "mcpServers" in info["clients"]["claude_desktop"]
    assert prefs["mcp_enabled"] and prefs["a2a_enabled"]

    print("selfcheck ok")
    print("nodes:", ", ".join(SearchGraph.NODES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
