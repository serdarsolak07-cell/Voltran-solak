#!/usr/bin/env python3
"""Izole testler: gizli yol korumasi, coklu arac cagrisi, durdurma ve arka plan akisi."""
import collections, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import beyin_mcp as b

_td = tempfile.TemporaryDirectory()
b.GOREV_DIR = Path(_td.name) / "gorevler"
b.LOG_PATH = Path(_td.name) / "gunluk.jsonl"

# 1. Secret guard in beyin
for bad in ("Voltran/kod-mcp/config.json", "ortak-hafiza/config.json.yedek-spring",
            "ortak-hafiza/panel-sifre.txt", ".env", "model-mcp/.env.yedek-1",
            ".config/freefall/config.toml", "keys/server.pem", "id_rsa"):
    assert b.gizli_yol_mu(bad), bad
assert not b.gizli_yol_mu("Voltran/notlar.md")

# 2. Multi-tool-call in a single turn (all read-only, then mixed with approval)
cagrilan = []
tur = {"n": 0}
def sahte_mcp(modul, tool, args, timeout=120):
    cagrilan.append((tool, args.get("yol") or args.get("komut") or ""))
    if modul == "gozcu" and tool == "gozcu_incele":
        return {"bulgular": [], "ozet": {}}
    if modul == "model" and tool == "model_sohbet":
        tur["n"] += 1
        if tur["n"] == 1:
            return {
                "saglayici": "test", "model": "m", "cevap": "iki dosya okuyup yazacagim",
                "arac_cagrilari": [
                    {"id": "t1", "type": "function", "function": {"name": "kod_listele", "arguments": '{"yol":"."}'}},
                    {"id": "t2", "type": "function", "function": {"name": "kod_yaz", "arguments": '{"yol":"a.txt","icerik":"hi"}'}},
                    {"id": "t3", "type": "function", "function": {"name": "kod_listele", "arguments": '{"yol":"p"}'}},
                ],
            }
        return {"saglayici": "test", "model": "m", "cevap": "hepsi tamam", "arac_cagrilari": []}
    if tool in ("kod_listele", "kod_yaz"):
        return {"ok": True, "yol": args.get("yol", ".")}
    return {}

orig_mcp = b.mcp_call
b.mcp_call = sahte_mcp
try:
    # 2a: onayli modda t1 calisir, t2 (kod_yaz) onayda durur, t3 kuyrukta bekler
    r1 = b.gorev_baslat({"message": "a.txt yaz", "mod": "onayli"})
    assert r1["onay"] is not None, r1
    assert ("kod_listele", ".") in cagrilan
    assert not any(t == "kod_yaz" for t, _ in cagrilan)
    oid = r1["oturum"]
    assert len(b.OTURUMLAR[oid]["kuyruk"]) == 1 and b.OTURUMLAR[oid]["kuyruk"][0]["name"] == "kod_listele"
    # Onayla -> t2 calisir, sonra kuyruktaki t3 calisir, sonra model "hepsi tamam" doner
    r2 = b.onay_ver({"oturum": oid, "onay_id": r1["onay"]["id"], "karar": True})
    assert r2["onay"] is None and r2["reply"] == "hepsi tamam", r2
    assert [t for t, _ in cagrilan if t in ("kod_listele", "kod_yaz")] == ["kod_listele", "kod_yaz", "kod_listele"], cagrilan

    # 2b: otomatik modda hepsi tek turda sirayla calisir
    cagrilan.clear(); tur["n"] = 0
    r3 = b.gorev_baslat({"message": "a.txt yaz", "mod": "otomatik"})
    assert r3["onay"] is None and r3["reply"] == "hepsi tamam"
    assert [t for t, _ in cagrilan if t in ("kod_listele", "kod_yaz")] == ["kod_listele", "kod_yaz", "kod_listele"]

    # 2c: secret read blocked right in beyin_mcp
    o_sec = {"id": "sec0000000000001", "mesajlar": [], "adimlar": [], "komutlar": [],
             "hatalar": collections.Counter(), "bekleyen": None, "kuyruk": [], "durum": "calisiyor", "mod": "otomatik", "zaman": 0}
    try:
        b.arac_calistir(o_sec, {"id": "s1", "name": "kod_dosya_oku", "arguments": {"yol": "Voltran/kod-mcp/config.json"}})
        raise AssertionError("gizli dosya engellenmedi")
    except ValueError as e:
        assert "gizli" in str(e)

    # 3. Async start + poll + durdur
    def yavas_mcp(modul, tool, args, timeout=120):
        if modul == "model" and tool == "model_sohbet":
            time.sleep(0.15)
            return {"saglayici": "test", "model": "m", "cevap": "bitti", "arac_cagrilari": []}
        return {}
    b.mcp_call = yavas_mcp
    st = b.gorev_baslat_arka({"message": "merhaba", "mod": "onayli"})
    assert st["durum"] == "calisiyor"
    d = b.gorev_durdur({"oturum": st["oturum"]})
    assert d["ok"] and d["durum"] == "durduruldu"
    time.sleep(0.25)
    dur = b.gorev_durum(st["oturum"])
    assert dur["bitti"] and dur["durum"] == "durduruldu"
    assert dur["sonuc"]["devam_edilebilir"] is True
finally:
    b.mcp_call = orig_mcp

print("OK coklu arac + gizli yol + durdurma testleri")
