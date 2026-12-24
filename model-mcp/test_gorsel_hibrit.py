#!/usr/bin/env python3
"""Hibrit gorsel yonlendirme birim testi (ag yok; bulut ve yerel cagrilar sahtelenir).
- Varsayilan mod hibrit: gpt-4o-mini (8 sn esik) -> yerel ollama -> bulut qwen -> nemotron
- Bulut hata / zaman asimi verince yerel Ollama'ya otomatik gecis, yedek_kullanildi=True
- mod=yerel: once yerel Ollama; mod=bulut: sadece bulut zinciri
- Ollama istek govdesi: stream=false, keep_alive=15m, images=[base64]
- beyin ekrani_incele mod parametresini /api/gorsel-incele'ye iletir
"""
import json
import socket
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK.parent / "beyin-mcp"))
import model_mcp as m
from PIL import Image

tmp = Path(tempfile.mkdtemp(dir="/tmp"))
src = tmp / "telefon-hibrit-test.png"
Image.new("RGB", (1080, 1920), (30, 60, 90)).save(src)
m.GORSEL_KOK = tmp
m.api_key = lambda p: "test"

GPT = ("openrouter", "openai/gpt-4o-mini")
YEREL = ("ollama_yerel", "qwen3-vl:8b-instruct")
QWEN = ("openrouter", "qwen/qwen3-vl-8b-instruct")
NEMO = ("nvidia", "nvidia/nemotron-3.5-super-vl-120b-a12b")

assert m.gorsel_zincir("hibrit") == [GPT, YEREL, QWEN, NEMO], m.gorsel_zincir("hibrit")
assert m.gorsel_zincir("yerel") == [YEREL, GPT, QWEN], m.gorsel_zincir("yerel")
assert m.gorsel_zincir("bulut") == [GPT, QWEN, NEMO], m.gorsel_zincir("bulut")
print("OK 1: zincirler dogru (hibrit / yerel / bulut)")

bulut, yerel = [], []
davranis = {"bulut": {}, "yerel": None}

def sahte_chat(provider, model, messages, max_tokens, temperature, tools=None, timeout=None):
    bulut.append((provider["id"], model, timeout))
    d = davranis["bulut"].get(model)
    if isinstance(d, Exception):
        raise d
    if d == "bos":
        return "", {}, []
    return f"bulut cevabi {model}", {}, []

def sahte_ollama(model, sistem, metin, b64, timeout):
    yerel.append((model, timeout, metin, b64))
    if isinstance(davranis["yerel"], Exception):
        raise davranis["yerel"]
    return "yerel cevap: yesil onay butonu"

m.chat_once = sahte_chat
m.ollama_gorsel_cagir = sahte_ollama

def calistir(args, bulut_d=None, yerel_d=None):
    bulut.clear(); yerel.clear()
    davranis["bulut"] = bulut_d or {}
    davranis["yerel"] = yerel_d
    return m.gorsel_incele({"dosya_yolu": str(src), "soru": "ne var?", **args})

# 2) varsayilan hibrit, bulut saglikli
r = calistir({})
assert r["mod"] == "hibrit" and (r["saglayici"], r["model"]) == GPT, r
assert r["yedek_kullanildi"] is False and not yerel, (r, yerel)
assert bulut == [("openrouter", "openai/gpt-4o-mini", 8.0)], bulut
assert isinstance(r["sure_ms"], int)
print("OK 2: varsayilan hibrit -> openrouter/gpt-4o-mini, 8 sn esik, yedek_kullanildi=False")

# 3) hibrit: bulut zaman asimi -> yerel
r = calistir({}, {GPT[1]: socket.timeout("timed out")})
assert (r["saglayici"], r["model"]) == YEREL and r["yedek_kullanildi"] is True, r
assert r["denenenler"][0]["model"] == GPT[1] and len(yerel) == 1, (r, yerel)
assert yerel[0][1] == 25.0, yerel
print("OK 3: hibritte bulut zaman asimi -> yerel ollama_yerel/qwen3-vl:8b-instruct (25 sn), yedek_kullanildi=True")

# 4) hibrit: bulut hata -> yerel
r = calistir({}, {GPT[1]: RuntimeError("HTTP 502")})
assert (r["saglayici"], r["model"]) == YEREL and r["yedek_kullanildi"] is True, r
print("OK 4: hibritte bulut hatasi -> yerel Ollama")

# 5) hibrit: bulut + yerel basarisiz -> bulut qwen
r = calistir({}, {GPT[1]: RuntimeError("502")}, RuntimeError("connection refused"))
assert (r["saglayici"], r["model"]) == QWEN and r["yedek_kullanildi"] is True, r
assert [d["saglayici"] for d in r["denenenler"]] == ["openrouter", "ollama_yerel"], r
assert bulut[-1][2] is None, bulut  # yedek bulut kisa esige bagli degil
print("OK 5: hibritte bulut ve yerel dustu -> bulut qwen3-vl yedegi")

# 6) mod=yerel
r = calistir({"mod": "yerel"})
assert r["mod"] == "yerel" and (r["saglayici"], r["model"]) == YEREL, r
assert not bulut and r["yedek_kullanildi"] is False, (bulut, r)
r = calistir({"mod": "yerel"}, yerel_d=RuntimeError("ollama kapali"))
assert (r["saglayici"], r["model"]) == GPT and r["yedek_kullanildi"] is True, r
assert bulut[0][2] is None, bulut
print("OK 6: mod=yerel once yerel Ollama; yerel duserse gpt-4o-mini")

# 7) mod=bulut yerel kullanmaz
r = calistir({"mod": "bulut"}, {GPT[1]: RuntimeError("502"), QWEN[1]: RuntimeError("503")})
assert (r["saglayici"], r["model"]) == NEMO and not yerel, (r, yerel)
assert bulut[0][2] is None, bulut
print("OK 7: mod=bulut sadece bulut zinciri (nemotron son yedek), yerel cagrilmadi")

# 8) gecersiz mod
try:
    calistir({"mod": "uzay"})
    raise AssertionError("gecersiz mod kabul edildi")
except ValueError as e:
    assert "mod" in str(e)
print("OK 8: gecersiz mod reddedildi")

# 9) gercek ollama_gorsel_cagir istek govdesi (http_json sahtelenir)
import importlib
mm = importlib.reload(m)
yakalanan = {}
def sahte_http(url, payload=None, headers=None, timeout=None):
    yakalanan.update(url=url, payload=payload, timeout=timeout)
    return {"message": {"content": " tamam "}}
mm.http_json = sahte_http
out = mm.ollama_gorsel_cagir("qwen3-vl:8b-instruct", "sistem", "soru", "QUJD", 25)
p = yakalanan["payload"]
assert out == " tamam " and yakalanan["url"].endswith("/api/chat") and yakalanan["timeout"] == 25
assert p["stream"] is False and p["keep_alive"] == "15m" and p["model"] == "qwen3-vl:8b-instruct"
assert p["messages"][1]["images"] == ["QUJD"] and p["messages"][1]["content"] == "soru"
print("OK 9: Ollama istegi /api/chat, stream=false, keep_alive=15m, images=[base64]")

# 10) izgara korunur: yerel cagriya giden metinde izgara talimati var
mm.GORSEL_KOK = tmp
gorulen = {}
def yerel2(model, sistem, metin, b64, timeout):
    gorulen.update(metin=metin, b64=b64)
    return "yerel"
mm.ollama_gorsel_cagir = yerel2
r = mm.gorsel_incele({"dosya_yolu": str(src), "mod": "yerel"})
assert r["izgara_dosya"].endswith("-grid.png") and "koordinat ızgarası çizilidir" in gorulen["metin"], r
assert not gorulen["b64"].startswith("data:"), "base64 oneki ayrilmamis"
import base64
assert base64.b64decode(gorulen["b64"])[:3] == b"\xff\xd8\xff", "JPEG degil"
print("OK 10: yerel cagri izgarali kopyayi ve izgara talimatini kullandi, ham base64 gonderildi")

# 11) yol guvenligi
try:
    mm.gorsel_incele({"dosya_yolu": "/etc/passwd", "mod": "yerel"})
    raise AssertionError("kok disi yol gecildi")
except ValueError:
    pass
print("OK 11: /tmp/voltran-ekran disi yol reddedildi")

# 12) beyin ekrani_incele mod iletir
import beyin_mcp as b
import etkilesim_araclari as ea
assert "mod" in b.ARACLAR["ekrani_incele"][3]["properties"]
giden = {}
class SahteYanit:
    def __init__(self, d): self.d = d
    def read(self, n=-1): return json.dumps(self.d).encode()
    def __enter__(self): return self
    def __exit__(self, *a): return False
def sahte_urlopen(req, timeout=None):
    giden.update(json.loads(req.data.decode()))
    return SahteYanit({"ok": True, "yanit": "Ekranda oyun var.", "mod": giden.get("mod", "hibrit"),
                       "saglayici": "ollama_yerel", "model": "qwen3-vl:8b-instruct",
                       "sure_ms": 4900, "yedek_kullanildi": False})
import urllib.request
eski = urllib.request.urlopen
urllib.request.urlopen = sahte_urlopen
beyin_src = Path("/tmp/voltran-ekran/hibrit-birim-test.png")
Image.new("RGB", (64, 64), (9, 9, 9)).save(beyin_src)
try:
    r = ea.tool_ekrani_incele({"dosya_yolu": str(beyin_src), "mod": "yerel"})
    assert giden.get("mod") == "yerel" and r["mod"] == "yerel" and r["yedek_kullanildi"] is False, (giden, r)
    giden.clear()
    r = ea.tool_ekrani_incele({"dosya_yolu": str(beyin_src)})
    assert "mod" not in giden, giden  # verilmezse model-mcp varsayilani (hibrit) gecerli
finally:
    urllib.request.urlopen = eski
    beyin_src.unlink(missing_ok=True)
print("OK 12: ekrani_incele mod=yerel iletti; mod verilmezse eski davranis")
print("TUM HIBRIT GORSEL TESTLERI GECTI")
