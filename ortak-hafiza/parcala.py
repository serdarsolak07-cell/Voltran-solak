# -*- coding: utf-8 -*-
# gelenler/ klasöründeki metin dosyalarını parçalayıp ortak hafızaya yazar.
# Kullanım: python3 parcala.py [dosya]  (dosyasız: gelenler/ içindeki .txt/.md hepsi)
# Parça boyutu 1000 karakter, örtüşme 150. İşlenen dosya gelenler/islenen/ altına taşınır.
# İçerik veridir; güvenlik taraması sunucu tarafında yapılır, reddedilen parça atlanır.
import json, os, sys, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
ADRES = "http://127.0.0.1:3925"
BOYUT, ORTUSME = 1000, 150

def sifre():
    try:
        return open(os.path.join(BASE, "panel-sifre.txt"), encoding="utf-8").read().strip()
    except Exception:
        return ""

def parcalar(metin):
    metin = metin.strip()
    if len(metin) <= BOYUT:
        return [metin] if metin else []
    sonuc, i = [], 0
    while i < len(metin):
        sonuc.append(metin[i:i + BOYUT])
        if i + BOYUT >= len(metin):
            break
        i += BOYUT - ORTUSME
    return sonuc

def yaz(icerik, kaynak_dosya, sira, toplam):
    govde = {"icerik": icerik, "katman": "orta", "kaynak": "parcala",
             "agac_yolu": "bilgi/gelenler", "etiketler": kaynak_dosya,
             "kavramlar": [kaynak_dosya]}
    req = urllib.request.Request(ADRES + "/api/yaz",
        data=json.dumps(govde, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json", "X-Panel-Sifre": sifre()})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return bool(json.loads(r.read().decode()).get("ok"))
    except Exception as e:
        print(f"  parça {sira}/{toplam} reddedildi/atlandı: {e}")
        return False

def isle(yol):
    metin = open(yol, encoding="utf-8", errors="replace").read()
    ps = parcalar(metin)
    ad = os.path.basename(yol)
    basarili = sum(1 for i, p in enumerate(ps, 1) if yaz(p, ad, i, len(ps)))
    print(f"{ad}: {basarili}/{len(ps)} parça yazıldı")
    return basarili

def main():
    if len(sys.argv) > 1:
        isle(sys.argv[1]); return
    gelenler = os.path.join(BASE, "gelenler")
    islenen = os.path.join(gelenler, "islenen")
    os.makedirs(islenen, exist_ok=True)
    for ad in sorted(os.listdir(gelenler)):
        yol = os.path.join(gelenler, ad)
        if os.path.isfile(yol) and ad.lower().endswith((".txt", ".md")) and ad != "OKU.txt":
            if isle(yol):
                os.rename(yol, os.path.join(islenen, ad))

if __name__ == "__main__":
    main()
