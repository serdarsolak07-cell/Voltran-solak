#!/usr/bin/env python3
"""Saglayici yonlendirme birim testi: arac cagrili istekte openrouter particle'a dusmez;
particle acikca secilirse calisir; beyin acik secimi korur."""
import sys
import urllib.error
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK.parent / "beyin-mcp"))
import model_mcp as m

m.api_key = lambda p: "test-anahtar"
ARACLAR = [{"type": "function", "function": {"name": "oyun_profili", "parameters": {"type": "object"}}}]
cagrilan = []

def sahte(hata_ilk=0):
    durum = {"n": 0}
    def f(provider, model, messages, max_tokens, temperature, tools=None):
        cagrilan.append((provider["id"], model or m.default_model(provider)))
        if provider["id"] == "openrouter" and durum["n"] < hata_ilk:
            durum["n"] += 1
            raise urllib.error.HTTPError("u", 503, "Service Unavailable", {}, None)
        if provider["id"] == "openrouter" and hata_ilk >= 99:
            raise urllib.error.HTTPError("u", 503, "Service Unavailable", {}, None)
        return "", {}, [{"id": "call_x", "type": "function",
                         "function": {"name": "oyun_profili", "arguments": "{}"}}]
    return f

m.time.sleep = lambda s: None

# 1) openrouter + yedek + araclar -> openrouter
cagrilan.clear(); m.chat_once = sahte()
r = m.tool_sohbet({"mesajlar": [{"role": "user", "content": "profil oku"}], "onay": True,
                   "saglayici": "openrouter", "yedek": True, "araclar": ARACLAR})
assert r["saglayici"] == "openrouter" and r["model"] == "deepseek/deepseek-chat", r
assert [c[0] for c in cagrilan] == ["openrouter"], cagrilan
print("OK 1: openrouter arac istegi openrouter/deepseek-chat ile cevaplandi")

# 2) openrouter gecici 503 -> bir kez tekrar, yine openrouter
cagrilan.clear(); m.chat_once = sahte(hata_ilk=1)
r = m.tool_sohbet({"mesajlar": [{"role": "user", "content": "x"}], "onay": True,
                   "saglayici": "openrouter", "yedek": True, "araclar": ARACLAR})
assert r["saglayici"] == "openrouter" and len(cagrilan) == 2, (r, cagrilan)
print("OK 2: gecici 503 sonrasi openrouter bir kez tekrar denendi")

# 3) openrouter surekli hata + yedek -> particle'a DUSMEZ
cagrilan.clear(); m.chat_once = sahte(hata_ilk=99)
try:
    r = m.tool_sohbet({"mesajlar": [{"role": "user", "content": "x"}], "onay": True,
                       "saglayici": "openrouter", "yedek": True, "araclar": ARACLAR})
except ValueError:
    r = None
assert "particle" not in [c[0] for c in cagrilan], cagrilan
assert r is None or r["saglayici"] != "particle"
print("OK 3: openrouter dustugunde arac istegi particle'a dusmedi; denenen:", [c[0] for c in cagrilan])

# 4) otomatik zincir (araclarla) particle icermez
z = m._sohbet_zinciri({"zincir": ["nvidia", "openrouter", "particle", "deepseek"], "araclar": ARACLAR})
assert "particle" not in [p["id"] for p in z], z
print("OK 4: otomatik arac zincirinden particle cikarildi")

# 5) particle acikca secilirse calisir
cagrilan.clear(); m.chat_once = sahte()
r = m.tool_sohbet({"mesajlar": [{"role": "user", "content": "x"}], "onay": True,
                   "saglayici": "particle", "araclar": ARACLAR})
assert r["saglayici"] == "particle" and r["model"] == "particle-ai/particle-1:free", r
print("OK 5: acikca secilen particle calisiyor")

# 6) arac olmayan istekte eski yedek davranisi (particle zincirde kalabilir)
z = m._sohbet_zinciri({"saglayici": "openrouter", "yedek": True})
assert "particle" in [p["id"] for p in z]
print("OK 6: arac olmayan istekte yedek zinciri degismedi")

# 7) akis yolu: openrouter + yedek + araclar, openrouter hata -> particle yok
cagrilan.clear()
def akis_sahte(provider, model, messages, max_tokens, temperature, tools=None):
    cagrilan.append((provider["id"], model or m.default_model(provider)))
    if provider["id"] == "openrouter":
        raise urllib.error.HTTPError("u", 502, "Bad Gateway", {}, None)
    yield ("metin", "tamam")
    yield ("son", {"kullanim": {}, "arac_cagrilari": []})
m._akis_saglayici = akis_sahte
olaylar = list(m.sohbet_akis({"mesajlar": [{"role": "user", "content": "x"}], "onay": True,
                              "saglayici": "openrouter", "yedek": True, "araclar": ARACLAR}))
idler = [c[0] for c in cagrilan]
assert idler.count("openrouter") == 2 and "particle" not in idler, idler
assert all(o.get("saglayici") != "particle" for o in olaylar), olaylar
print("OK 7: akista openrouter tekrar denendi, particle'a dusmedi; denenen:", idler)

# 8) beyin: acik secim korunur, otomatik rotasyonda particle atlanir
import beyin_mcp as b
o = {"provider": "openrouter", "provider_istenen": "openrouter", "saglayici": "openrouter"}
for _ in range(4):
    assert b.sonraki_saglayici(o) == "openrouter"
assert o["provider"] == "openrouter"
o2 = {"provider": "otomatik", "provider_istenen": "otomatik", "saglayici": "openrouter"}
assert b.sonraki_saglayici(o2) != "particle", o2
yakalanan = {}
def sahte_mcp(modul, tool, args, timeout=120, with_structured=False):
    yakalanan.update(args)
    return {"saglayici": args.get("saglayici"), "model": "deepseek/deepseek-chat", "cevap": "ok", "arac_cagrilari": []}
b.mcp_call = sahte_mcp
import os
os.environ["BEYIN_AKIS"] = "0"
b.model_cagir({"mesajlar": [], "provider": "particle", "provider_istenen": "openrouter", "saglayici": "particle"}, araclarla=True)
assert yakalanan.get("saglayici") == "openrouter" and yakalanan.get("yedek") is False, yakalanan
yakalanan.clear()
b.model_cagir({"mesajlar": [], "provider": "otomatik", "provider_istenen": "otomatik"}, araclarla=True)
assert "particle" not in yakalanan.get("zincir", []), yakalanan
yakalanan.clear()
b.model_cagir({"mesajlar": [], "provider": "particle", "provider_istenen": "particle"}, araclarla=True)
assert yakalanan.get("saglayici") == "particle", yakalanan
print("OK 8: beyin acik openrouter secimini korudu, otomatik zincirde particle yok, acik particle calisir")
print("TUM SAGLAYICI TESTLERI GECTI")

