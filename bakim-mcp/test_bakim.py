#!/usr/bin/env python3
"""Bakim/ortak katman testleri (cevrimdisi)."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw
from ortak.durum_izleyici import DurumIzleyici, arac_cagrisi_dogrula
from ortak.sablon_tanima import sablon_bul, sablon_kaydet, sablon_listele
from ortak.koordinat import bolge_kirp, kirptan_orijinal
from ortak import rutinler, baglayicilar
tmp = Path(tempfile.mkdtemp())
# 1 sablon: ekrana buton ciz, kaydet, bul
ekran = tmp / "ekran.png"; im = Image.new("RGB", (800, 600), (30, 30, 30))
d = ImageDraw.Draw(im); d.rectangle([300, 200, 420, 260], fill=(200, 40, 40)); d.rectangle([320, 220, 400, 240], fill=(255,255,255)); d.ellipse([340,205,380,255], fill=(20,20,200)); im.save(ekran)
sablon_kaydet(ekran, "onar", 300, 200, 120, 60, dizin=tmp / "sablonlar")
assert sablon_listele(tmp / "sablonlar") == ["onar"]
r = sablon_bul(ekran, dizin=tmp / "sablonlar")
assert r and r["ad"] == "onar" and abs(r["x"] - 360) <= 3 and abs(r["y"] - 230) <= 3, r
print("OK1 sablon", r)
# 2 durum izleyici: ayni eylem+ekran -> strateji -> dur, checkpoint yuklenir
iz = DurumIzleyici(tmp / "cp.json", esik=2)
assert iz.kaydet({"eylem": "dokun", "x": 1}, ekran) == "devam"
assert iz.kaydet({"eylem": "dokun", "x": 1}, ekran) == "strateji_degistir"
assert iz.kaydet({"eylem": "dokun", "x": 1}, ekran) == "dur"
iz2 = DurumIzleyici.yukle(tmp / "cp.json"); assert iz2.adim == 3
ok, _ = arac_cagrisi_dogrula({"x": 1}, {"x": int}); assert ok
ok, hata = arac_cagrisi_dogrula({}, {"x": int}); assert not ok
print("OK2 durum izleyici + sema")
# 3 iki asamali koordinat
b = bolge_kirp(ekran, 360, 230)
assert Path(b["dosya"]).exists() and kirptan_orijinal(b["x0"], b["y0"], b["buyut"], 480, 480) == (360, 230)
print("OK3 bolge kirp", b["dosya"])
# 4 rutin vade
rutinler.DOSYA = tmp / "rutinler.json"
r1 = rutinler.ekle("ozet", "sabah ozeti", aralik_dakika=60)
assert rutinler.vadesi_gelenler(r1["olusturma"] + 3700)
rutinler.calisti_isaretle(r1["id"], r1["olusturma"] + 3700)
assert not rutinler.vadesi_gelenler(r1["olusturma"] + 3800)
print("OK4 rutin")
# 5 baglayici: taslak gondermez, telegram onaysiz gitmez
assert baglayicilar.taslak_hazirla("a@b.c", "k", "g")["taslak"]
assert "onay" in baglayicilar.telegram_bildir("merhaba")["hata"]
print("OK5 baglayici guvenligi, durum:", baglayicilar.durum()["not"])
print("TUM TESTLER GECTI")
