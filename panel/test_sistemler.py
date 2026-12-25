#!/usr/bin/env python3
"""Hazir Sistemler: ekle/sil/tara testleri (gecici dosyayla, canli listeye dokunmaz)."""
import importlib.util, os, pathlib, tempfile
os.environ["VOLTRAN_SISTEMLER_PATH"] = str(pathlib.Path(tempfile.mkdtemp()) / "sistemler.json")
spec = importlib.util.spec_from_file_location(
    "panel", pathlib.Path(__file__).with_name("panel.py"))
panel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)

# Ekle: porttan url turetme
k = panel.sistem_ekle({"name": "Benim Panelim", "port": 28180})
assert k["url"] == "http://127.0.0.1:28180" and k["id"].startswith("k-"), k
# Ekle: url'den port turetme + komut
k2 = panel.sistem_ekle({"name": "Ikinci", "url": "127.0.0.1:29090",
                        "command": "bash /tmp/x.sh"})
assert k2["port"] == 29090 and k2["url"].startswith("http://"), k2
# Ayni ad ikinci kez: id cakismaz
k3 = panel.sistem_ekle({"name": "Benim Panelim", "port": 28181})
assert k3["id"] != k["id"], k3
# Gecersizler
for kotu in ({"name": ""}, {"name": "X"}, {"name": "X", "url": "http://a b"}):
    try:
        panel.sistem_ekle(kotu); raise AssertionError(kotu)
    except ValueError:
        pass
# Durum listesinde kullanici sistemleri + kaynak
durum = panel.systems_status()
kullanici = [x for x in durum if x["kaynak"] == "kullanici"]
assert len(kullanici) == 3, kullanici
assert all(x["up"] is False for x in kullanici)
# Yerlesik: var olmayan yol+kapali port gizlenir
assert panel._yerlesik_var("yok-boyle", 1, ["bash", "/yok/boyle.sh"]) is False
# Sil
panel.sistem_sil(k3["id"])
assert len([x for x in panel.systems_status() if x["kaynak"] == "kullanici"]) == 2
try:
    panel.sistem_sil("spring"); raise AssertionError("yerlesik silindi")
except ValueError:
    pass
# Tarama (kuru): ekleme yapmaz, aday listesi doner, Voltran portlari yok
once = len(panel.kullanici_sistemleri())
sonuc = panel.sistemleri_tara(kuru=True)
assert len(panel.kullanici_sistemleri()) == once
assert all(not (3921 <= e["port"] <= 3943) and e["port"] != panel.PORT
           for e in sonuc["eklenen"]), sonuc["eklenen"]
assert isinstance(sonuc["adaylar"], list)
# HTML/JS: ekle formu + tara dugmesi var
for parca in ("Bilgisayarı tara ve ekle", "Kendi programını ekle",
              "scanSystems", "addSystem", "delSystem", "addCandidate"):
    assert parca in panel.HTML, parca
print("test_sistemler OK; kuru tarama eklenen-aday:", len(sonuc["eklenen"]),
      "masaüstü adayı:", len(sonuc["adaylar"]))
