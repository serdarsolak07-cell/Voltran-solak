#!/usr/bin/env python3
"""Akisli sohbet (stream=True) izole testi: sahte saglayici, dis aga cikmaz."""
import json, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import model_mcp as m

ISTEKLER = []

class Sahte(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n))
        ISTEKLER.append(body)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        son = body["messages"][-1]["content"]
        def yaz(d):
            self.wfile.write(("data: " + json.dumps(d) + "\n\n").encode()); self.wfile.flush()
        if "arac" in son:
            yaz({"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "kod_", "arguments": ""}}]}}]})
            yaz({"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"name": "listele", "arguments": "{\"yol\":"}}]}}]})
            yaz({"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "\".\"}"}}]}}]})
        else:
            for p in ["Mer", "haba ", "dos", "tum", "!"]:
                yaz({"choices": [{"delta": {"content": p}}]})
                time.sleep(0.05)
        self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush()

srv = ThreadingHTTPServer(("127.0.0.1", 0), Sahte)
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]

m.ACTIVE_BY_ID["yerel"]["base_url"] = f"http://127.0.0.1:{port}/v1"
# config base_url varsa onu da ez
_eski = m.base_url_of
m.base_url_of = lambda p: f"http://127.0.0.1:{port}/v1" if p["id"] == "yerel" else _eski(p)

olaylar = list(m.sohbet_akis({"prompt": "selam", "saglayici": "yerel", "onay": True}))
assert ISTEKLER[-1].get("stream") is True, "stream=True gonderilmedi"
parcalar = [o["metin"] for o in olaylar if o["tip"] == "parca"]
assert parcalar == ["Mer", "haba ", "dos", "tum", "!"], parcalar
assert olaylar[-1]["tip"] == "bitti" and olaylar[-1]["cevap"] == "Merhaba dostum!"
assert olaylar[-1]["arac_cagrilari"] == []

olaylar = list(m.sohbet_akis({"prompt": "arac cagir", "saglayici": "yerel", "onay": True,
                              "araclar": [{"type": "function", "function": {"name": "kod_listele"}}]}))
assert not [o for o in olaylar if o["tip"] == "parca"], "arac JSON'u metin olarak akti"
tc = olaylar[-1]["arac_cagrilari"]
assert tc[0]["function"]["name"] == "kod_listele" and json.loads(tc[0]["function"]["arguments"]) == {"yol": "."}, tc

try:
    list(m.sohbet_akis({"prompt": "x", "saglayici": "yerel"}))
    raise AssertionError("onaysiz kabul edildi")
except ValueError:
    pass
srv.shutdown()
print("OK model-mcp akis testleri (stream=True, parcalar, arac cagrisi ayri, onay)")
