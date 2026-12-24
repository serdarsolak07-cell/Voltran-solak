#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ortak Hafıza MCP stdio sunucusu (v1, standart kütüphane).
Aletler: hafiza_yaz, hafiza_sor, hafiza_kavram, hafiza_cekirdek, hafiza_gecmis, hafiza_geri_al,
         hafiza_ders_yaz, hafiza_ders_sor
Çalıştırma: python3 mcp_hafiza.py  (MCP istemcisi stdio ile bağlanır)"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hafiza

ALETLER = [
    {"name": "hafiza_yaz",
     "description": "Ortak hafızaya kayıt yazar. katman: kisa/orta/sonsuz. "
                    "kaynak: yazan sistemin adı. agac_yolu: örn. projeler/bukalemun",
     "inputSchema": {"type": "object",
                     "properties": {
                         "icerik": {"type": "string"},
                         "katman": {"type": "string", "enum": ["kisa", "orta", "sonsuz"]},
                         "kaynak": {"type": "string"},
                         "agac_yolu": {"type": "string"},
                         "etiketler": {"type": "string"},
                         "kavramlar": {"type": "array", "items": {"type": "string"}}},
                     "required": ["icerik"]}},
    {"name": "hafiza_sor",
     "description": "Ortak hafızada arama yapar (tam metin + kavram bağları).",
     "inputSchema": {"type": "object",
                     "properties": {
                         "sorgu": {"type": "string"},
                         "katman": {"type": "string"},
                         "kaynak": {"type": "string"},
                         "dal": {"type": "string"}},
                     "required": ["sorgu"]}},
    {"name": "hafiza_kavram",
     "description": "Bir kavramın bağlı olduğu kavramları getirir.",
     "inputSchema": {"type": "object",
                     "properties": {"ad": {"type": "string"}},
                     "required": ["ad"]}},
    {"name": "hafiza_cekirdek",
     "description": "Çekirdek bloğu okur; icerik verilirse yazar (sınır aşılırsa uyarı). "
                    "Çekirdek blok her sorguda otomatik döner.",
     "inputSchema": {"type": "object",
                     "properties": {
                         "icerik": {"type": "string"},
                         "kaynak": {"type": "string"},
                         "zorla": {"type": "boolean"}}}},
    {"name": "hafiza_gecmis",
     "description": "Sürüm geçmişini listeler (yazma/güncelleme/silme, eski/yeni değer).",
     "inputSchema": {"type": "object",
                     "properties": {
                         "limit": {"type": "integer"},
                         "kayit_id": {"type": "integer"}}}},
    {"name": "hafiza_geri_al",
     "description": "Bir geçmiş işlemini geri alır; gecmis_id yoksa son işlemi.",
     "inputSchema": {"type": "object",
                     "properties": {
                         "gecmis_id": {"type": "integer"},
                         "kaynak": {"type": "string"}}}},
    {"name": "hafiza_ders_yaz",
     "description": "Kod hatasindan ders yazar: hata+sebep+duzeltme+test zorunlu. "
                    "Ayni hata tekrar yazilirsa tekrar sayaci artar; gizli degerler silinir.",
     "inputSchema": {"type": "object",
                     "properties": {
                         "hata": {"type": "string"},
                         "sebep": {"type": "string"},
                         "duzeltme": {"type": "string"},
                         "test": {"type": "string"},
                         "alan": {"type": "string"},
                         "kaynak": {"type": "string"},
                         "etiketler": {"type": "string"},
                         "kavramlar": {"type": "array", "items": {"type": "string"}}},
                     "required": ["hata", "sebep", "duzeltme", "test"]}},
    {"name": "hafiza_ders_sor",
     "description": "Ise baslamadan once ilgili hata derslerini getirir.",
     "inputSchema": {"type": "object",
                     "properties": {
                         "sorgu": {"type": "string"},
                         "alan": {"type": "string"},
                         "limit": {"type": "integer"}}}},
]


def cevap(mid, sonuc):
    print(json.dumps({"jsonrpc": "2.0", "id": mid, "result": sonuc},
                     ensure_ascii=False), flush=True)


def main():
    hafiza.init_db()
    for satir in sys.stdin:
        satir = satir.strip()
        if not satir:
            continue
        try:
            istek = json.loads(satir)
        except Exception:
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32700, "message": "ayrıştırma hatası"}},
                             ensure_ascii=False), flush=True)
            continue
        if not isinstance(istek, dict):
            continue
        yontem = istek.get("method", "")
        mid = istek.get("id")
        params = istek.get("params") or {}
        if yontem == "initialize":
            istenen = params.get("protocolVersion", "2024-11-05")
            cevap(mid, {"protocolVersion": istenen if istenen in hafiza.MCP_PROTOKOLLER else "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "ortak-hafiza", "version": hafiza.SURUM}})
        elif yontem == "notifications/initialized" or yontem.startswith("notifications/"):
            continue
        elif yontem == "ping":
            cevap(mid, {})
        elif yontem == "tools/list":
            cevap(mid, {"tools": ALETLER})
        elif yontem == "tools/call":
            ad = params.get("name")
            arg = params.get("arguments") or {}
            if not isinstance(arg, dict):
                arg = {}
            hata = False
            try:
                if ad == "hafiza_yaz":
                    kid = hafiza.yaz(arg.get("icerik", ""), arg.get("katman", "kisa"),
                                     arg.get("kaynak", "mcp"), arg.get("agac_yolu", "genel"),
                                     arg.get("etiketler", ""), arg.get("kavramlar"))
                    metin = json.dumps({"ok": True, "id": kid}, ensure_ascii=False)
                elif ad == "hafiza_sor":
                    metin = json.dumps(hafiza.ara(arg.get("sorgu", ""), arg.get("katman"),
                                       arg.get("kaynak"), arg.get("dal")), ensure_ascii=False)
                elif ad == "hafiza_kavram":
                    metin = json.dumps({"kavram": arg.get("ad"),
                                        "komsular": hafiza.kavram_komsulari(arg.get("ad", ""))},
                                       ensure_ascii=False)
                elif ad == "hafiza_cekirdek":
                    if arg.get("icerik") is not None:
                        metin = json.dumps(hafiza.cekirdek_yaz(
                            arg["icerik"], arg.get("kaynak", "mcp"),
                            bool(arg.get("zorla"))), ensure_ascii=False)
                    else:
                        metin = json.dumps(hafiza.cekirdek_oku(), ensure_ascii=False)
                elif ad == "hafiza_gecmis":
                    metin = json.dumps(hafiza.gecmis_liste(
                        int(arg.get("limit") or 20), arg.get("kayit_id")),
                        ensure_ascii=False)
                elif ad == "hafiza_geri_al":
                    metin = json.dumps(hafiza.geri_al(
                        arg.get("gecmis_id"), arg.get("kaynak", "mcp")),
                        ensure_ascii=False)
                elif ad == "hafiza_ders_yaz":
                    metin = json.dumps(hafiza.ders_yaz(
                        arg.get("hata", ""), arg.get("sebep", ""),
                        arg.get("duzeltme", ""), arg.get("test", ""),
                        arg.get("alan", "genel"), arg.get("kaynak", "mcp"),
                        arg.get("etiketler", ""), arg.get("kavramlar")),
                        ensure_ascii=False)
                elif ad == "hafiza_ders_sor":
                    metin = json.dumps(hafiza.ders_sor(
                        arg.get("sorgu", ""), arg.get("alan"),
                        arg.get("limit") or 20), ensure_ascii=False)
                else:
                    hata = True
                    metin = json.dumps({"ok": False, "hata": "bilinmeyen alet"},
                                       ensure_ascii=False)
            except Exception as e:
                hata = True
                metin = json.dumps({"ok": False, "hata": str(e)}, ensure_ascii=False)
            cevap(mid, {"content": [{"type": "text", "text": metin}], "isError": hata})
        elif mid is not None:
            print(json.dumps({"jsonrpc": "2.0", "id": mid,
                              "error": {"code": -32601, "message": "yöntem yok"}},
                             ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
