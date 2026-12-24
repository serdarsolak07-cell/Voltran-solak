#!/usr/bin/env python3
import sys
sys.path.insert(0, ".")
import beyin_mcp as b
# onay kurallari
assert b.onay_gerekir_mi("kod_yaz", {"yol": "x"}, "onayli")
assert not b.onay_gerekir_mi("kod_yaz", {"yol": "x"}, "otomatik")
assert not b.onay_gerekir_mi("kod_listele", {}, "onayli")
# silme tam otomatikte bile sorulur
assert b.onay_gerekir_mi("kod_calistir", {"komut": "rm -rf x"}, "otomatik")
assert b.onay_gerekir_mi("kod_calistir", {"komut": "git reset --hard"}, "otomatik")
assert not b.onay_gerekir_mi("kod_calistir", {"komut": "mkdir -p x"}, "otomatik")
# metin protokolu
c = b.metin_arac_ayikla('```arac\n{"name":"kod_listele","arguments":{"yol":"."}}\n```')
assert c and c["name"] == "kod_listele"
assert b.metin_arac_ayikla("merhaba") is None
# maske
assert "***" in b.maske("Bearer abcdefghij")
# rpc
r = b.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
assert len(r["result"]["tools"]) == 5
print("OK 8 test")

# soru/eylem ayrimi: salt soru eylem degil, emir soru biciminde de eylem
assert not b.eylem_gorevi_mi("bu platformda neler yapabiliyorsun")
assert not b.eylem_gorevi_mi("neler yapabiliyorsun?")
assert not b.eylem_gorevi_mi("bu sistem nasil calisiyor?")
assert b.eylem_gorevi_mi("voltran-test icinde bir dosya olustur")
assert b.eylem_gorevi_mi("bir dosya oluşturur musun?")
assert b.eylem_gorevi_mi("1) a.txt yaz\n2) test et")
assert not b.arac_gerekli_mi("bu platformda neler yapabiliyorsun")
assert b.arac_gerekli_mi("notlar.md dosyasinin icinde ne var?")
# envanter sistem isteminde
for parca in ("422 skill", "107 plugin", "200 arac", "CALISTIRMAZ",
              "171 web sablonu", "3950", "DETAYLI RAPOR", "8795"):
    assert parca in b.SISTEM, parca
print("OK envanter/soru testleri")

# NVIDIA ilk sira + internet envanteri (2026-12-23)
assert b.SAGLAYICI_SIRA[0] == "nvidia"
assert b.SAGLAYICI_SIRA[1] == "openrouter"
for parca in ("INTERNET", "curl/wget", "git clone", "tarayici modulu HENUZ YOK",
              "web\n  arama araci"):
    assert parca in b.SISTEM, parca
# gorev_sil: sadece verilen oturum kaydi + gunluk satiri silinir
import json as _json, tempfile as _tf
from pathlib import Path as _P
with _tf.TemporaryDirectory() as _td:
    _gd = _P(_td) / "gorevler"; _gd.mkdir()
    (_gd / "aaaaaaaaaaaaaaaa.json").write_text("{}")
    (_gd / "bbbbbbbbbbbbbbbb.json").write_text("{}")
    _log = _P(_td) / "gunluk.jsonl"
    _log.write_text(_json.dumps({"oturum": "aaaaaaaaaaaaaaaa"}) + "\n"
                    + _json.dumps({"oturum": "bbbbbbbbbbbbbbbb"}) + "\n")
    _eski_gd, _eski_log = b.GOREV_DIR, b.LOG_PATH
    b.GOREV_DIR, b.LOG_PATH = _gd, _log
    try:
        _r = b.gorev_sil({"oturumlar": ["aaaaaaaaaaaaaaaa", "../kotu", "xyz"]})
    finally:
        b.GOREV_DIR, b.LOG_PATH = _eski_gd, _eski_log
    assert _r == {"ok": True, "oturum": 1, "dosya": 1, "gunluk_satiri": 1}, _r
    assert not (_gd / "aaaaaaaaaaaaaaaa.json").exists()
    assert (_gd / "bbbbbbbbbbbbbbbb.json").exists()
    assert "bbbbbbbbbbbbbbbb" in _log.read_text()
print("OK nvidia/internet/silme testleri")
