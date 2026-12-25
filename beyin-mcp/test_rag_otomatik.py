#!/usr/bin/env python3
"""Tur basi otomatik Ortak Hafiza RAG enjeksiyonu testleri (sahte mcp_call, aga cikmaz)."""
import sys, time, socket
import beyin_mcp as b

GECEN = 0
def ok(ad):
    global GECEN
    GECEN += 1
    print("OK", ad)

SAHTE = {
    "cekirdek": {"icerik": "Serdar cekirdek bilgisi"},
    "sonuclar": [
        {"id": 340, "agac_yolu": "projeler/voltran/gelistirme-eksikler", "icerik": "VOLTRAN GELISTIRME EKSIKLER OpenCV"},
        {"id": 341, "agac_yolu": "projeler/voltran/otonom-oyun-dongusu", "icerik": "OTONOM OYUN DONGUSU token: gizliDeger123"},
    ],
    "bag_yoluyla": [],
    "anlam_yoluyla": [
        {"id": 13, "agac_yolu": "x", "icerik": "alakasiz dusuk", "anlam_skoru": 0.41},
        {"id": 99, "agac_yolu": "y", "icerik": "yakin anlam", "anlam_skoru": 0.70},
    ],
}
cagrilar = []
def sahte_mcp(modul, tool, args, timeout=120):
    cagrilar.append((modul, tool, dict(args), timeout))
    if modul == "hafiza" and tool == "hafiza_sor":
        return SAHTE
    if modul == "gozcu":
        return {"bulgular": [], "ozet": {}}
    return {}

orij_mcp, orij_ders, orij_dongu = b.mcp_call, b.dersleri_getir, b.dongu
b.mcp_call = sahte_mcp
b.dersleri_getir = lambda g: []
b.dongu = lambda o: {"reply": "tamam", "onay": None}
try:
    # 1. Yeni kullanici mesajinda RAG baglama eklenir
    o, _ = b._oturum_olustur({"message": "Voltran gelistirme eksikleri neler?"})
    rag = [m for m in o["mesajlar"] if m["role"] == "system" and m["content"].startswith(b.RAG_ISARET)]
    assert len(rag) == 1, rag
    assert "Serdar cekirdek bilgisi" in rag[0]["content"]
    assert "#340" in rag[0]["content"] and "#341" in rag[0]["content"]
    assert o["mesajlar"][-1] == {"role": "user", "content": "Voltran gelistirme eksikleri neler?"}
    assert o["rag"]["eklendi"] and 340 in o["rag"]["kayitlar"]
    sor = [c for c in cagrilar if c[1] == "hafiza_sor"]
    assert sor and sor[-1][2]["sorgu"] == "Voltran gelistirme eksikleri neler?"
    assert sor[-1][3] <= 3.0, sor[-1][3]
    ok("1: tur basinda RAG sorgusu yapildi, cekirdek + kayitlar baglama eklendi, timeout <= 3 sn")

    # 2. Dusuk benzerlikli anlam sonucu alinmaz, yuksek olan alinir (sonuc < 3 ise)
    assert "#13" not in rag[0]["content"] and "#99" in rag[0]["content"]
    ok("2: anlam yoluyla gelen alakasiz kayitlar elendi")

    # 3. Gizli deger maskelenir
    assert "gizliDeger123" not in rag[0]["content"]
    ok("3: RAG baglaminda token benzeri deger maskelendi")

    # 4. Sistem talimatinda surekli RAG kurali var
    sist = o["mesajlar"][0]["content"]
    assert "SUREKLI RAG KURALI" in sist and "hafiza_yaz" in sist and "hafiza_sor" in sist
    ok("4: sistem talimatinda surekli RAG kurali var")

    # 5. Hata olursa sohbet bloklanmaz
    def hatali(modul, tool, args, timeout=120):
        if modul == "hafiza":
            raise ConnectionRefusedError("kapali")
        return {}
    b.mcp_call = hatali
    o2, _ = b._oturum_olustur({"message": "merhaba"})
    assert not [m for m in o2["mesajlar"] if str(m.get("content")).startswith(b.RAG_ISARET)]
    assert o2["rag"]["eklendi"] is False
    ok("5: Ortak Hafiza hatasinda RAG atlandi, oturum olustu")

    # 6. Zaman asimi: yavas cevap timeout ile kesilir, sure sinirli
    def yavas(modul, tool, args, timeout=120):
        if modul == "hafiza":
            time.sleep(min(timeout, 0.3))
            raise socket.timeout("zaman asimi")
        return {}
    b.mcp_call = yavas
    t0 = time.time()
    o3, _ = b._oturum_olustur({"message": "merhaba"})
    assert time.time() - t0 < 2.0
    assert o3["rag"]["eklendi"] is False
    ok("6: zaman asiminda RAG atlandi, oturum olustu")

    # 7. Bozuk cevap
    b.mcp_call = lambda modul, tool, args, timeout=120: {"metin": "bozuk json"} if modul == "hafiza" else {}
    assert b.rag_baglami_getir("x") == (None, [])
    b.mcp_call = lambda modul, tool, args, timeout=120: ["liste"] if modul == "hafiza" else {}
    assert b.rag_baglami_getir("x") == (None, [])
    ok("7: bozuk RAG cevabi sessizce atlandi")

    # 8. Devam turunda RAG yeniden sorgulanir ve tekrarlanmaz
    b.mcp_call = sahte_mcp
    o4, _ = b._oturum_olustur({"message": "otonom oyun dongusu"})
    o4["durum"] = "yarim"
    b.kaydet(o4)
    b._devam_hazirla({"oturum": o4["id"]})
    b._devam_hazirla({"oturum": o4["id"]})
    rag4 = [m for m in o4["mesajlar"] if m["role"] == "system" and str(m["content"]).startswith(b.RAG_ISARET)]
    assert len(rag4) == 1, len(rag4)
    assert [c for c in cagrilar if c[1] == "hafiza_sor"][-1][2]["sorgu"] == "otonom oyun dongusu"
    ok("8: devam turunda RAG yenilendi, tek kopya kaldi")
finally:
    b.mcp_call, b.dersleri_getir, b.dongu = orij_mcp, orij_ders, orij_dongu

print(f"TUM RAG TESTLERI GECTI ({GECEN}/8)")

