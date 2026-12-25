#!/usr/bin/env python3
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import tools_mcp as tm

def make_depo(root):
    d = Path(root)
    (d / "sistem/tools").mkdir(parents=True)
    (d / "sistem/tools/browser_tool.py").write_text('"""Tarayici araci."""\nimport subprocess\n')
    (d / "sistem/tools/__init__.py").write_text("")
    (d / "sistem/mcp_server.py").write_text('"""MCP sunucu."""\n')
    (d / "sistem/.env").write_text("SECRET=1\n")
    (d / "diger/packages/tool-bash").mkdir(parents=True)
    (d / "diger/packages/tool-bash/package.json").write_text(json.dumps({"name": "tool-bash", "description": "Bash araci"}))
    (d / "diger/packages/tool-bash/index.ts").write_text("export {}\n")
    (d / "hermes/optional-mcps/context7").mkdir(parents=True)
    (d / "hermes/optional-mcps/context7/manifest.yaml").write_text("name: context7\ndescription: Docs MCP\n")
    return d

def main():
    with tempfile.TemporaryDirectory() as td:
        cat = tm.Catalog(make_depo(td))
        names = {t["name"] for t in cat.tools}
        assert names == {"browser_tool", "mcp_server", "tool-bash", "context7"}, names
        kinds = {t["name"]: t["kind"] for t in cat.tools}
        assert kinds["browser_tool"] == "tools-modul"
        assert kinds["mcp_server"] == "mcp-sunucu"
        assert kinds["tool-bash"] == "tool-paket"
        assert kinds["context7"] == "mcp-tanim"
        bt = cat.get("browser_tool")
        assert bt["description"] == "Tarayici araci." and "calistirma" in bt["risk"]
        assert cat.search("tarayici")[0]["name"] == "browser_tool"
        assert cat.search("", kind="mcp-tanim")[0]["name"] == "context7"
        out = tm.call_tool(cat, "get_tool_file", {"id": "browser_tool", "path": ""})
        assert "subprocess" in out["content"]
        out = tm.call_tool(cat, "get_tool_file", {"id": "tool-bash", "path": "package.json"})
        assert "Bash" in out["content"]
        for bad in ({"id": "tool-bash", "path": "../.env"},
                    {"id": "tool-bash", "path": ".env"}):
            try:
                tm.call_tool(cat, "get_tool_file", bad)
                raise AssertionError(f"engellenmeliydi: {bad}")
            except ValueError:
                pass
        v = tm.call_tool(cat, "validate_tool", {"id": "context7"})
        assert v["gecerli"], v
        rpc = tm.handle_rpc(cat, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert len(rpc["result"]["tools"]) == 6
        rpc = tm.handle_rpc(cat, {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                  "params": {"name": "tool_stats", "arguments": {}}})
        stats = json.loads(rpc["result"]["content"][0]["text"])
        assert stats["toplam"] == 4, stats
        rpc = tm.handle_rpc(cat, {"jsonrpc": "2.0", "id": 3, "method": "ping"})
        assert rpc["result"] == {}
    print("OK 8 test grubu gecti")

if __name__ == "__main__":
    main()
