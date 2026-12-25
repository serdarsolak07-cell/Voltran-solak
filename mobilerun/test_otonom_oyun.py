#!/usr/bin/env python3
"""otonom_oyun.py icin tamamen cevrimdisi birim testleri.

Hicbir canli telefon, mobil-mcp, model-mcp veya ag cagrisi yapilmaz:
sahte (mock) istemci kullanilir ve urllib ag cagrilari test boyunca engellenir.
Calistirma (Voltran klasorunden):
  mobilerun/.venv/bin/python -m unittest mobilerun/test_otonom_oyun.py
"""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.request
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import otonom_oyun as oo  # noqa: E402

OYUN = "com.more.lastshelter.gp"
T3 = chr(96) * 3


def _ag_yasak(*a, **k):
    raise AssertionError("Test sirasinda ag cagrisi yapildi!")


def png_yaz(yol, renk, boyut=(108, 246), nokta=None):
    from PIL import Image
    im = Image.new("RGB", boyut, renk)
    if nokta:
        for (x, y) in nokta:
            im.putpixel((x, y), (255, 255, 255))
    im.save(yol)


class SahteIstemci:
    """mobil-mcp ve model-mcp yerine gecen sahte istemci."""

    def __init__(self, ekranlar, kararlar, dokun_hatasi=None):
        self.ekranlar = list(ekranlar)
        self.kararlar = list(kararlar)
        self.mobil_cagrilar = []
        self.model_cagrilar = []
        self.dokun_hatasi = dokun_hatasi

    def mobil_arac(self, ad, args):
        self.mobil_cagrilar.append((ad, dict(args)))
        if ad == "telefon_ekran":
            e = self.ekranlar.pop(0) if len(self.ekranlar) > 1 else self.ekranlar[0]
            return dict(e)
        if ad in ("telefon_dokun", "telefon_kaydir"):
            if self.dokun_hatasi:
                raise RuntimeError(self.dokun_hatasi)
            return {"ok": True}
        raise AssertionError("beklenmeyen arac: " + ad)

    def gorsel_incele(self, dosya_yolu, soru, mod):
        self.model_cagrilar.append({"dosya_yolu": dosya_yolu, "soru": soru, "mod": mod})
        k = self.kararlar.pop(0) if len(self.kararlar) > 1 else self.kararlar[0]
        if isinstance(k, Exception):
            raise k
        return {"ok": True, "yanit": k, "saglayici": "sahte", "model": "sahte-vl", "sure_ms": 12}

    def eylemler(self):
        return [c for c in self.mobil_cagrilar if c[0] in ("telefon_dokun", "telefon_kaydir")]


def ekran(yol, paket=OYUN, finansal=False, w=1080, h=2460):
    return {"ok": True, "dosya_yolu": yol, "genislik": w, "yukseklik": h,
            "ondeki_uygulama": paket, "finansal_ekran": finansal, "hizli": True}


def karar(eylem="dokun", x=540, y=1200, x2=0, y2=0, neden="gorev dugmesi", finansal=False):
    return json.dumps({"eylem": eylem, "x": x, "y": y, "x2": x2, "y2": y2,
                       "neden": neden, "finansal": finansal}, ensure_ascii=False)


class Temel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.p = [os.path.join(self.d, "e%d.png" % i) for i in range(6)]
        renkler = [(10, 10, 10), (200, 30, 30), (30, 200, 30), (30, 30, 200), (220, 220, 20), (20, 220, 220)]
        for yol, r in zip(self.p, renkler):
            png_yaz(yol, r)
        self.dur = os.path.join(self.d, "dur")
        self.log = os.path.join(self.d, "log.txt")
        self.yama = mock.patch.object(urllib.request, "urlopen", _ag_yasak)
        self.yama.start()
        oo._DUR["istendi"] = False
        oo._DUR["sinyal"] = None

    def tearDown(self):
        self.yama.stop()
        self.tmp.cleanup()

    def calistir(self, istemci, *ek):
        argv = ["--bekle", "0", "--dur-dosyasi", self.dur, "--log", self.log, *ek]
        with redirect_stdout(io.StringIO()) as cikti:
            kod = oo.main(argv, istemci=istemci)
        with open(self.log, encoding="utf-8") as f:
            return kod, cikti.getvalue() + f.read()


class TestJsonAyristirma(Temel):
    def test_duz_json(self):
        d = oo.json_karar_ayikla(karar(x=100, y=200))
        self.assertEqual(d["eylem"], "dokun")
        self.assertEqual((d["x"], d["y"]), (100, 200))

    def test_markdown_kod_blogu(self):
        metin = "Kararim:\n" + T3 + "json\n" + karar(eylem="kaydir", x2=500, y2=900) + "\n" + T3 + "\n"
        d = oo.json_karar_ayikla(metin)
        self.assertEqual(d["eylem"], "kaydir")
        self.assertEqual((d["x2"], d["y2"]), (500, 900))

    def test_metin_icinde_json(self):
        d = oo.json_karar_ayikla("Ekranda gorev var. " + karar(neden="devam {butonu}") + " Bitti.")
        self.assertEqual(d["neden"], "devam {butonu}")

    def test_bozuk_json(self):
        for bozuk in ('{"eylem": "dokun", "x": 10, "y": ', "dokun 100 200", "", None,
                      '{"x": 1, "y": 2}', "{eylem: dokun}"):
            self.assertIsNone(oo.json_karar_ayikla(bozuk), bozuk)

    def test_bozuk_json_dokunmaz_ve_durur(self):
        ist = SahteIstemci([ekran(self.p[0]), ekran(self.p[1]), ekran(self.p[2]), ekran(self.p[3])],
                           ['{"eylem": "dokun", "x": 5'])
        kod, log = self.calistir(ist)
        self.assertEqual(ist.eylemler(), [])
        self.assertIn("GUVENLI HATA", log)
        self.assertIn("gecerli JSON", log)


class TestSertGuvenlik(Temel):
    def test_finansal_ekran_aninda_durur(self):
        ist = SahteIstemci([ekran(self.p[0], finansal=True)], [karar()])
        kod, log = self.calistir(ist)
        self.assertEqual(kod, 0)
        self.assertEqual(ist.model_cagrilar, [])
        self.assertEqual(ist.eylemler(), [])
        self.assertIn("finansal ekran", log)

    def test_yanlis_on_plan_uygulamasi_durur(self):
        ist = SahteIstemci([ekran(self.p[0], paket="com.android.launcher")], [karar()])
        kod, log = self.calistir(ist)
        self.assertEqual(ist.model_cagrilar, [])
        self.assertEqual(ist.eylemler(), [])
        self.assertIn("oyundan cikilmis", log)

    def test_hizli_ekran_parametreleri(self):
        ist = SahteIstemci([ekran(self.p[0])], [karar(eylem="dur")])
        self.calistir(ist)
        self.assertEqual(ist.mobil_cagrilar[0], ("telefon_ekran", {"hizli": True, "resim_ekle": False}))
        self.assertEqual(ist.model_cagrilar[0]["mod"], "hibrit")
        self.assertIn("KESIN YASAK", ist.model_cagrilar[0]["soru"])


class TestModelGuvenlik(Temel):
    def test_model_finansal_true_dokunmaz(self):
        ist = SahteIstemci([ekran(self.p[0])], [karar(finansal=True, neden="teklif penceresi")])
        kod, log = self.calistir(ist)
        self.assertEqual(ist.eylemler(), [])
        self.assertIn("finansal=true", log)

    def test_model_dur_dokunmaz(self):
        ist = SahteIstemci([ekran(self.p[0])], [karar(eylem="dur", neden="bitti")])
        kod, log = self.calistir(ist)
        self.assertEqual(ist.eylemler(), [])
        self.assertIn("model dur dedi", log)

    def test_yasakli_kelime_dokunmaz(self):
        for neden in ("Satın al dugmesine bas", "elmas harca", "Şimdi Tamamla", "Google Play acildi",
                      "magaza", "Mağaza", "kredi kart", "banka", "paket al", "ödeme ekrani"):
            ist = SahteIstemci([ekran(self.p[0])], [karar(neden=neden)])
            kod, log = self.calistir(ist)
            self.assertEqual(ist.eylemler(), [], neden)
            self.assertIn("yasakli finansal kelime", log, neden)

    def test_mobil_sert_engel_durdurur(self):
        ist = SahteIstemci([ekran(self.p[0])], [karar()],
                           dokun_hatasi="SERT ENGEL (finansal/ucretli islem): x")
        kod, log = self.calistir(ist)
        self.assertIn("sert finansal engeli", log)


class TestKoordinat(Temel):
    def test_durum_cubugu_reddedilir(self):
        ist = SahteIstemci([ekran(self.p[0]), ekran(self.p[1]), ekran(self.p[2]), ekran(self.p[3])],
                           [karar(x=500, y=40)])
        kod, log = self.calistir(ist)
        self.assertEqual(ist.eylemler(), [])
        self.assertIn("durum cubugu", log)

    def test_ekran_disi_reddedilir(self):
        for x, y in ((1200, 500), (-1, 500), (500, 2500)):
            self.assertFalse(oo.koordinat_guvenli_mi(x, y, 1080, 2460)[0])
        self.assertTrue(oo.koordinat_guvenli_mi(0, 80, 1080, 2460)[0])
        self.assertFalse(oo.koordinat_guvenli_mi(None, 500, 1080, 2460)[0])

    def test_kaydir_bitis_noktasi_da_kontrol_edilir(self):
        ist = SahteIstemci([ekran(self.p[0]), ekran(self.p[1]), ekran(self.p[2]), ekran(self.p[3])],
                           [karar(eylem="kaydir", x=500, y=1500, x2=500, y2=20)])
        kod, log = self.calistir(ist)
        self.assertEqual(ist.eylemler(), [])


class TestDurdurmaVeTakilma(Temel):
    def test_durdurma_dosyasi_ile_temiz_durur(self):
        open(self.dur, "w").close()
        ist = SahteIstemci([ekran(self.p[0])], [karar()])
        kod, log = self.calistir(ist)
        self.assertEqual(kod, 0)
        self.assertEqual(ist.mobil_cagrilar, [])
        self.assertIn("durdurma dosyasi", log)

    def test_varsayilan_dur_dosyasi(self):
        self.assertEqual(oo.argumanlar([]).dur_dosyasi, "/tmp/voltran-otonom-dur")

    def test_sinyal_ile_temiz_cikis(self):
        oo._sinyal_yakala(15, None)
        ist = SahteIstemci([ekran(self.p[0])], [karar()])
        kod, log = self.calistir(ist)
        self.assertEqual(kod, 0)
        self.assertEqual(ist.mobil_cagrilar, [])
        self.assertIn("sinyal", log)

    def test_uc_ayni_ekranda_takilma(self):
        # ayni icerikli farkli dosyalar (ayni hash)
        kopya = os.path.join(self.d, "kopya.png")
        with open(self.p[0], "rb") as f:
            veri = f.read()
        with open(kopya, "wb") as f:
            f.write(veri)
        ist = SahteIstemci([ekran(self.p[0]), ekran(kopya), ekran(self.p[0]), ekran(kopya)], [karar()])
        kod, log = self.calistir(ist)
        self.assertEqual(kod, 0)
        self.assertIn("takilma", log)
        self.assertEqual(len(ist.eylemler()), 2)  # 3. ayni ekranda dokunmadan durur

    def test_kucuk_piksel_farki_ayni_sayilir(self):
        a = os.path.join(self.d, "a.png")
        b = os.path.join(self.d, "b.png")
        png_yaz(a, (50, 50, 50))
        png_yaz(b, (50, 50, 50), nokta=[(3, 3), (4, 4)])  # <%1,5 fark, hash farkli
        c = os.path.join(self.d, "c.png")
        png_yaz(c, (250, 10, 10))
        self.assertTrue(oo.ekran_ayni_mi(a, b))
        self.assertFalse(oo.ekran_ayni_mi(a, c))

    def test_pillow_yoksa_hash_yedegi(self):
        a = os.path.join(self.d, "a.bin")
        b = os.path.join(self.d, "b.bin")
        open(a, "wb").write(b"ayni")
        open(b, "wb").write(b"farkli-icerik")
        with mock.patch.dict(sys.modules, {"PIL": None}):
            self.assertTrue(oo.ekran_ayni_mi(a, a))
            self.assertFalse(oo.ekran_ayni_mi(a, b))


class TestAkis(Temel):
    def test_normal_iki_adim_dokun_sonra_dur(self):
        ist = SahteIstemci([ekran(self.p[0]), ekran(self.p[1])],
                           [karar(x=540, y=1300, neden="gorev dugmesi"), karar(eylem="dur", neden="bolum bitti")])
        kod, log = self.calistir(ist)
        self.assertEqual(kod, 0)
        self.assertEqual(ist.eylemler(), [("telefon_dokun", {"x": 540, "y": 1300})])
        self.assertIn("model dur dedi", log)
        self.assertIn("sahte/sahte-vl", log)
        self.assertIn("sure_ms=12", log)

    def test_kaydir_akisi(self):
        ist = SahteIstemci([ekran(self.p[0]), ekran(self.p[1])],
                           [karar(eylem="kaydir", x=540, y=1600, x2=540, y2=800), karar(eylem="dur")])
        self.calistir(ist)
        self.assertEqual(ist.eylemler(), [("telefon_kaydir", {"x1": 540, "y1": 1600, "x2": 540, "y2": 800})])

    def test_kuru_calistir_dokunmaz(self):
        ist = SahteIstemci([ekran(self.p[0]), ekran(self.p[1])],
                           [karar(x=540, y=1300), karar(eylem="dur")])
        kod, log = self.calistir(ist, "--kuru-calistir")
        self.assertEqual(kod, 0)
        self.assertEqual(ist.eylemler(), [])
        self.assertEqual(len(ist.model_cagrilar), 2)
        self.assertIn("KURU CALISTIRMA", log)

    def test_max_adim(self):
        ist = SahteIstemci([ekran(self.p[i]) for i in range(6)], [karar()])
        kod, log = self.calistir(ist, "--max-adim", "4")
        self.assertEqual(len(ist.eylemler()), 4)
        self.assertIn("max-adim", log)

    def test_mod_secimi(self):
        ist = SahteIstemci([ekran(self.p[0])], [karar(eylem="dur")])
        self.calistir(ist, "--mod", "yerel")
        self.assertEqual(ist.model_cagrilar[0]["mod"], "yerel")


if __name__ == "__main__":
    unittest.main()
