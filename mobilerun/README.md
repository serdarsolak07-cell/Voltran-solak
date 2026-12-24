# mobil-mcp — Mobilerun tabanlı telefon kontrolü (Voltran Solak)

- Mobilerun 1.0.0 (droidrun/mobilerun, MIT) bu klasörde izole ortamda: `.venv` (Python 3.12).
- Mobilerun'un kendi MCP'si (`mobilerun mcp install`) buluttaki Mobilerun Cloud sunucusudur (hesap/kredi ister).
  Bu yüzden Voltran için yerel JSON-RPC MCP köprüsü yazıldı: `mobil_mcp.py`.
- Köprü Mobilerun'un Android ADB sürücüsünü `portal_mode="disabled"` ile kullanır:
  telefona Portal APK kurulması GEREKMEZ (adb screencap, uiautomator, adb input).
- ADB: `/home/s/Oyunlar/scrcpy/adb` (ADBUTILS_ADB_PATH). Varsayılan telefon: Redmi 13 `tgbm9hpnlvayylvo`.

## Adresler
- MCP: http://127.0.0.1:3940/mcp
- Sağlık: http://127.0.0.1:3940/saglik

## Araçlar
telefon_durum, telefon_ekran, telefon_dokun, telefon_kaydir, telefon_tus, telefon_yazi, telefon_uygulama

## Kurallar
- Sert finansal engel: ödeme/mağaza/banka uygulamaları açılmaz; ekranda satın alma/ödeme ifadesi
  görünüyorsa dokunma/kaydırma/yazı engellenir (yalnız geri / ana ekran serbest).
  Not: Unity oyunları (Last Shelter) arayüz ağacında yazı vermez; orada yalnızca uygulama/etiket kontrolü çalışır.
- Doğal insan temposu (insan_temposu, varsayılan açık): ≤4 px sapma, eylemler arası 350–1100 ms,
  her 25 eylemde ~4 sn mola.
- Eylemler `.run/eylemler.log` dosyasına yazılır.

## Komutlar
- Başlat: `bash mobilerun/baslat.sh`  Durdur: `bash mobilerun/durdur.sh`
- Test: `mobilerun/.venv/bin/python mobilerun/test_mobil_mcp.py`
- Portal APK ileride istenirse: `.venv/bin/mobilerun device setup tgbm9hpnlvayylvo` (kullanıcı onayıyla).
