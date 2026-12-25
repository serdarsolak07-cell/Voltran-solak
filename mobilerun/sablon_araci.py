"""Sablon kaydetme/test araci (telefonsuz hazirlik).

Kullanim:
  mobilerun/.venv/bin/python mobilerun/sablon_araci.py listele
  mobilerun/.venv/bin/python mobilerun/sablon_araci.py kaydet EKRAN.png onar 100 200 120 60
  mobilerun/.venv/bin/python mobilerun/sablon_araci.py test EKRAN.png [ad] [esik]
  mobilerun/.venv/bin/python mobilerun/sablon_araci.py ornek-test

Kaydedilen sablonlar mobilerun/sablonlar/<ad>.png olur; otonom dongu
VLM'den once bunlari dener. Gercek buton sablonlari, telefon bagliyken
ekran goruntusunden ayni komutla kaydedilir.
"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ortak.sablon_tanima import sablon_bul, sablon_kaydet, sablon_listele

def main(argv):
    if not argv or argv[0] in ("-h", "--help", "yardim"):
        print(__doc__); return 0
    komut = argv[0]
    if komut == "listele":
        print(json.dumps(sablon_listele(), ensure_ascii=False)); return 0
    if komut == "kaydet" and len(argv) == 7:
        ekran, ad, x, y, g, h = argv[1], argv[2], *map(int, argv[3:7])
        if g <= 0 or h <= 0:
            print("HATA: genislik/yukseklik pozitif olmali"); return 2
        print(sablon_kaydet(ekran, ad, x, y, g, h)); return 0
    if komut == "test" and len(argv) >= 2:
        ad = argv[2] if len(argv) > 2 else None
        esik = float(argv[3]) if len(argv) > 3 else 0.85
        sonuc = sablon_bul(argv[1], ad=ad, esik=esik)
        print(json.dumps(sonuc, ensure_ascii=False))
        return 0 if sonuc else 1
    if komut == "ornek-test":
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as td:
            ekran = Path(td) / "ekran.png"
            im = Image.new("RGB", (800, 600), (30, 30, 40))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([300, 200, 420, 260], 12, fill=(40, 180, 90))
            d.text((335, 222), "ONAR", fill=(255, 255, 255))
            im.save(ekran)
            yol = sablon_kaydet(str(ekran), "ornek-onar", 300, 200, 120, 60, dizin=td)
            sonuc = sablon_bul(str(ekran), dizin=td)
            print(json.dumps({"kaydedildi": yol, "sonuc": sonuc}, ensure_ascii=False))
            return 0 if sonuc and sonuc["skor"] >= 0.99 else 1
    print(__doc__); return 2

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
