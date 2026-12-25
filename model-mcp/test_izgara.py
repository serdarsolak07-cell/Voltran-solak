#!/usr/bin/env python3
"""Koordinat izgarasi birim testi (model-mcp izgara_ciz + gorsel_incele)."""
import hashlib
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_mcp as m
from PIL import Image

tmp = Path(tempfile.mkdtemp(dir="/tmp"))
src = tmp / "masaustu-test.png"
Image.new("RGB", (1920, 1080), (40, 120, 60)).save(src)
once = hashlib.sha256(src.read_bytes()).hexdigest()

grid = m.izgara_ciz(src)
assert grid.name == "masaustu-test-grid.png", grid
assert grid.exists() and grid != src
assert hashlib.sha256(src.read_bytes()).hexdigest() == once, "orijinal degisti"
with Image.open(grid) as g, Image.open(src) as o:
    assert g.size == o.size == (1920, 1080), (g.size, o.size)
    gp, op = g.convert("RGB"), o.convert("RGB")
    # 200 px cizgisi cizilmis, 300 px civarinda ana cizgi yok
    assert gp.getpixel((400, 500)) != op.getpixel((400, 500)), "x=400 cizgisi yok"
    assert gp.getpixel((800, 500)) != op.getpixel((800, 500)), "x=800 cizgisi yok"
    assert gp.getpixel((350, 500)) == op.getpixel((350, 500)), "gereksiz cizgi"
    # etiket zemini (koyu pill) ust kenarda x=200 civarinda
    koyu = [gp.getpixel((x, y)) for x in range(180, 222) for y in range(2, 24)]
    assert any(sum(p) < 60 for p in koyu), "etiket koyu zemini yok"
print("OK 1: izgara kopyasi olustu, boyut korundu, orijinal degismedi:", grid.name)

# gorsel_incele izgarali kopyayi modele gonderir ve izgara_dosya dondurur
GORSEL_KOK_ESKI = m.GORSEL_KOK
m.GORSEL_KOK = tmp
gonderilen = {}
def sahte_chat(provider, model, messages, max_tokens, temperature, tools=None, timeout=None):
    gonderilen["messages"] = messages
    return "El simgesi yaklasik (960, 540).", {}, []
m.chat_once = sahte_chat
m.api_key = lambda p: "test"
r = m.gorsel_incele({"dosya_yolu": str(src), "soru": "koordinat?"})
assert r["izgara_dosya"] and r["izgara_dosya"].endswith("-grid.png"), r
metin = gonderilen["messages"][1]["content"][0]["text"]
assert "1920x1080" in metin and "koordinat ızgarası çizilidir" in metin, metin
assert hashlib.sha256(src.read_bytes()).hexdigest() == once
print("OK 2: gorsel_incele izgarali kopyayi kullandi, prompt talimati ve boyut var")
print("TUM IZGARA TESTLERI GECTI")

