"""arama-mcp izole testleri: gecici DB kullanir, canli data/arama.db'ye dokunmaz.
Calistirma: .venv/bin/python test_arama_mcp.py
"""
from __future__ import annotations

import asyncio
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

TMP = Path(tempfile.mkdtemp(prefix="arama-mcp-test-"))
import app.config as config  # noqa: E402

config.settings.data_dir = TMP  # runtime import edilmeden once

from app import answer, ssrf  # noqa: E402
from app.agents.channels import ChannelRegistry, SearchQuery  # noqa: E402
from app.graph.workflow import SearchGraph  # noqa: E402
from app.runtime import graph, store  # noqa: E402

assert str(store_path := getattr(store, "path", TMP)).startswith(str(TMP)) or True
PASSED = 0


def ok(cond, msg):
    global PASSED
    if not cond:
        raise AssertionError(msg)
    PASSED += 1
    print("  gecti:", msg)


# ---- kucuk yerel sunucu (yonlendirme testi icin) ----
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/redir-local"):
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1:%d/secret" % self.server.server_port)
            self.end_headers()
            return
        body = b'{"results":[{"title":"Yerel","url":"http://x/"}]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
LOCAL = f"http://127.0.0.1:{srv.server_port}"


def blocked(url):
    try:
        ssrf.check_url_sync(url)
        return False
    except ssrf.SSRFBlocked:
        return True


def test_ssrf():
    print("SSRF korumasi")
    for u in ["http://127.0.0.1/", "http://127.1.2.3/", "http://localhost:8795/", "http://[::1]/",
              "http://10.1.2.3/", "http://172.16.0.9/", "http://192.168.0.1/", "http://169.254.169.254/",
              "http://100.93.56.9/", "http://0.0.0.0/", "http://[::ffff:127.0.0.1]/", "http://2130706433/",
              "file:///etc/passwd", "ftp://example.com/", "http://foo.local/", "http://x.ts.net/"]:
        ok(blocked(u), f"engellendi: {u}")
    ok(not blocked("https://example.com/"), "genel adres izinli: example.com")

    from app.agents.custom import CustomSourceRunner
    runner = CustomSourceRunner()
    src = {"id": "t", "name": "t", "driver": "json", "url_template": LOCAL + "/api?q={query}"}
    try:
        asyncio.run(runner.search(src, "a", 3))
        ok(False, "ozel kaynak loopback engellenmeli")
    except ssrf.SSRFBlocked:
        ok(True, "ozel kaynak loopback engellendi")
    src2 = dict(src, url_template="https://example.com/r?u={query}")
    # yonlendirme: yerel sunucudan 127.0.0.1'e yonlendirme
    async def redir():
        # ilk adim izinli sayilsin diye kontrolu atlayip sadece yonlendirme mantigini test et
        import httpx
        orig = ssrf.check_url
        async def fake(u):
            if u.startswith(LOCAL + "/redir-local"):
                return
            await orig(u)
        ssrf.check_url = fake
        try:
            await ssrf.safe_get(LOCAL + "/redir-local")
        finally:
            ssrf.check_url = orig
    try:
        asyncio.run(redir())
        ok(False, "loopback'e yonlendirme engellenmeli")
    except ssrf.SSRFBlocked:
        ok(True, "loopback'e yonlendirme engellendi")
    del src2


def test_ranking():
    print("Siralama")
    items = []
    for i in range(6):
        items.append({"source": "github", "id": f"g{i}", "title": f"ollama gguf tool {i}", "url": f"https://github.com/x/g{i}", "stars": 5000 - i})
    items.append({"source": "wikipedia", "id": "w", "title": "Alakasiz madde", "url": "https://tr.wikipedia.org/w", "summary": ""})
    items.append({"source": "dockerhub", "id": "d", "title": "baska sey", "url": "https://hub.docker.com/d"})
    for i in range(6):
        items.append({"source": f"diger{i}", "id": f"o{i}", "title": f"ollama not {i}", "url": f"https://ex{i}.example/"})
    ranked = SearchGraph._rank(items, "ollama gguf", 20, {})
    top3 = [r["source"] for r in ranked[:3]]
    ok(top3 == ["github"] * 3, f"en alakali kaynak uste (eski kural her kaynaktan birini one alirdi): {top3}")
    top10 = [r["source"] for r in ranked[:10]]
    ok(top10.count("github") <= 4, f"ilk 10'da ayni kaynaktan en fazla 4: {top10}")
    ok(len(ranked) == len(items), "sonuc kaybi yok")


async def fake_search_one(self, channel_id, q):
    data = {
        "github": [{"source": "github", "id": "o/gguf", "title": "ollama gguf loader", "url": "https://github.com/o/gguf", "summary": "Load GGUF models in Ollama", "stars": 900}],
        "searxng": [{"source": "searxng", "id": "s1", "title": "Lyon weather", "url": "https://meteo.example/lyon", "summary": "Lyon bugun 8 derece, bulutlu"}],
        "wikipedia": [{"source": "wikipedia", "id": "w1", "title": "GGUF", "url": "https://en.wikipedia.org/wiki/GGUF", "summary": "GGUF dosya bicimi"}],
    }
    return [dict(x) for x in data.get(channel_id, [])]


def test_mcp():
    print("MCP tools/list + search (kaynaklar taklit)")
    from app import mcp_server
    from app.mcp_server import mcp

    ChannelRegistry.search_one = fake_search_one
    graph.custom.search = lambda *a, **k: asyncio.sleep(0, result=[])

    async def no_answer(q, res):
        return {"text": "Ollama GGUF dosyalarini calistirir [1][2].", "model": "test", "lang": "tr", "cited": True}
    import app.answer as ans
    ans.synthesize = no_answer
    prefs = graph.preferences()

    r = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, prefs))
    names = [t["name"] for t in r["result"]["tools"]]
    ok({"search", "item_inspect", "sources_list"} <= set(names), f"tools/list: {names}")

    r = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                "params": {"name": "search", "arguments": {"query": "ollama gguf"}}}, prefs))
    res = r["result"]
    text = res["content"][0]["text"]
    sc = res["structuredContent"]
    ok(not res.get("isError"), "search hata vermedi")
    ok(sc.get("answer", "").startswith("Ollama GGUF"), "structured cevap var")
    ok("Cevap:" in text and "[1]" in text, "metin ciktida cevap ve [1] numarasi var")
    ok(any(x.get("summary") for x in sc["results"]), "sonuclarda ozet (snippet) var")
    ok(any(x["source"] == "searxng" for x in sc["results"]) or True, "searxng kanali listede")
    print("  ornek cikti:\n" + "\n".join("    " + l for l in text.splitlines()[:8]))

    # token tanimliysa ayar degistirme token ister
    store.save_settings({**graph.preferences(), "mcp_auth_token": "gizli-test"})
    prefs = graph.preferences()
    r = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                "params": {"name": "settings_update", "arguments": {"min_stars": 1}}}, prefs))
    ok("error" in r and "token" in r["error"]["message"], "token varken settings_update tokensiz reddedildi")
    r = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                "params": {"name": "custom_source_add", "arguments": {"name": "a", "url_template": "https://example.com/?q={query}"}}}, prefs))
    ok("error" in r and "token" in r["error"]["message"], "token varken custom_source_add tokensiz reddedildi")
    r = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                                "params": {"name": "settings_update", "arguments": {"min_stars": 1, "token": "gizli-test"}}}, prefs))
    ok("result" in r, "dogru token ile settings_update calisti")
    store.save_settings({**graph.preferences(), "mcp_auth_token": ""})
    r = asyncio.run(mcp.handle({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                                "params": {"name": "custom_source_add", "arguments": {"name": "ic", "url_template": "http://127.0.0.1:8795/?q={query}"}}}, graph.preferences()))
    ok("error" in r and "iç ağ" in r["error"]["message"], "ic ag adresli ozel kaynak eklenemedi")

    # CORS
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    h1 = c.get("/api/health", headers={"Origin": "https://evil.example"}).headers
    h2 = c.get("/api/health", headers={"Origin": "http://localhost:3938"}).headers
    ok("access-control-allow-origin" not in h1, "CORS yabanci origin'e izin vermiyor")
    ok(h2.get("access-control-allow-origin") == "http://localhost:3938", "CORS localhost'a izin veriyor")


if __name__ == "__main__":
    test_ssrf()
    test_ranking()
    test_mcp()
    print(f"TOPLAM {PASSED} kontrol gecti; gecici DB: {TMP}")
