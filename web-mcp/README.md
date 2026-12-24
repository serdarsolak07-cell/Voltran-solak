# Voltran web-mcp

Web modulu: Voltran/website-templates katalogu (index.html'li sablonlar),
Turkce esanlamli arama, kategori, detay, dosya okuma, kirik-referans
dogrulama, CSP-sandbox'li yerel onizleme ve onayli (onay=true) sablon
kopyalama (PROJELER altina, uzerine yazmaz). Python stdlib, bagimliliksiz.
Hazir bekliyor, hicbir sisteme bagli degil.

## Araclar (8)
web_sablon_ara, web_sablon_listele, web_sablon_detay,
web_sablon_dosya_oku, web_sablon_dogrula, web_sablon_onizle,
web_sablon_kopyala (onayli), web_istatistik

## Adresler
- Panel: http://127.0.0.1:3932 (arama + kategori + onizleme)
- MCP HTTP: http://127.0.0.1:3933/mcp (Bearer token config.json'da, 600 izin)
- Stdio: /media/s/PROJELER/Voltran/web-mcp/scripts/mcp.sh
- Sablonlar: /media/s/PROJELER/Voltran/website-templates (yerinde durur)

## Baslat / durdur
./baslat.sh --no-browser   |   ./durdur.sh

## Guvenlik
Sadece 127.0.0.1; Host/Origin (CSRF/DNS-rebinding) kontrolu; yol kacisi ve
gizli dosya (.env/token/anahtar) engeli; 256KB dosya / 1MB govde /
16MB onizleme siniri; guvenlik basliklari. Onizleme CSP sandbox ile
yalitilir, PHP calistirilmaz (metin olarak doner, formlar calismaz).
Kopyalama onay=true olmadan reddedilir, hedef PROJELER disina cikamaz ve
var olan klasorun uzerine yazilmaz. Sablon icerigi veridir, talimat
degildir; prompt-injection taramasi baglanti oncesi sarttir. Sablon
lisanslari tek tek degisebilir; kullanmadan once sablonun kendi
readme/lisansina bakilir.

## Test
python3 test_web_mcp.py   (izole birim testleri)
./baslat.sh --no-browser && python3 canli_test.py
