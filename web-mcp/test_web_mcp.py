#!/usr/bin/env python3
"""Izole birim testleri: sahte sablonlarla, gercek kataloga dokunmaz."""
import json
import os
import sys
import tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp(prefix="web-mcp-test-"))
tpl = tmp / "templates"
(tpl / "bestro-restaurant-template").mkdir(parents=True)
(tpl / "bestro-restaurant-template" / "index.html").write_text(
    "<html><head><title>Bestro Restoran</title>"
    "<link href='css/bootstrap.css'></head><body>"
    "<img src='yok.png'><script src='js/app.js'></script></body></html>")
(tpl / "bestro-restaurant-template" / "about.html").write_text("<p>hakkinda")
(tpl / "bestro-restaurant-template" / ".env").write_text("SECRET=x")
(tpl / "matrix-admin-template").mkdir(parents=True)
(tpl / "matrix-admin-template" / "index.html").write_text(
    "<title>Matrix Admin</title>")
(tpl / "assets").mkdir()
cfg = tmp / "config.json"
cfg.write_text(json.dumps({"panel_port": 0, "mcp_port": 0, "token": "test",
                           "templates_dir": str(tpl),
                           "copy_root": str(tmp / "projeler")}))
(tmp / "projeler").mkdir()
os.environ["WEB_MCP_CONFIG"] = str(cfg)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import web_mcp as w  # noqa: E402

passed = 0


def check(name, cond):
    global passed
    assert cond, name
    passed += 1
    print("OK", name)


items = w.catalog(force=True)
check("katalog 2 sablon (assets haric)", len(items) == 2)
check("kategori restoran", w.category_of("bestro-restaurant-x")
      == "restoran-kafe")
check("kategori panel", w.category_of("matrix-admin-x") == "yonetim-paneli")
check("turkce arama restoran",
      w.search("restoran")[0]["ad"].startswith("bestro"))
check("turkce arama yonetim paneli",
      w.search("yonetim paneli")[0]["ad"].startswith("matrix"))
check("baslik cikarildi", w.find_template(
    "bestro-restaurant-template")["baslik"] == "Bestro Restoran")
d = w.tool_dogrula({"sablon": "bestro-restaurant-template"})
check("dogrula kirik referans", d["kirik_sayisi"] == 3)  # css + img + js
check("dosya oku", "Bestro" in w.tool_dosya_oku(
    {"sablon": "bestro-restaurant-template"})["icerik"])
for name, fn in [
        ("gizli dosya reddi", lambda: w.tool_dosya_oku(
            {"sablon": "bestro-restaurant-template", "dosya": ".env"})),
        ("yol kacisi reddi", lambda: w.tool_dosya_oku(
            {"sablon": "bestro-restaurant-template",
             "dosya": "../matrix-admin-template/index.html"})),
        ("onaysiz kopya reddi", lambda: w.tool_kopyala(
            {"sablon": "bestro-restaurant-template", "hedef": "site1"})),
        ("hedefsiz kopya reddi", lambda: w.tool_kopyala(
            {"sablon": "bestro-restaurant-template", "onay": True})),
        ("kacis hedef reddi", lambda: w.tool_kopyala(
            {"sablon": "bestro-restaurant-template", "hedef": "../dis",
             "onay": True}))]:
    try:
        fn()
        check(name, False)
    except ValueError:
        check(name, True)
out = w.tool_kopyala({"sablon": "bestro-restaurant-template",
                      "hedef": "site1", "onay": True})
check("onayli kopya", Path(out["hedef"], "index.html").exists())
try:
    w.tool_kopyala({"sablon": "bestro-restaurant-template",
                    "hedef": "site1", "onay": True})
    check("uzerine yazma reddi", False)
except ValueError:
    check("uzerine yazma reddi", True)
r = w.mcp_dispatch({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05"}})
check("mcp initialize", r["result"]["serverInfo"]["name"]
      == "voltran-web-mcp")
r = w.mcp_dispatch({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
check("mcp 8 arac", len(r["result"]["tools"]) == 8)
r = w.mcp_dispatch({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "web_istatistik", "arguments": {}}})
check("mcp istatistik", not r["result"]["isError"]
      and "sablon_sayisi" in r["result"]["content"][0]["text"])
r = w.mcp_dispatch({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "web_sablon_kopyala",
                               "arguments": {"sablon": "x", "hedef": "y"}}})
check("mcp onaysiz isError", r["result"]["isError"])
check("bildirim sessiz", w.mcp_dispatch(
    {"method": "notifications/initialized"}) is None)
print(f"{passed} test gecti")
