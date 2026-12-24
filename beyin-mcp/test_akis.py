#!/usr/bin/env python3
"""Beyin akis testleri: sahte model-mcp akis ucu; canliya ve dis aga dokunmaz."""
import json, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import beyin_mcp as b

_td = tempfile.TemporaryDirectory()
b.GOREV_DIR = Path(_td.name) / "gorevler"
b.LOG_PATH = Path(_td.name) / "gunluk.jsonl"

# gorunur metin filtresi
assert b.akis_gorunur("<think>dusun</think>Selam") == "Selam"
assert b.akis_gorunur("<think>yarim") == ""
assert b.akis_gorunur('{"name": "kod_yaz"') == ""
assert b.akis_gorunur("[1] kaynak") == "[1] kaynak"

class Sahte(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n))
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        uzun = "uzun" in json.dumps(body)
        metin = ["Bir ", "iki ", "uc ", "dort ", "bes "] * (20 if uzun else 1)
        try:
            for i, p in enumerate(metin):
                self.wfile.write((json.dumps({"tip": "parca", "metin": p}) + "\n").encode()); self.wfile.flush()
                time.sleep(0.1)
            self.wfile.write((json.dumps({"tip": "bitti", "saglayici": "sahte", "model": "s",
                                          "cevap": "".join(metin), "arac_cagrilari": []}) + "\n").encode())
            self.wfile.flush()
        except OSError:
            pass

srv = ThreadingHTTPServer(("127.0.0.1", 0), Sahte)
threading.Thread(target=srv.serve_forever, daemon=True).start()
b.MODEL_AKIS_URL = f"http://127.0.0.1:{srv.server_address[1]}/api/sohbet-akis"

# 1. parcalar geldikce oturum['akis'] buyur
o = {"id": "t1", "mesajlar": [], "iptal": False}
gorulen = []
def izle():
    son = None
    while not bitti[0]:
        a = o.get("akis")
        if a != son:
            gorulen.append(a); son = a
        time.sleep(0.02)
bitti = [False]
th = threading.Thread(target=izle); th.start()
r = b.model_cagir(o)
bitti[0] = True; th.join()
assert r["cevap"] == "Bir iki uc dort bes " * 1, r
ara = [g for g in gorulen if g and g != r["cevap"]]
assert len(ara) >= 3, gorulen
assert o["akis"] == r["cevap"]

# 2. Durdur akisi hizla keser
o2 = {"id": "t2", "mesajlar": [{"role": "user", "content": "uzun"}], "iptal": False}
sonuc = {}
def calis():
    t = time.time(); sonuc["r"] = b.model_cagir(o2); sonuc["sure"] = time.time() - t
th = threading.Thread(target=calis); th.start()
time.sleep(0.6)
o2["iptal"] = True
t = time.time(); th.join(5)
gecikme = time.time() - t
assert not th.is_alive(), "durdurma sonrasi akis bitmedi"
assert sonuc["r"].get("iptal") is True, sonuc
assert gecikme < 1.0, gecikme
print(f"OK beyin akis testleri (ara parca {len(ara)}, durdurma gecikmesi {gecikme:.2f} sn)")
srv.shutdown()
