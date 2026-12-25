# Voltran Ortak Hafıza (v3.2)

Modüler Voltran sisteminin ortak hafıza / RAG parçası. Orijinal
`/media/s/PROJELER/ortak-hafiza` (8795) aktif kullanımdadır; bu kopya
**hazır bekler, hiçbir sisteme bağlı değildir**. İki kopyaya aynı anda
yazılırsa hafızalar ayrışır.

- Panel + API + HTTP MCP: http://127.0.0.1:3925 (sadece localhost)
- Başlat: `./baslat.sh --arka` · Durdur: `./durdur.sh`
- Ön planda: `./baslat.sh` · Windows: `baslat.bat`
- Stdio MCP: `python3 mcp_hafiza.py` (8 araç: hafiza_yaz, hafiza_sor,
  hafiza_kavram, hafiza_cekirdek, hafiza_gecmis, hafiza_geri_al,
  hafiza_ders_yaz, hafiza_ders_sor)
- Katmanlar: kisa / orta / sonsuz · FTS5 + kavram bağları + embedding
  (Ollama bge-m3; uç yoksa FTS5 ile devam eder)
- Bağımlılık yok: Python 3 standart kütüphanesi (requirements.txt bilgi amaçlı)

## Güvenlik (10/10 iyileştirmeleri, 2026-12-23)
- Panel şifresi çerezde taşınmaz: rastgele oturum tokenı, 12 saat, HttpOnly+SameSite=Strict
- Giriş POST ile (şifre adres çubuğu/geçmişe düşmez)
- Host/Origin/Sec-Fetch-Site kontrolü (DNS-rebinding + CSRF; kötü Origin 403)
- POST gövde sınırı 1 MB (413), geçersiz JSON 400, limitler kırpılır
- Güvenlik başlıkları: CSP, X-Frame-Options DENY, nosniff, no-referrer, no-store
- Ayar kaydı atomik, config.json 600; yeni şifre en az 8 karakter, oturumlar iptal olur
- Prompt-injection taraması: Unicode normalizasyonu + görünmez karakter temizliği,
  içerik+kaynak+dal taranır; şüpheli kayıt reddedilir
- MCP: protokol pazarlığı, ping, isError, ayrıştırma hatası cevabı
- DB: WAL + busy_timeout; hafiza.db ve yedekler 600 izin

## Test
`python3 test-voltran.py` — izole kopyada (3935) uçtan uca test, gerçek DB'ye dokunmaz.
Kod yedeği: `yedek-kod-20261223/`

## Hata dersi sistemi (v3.2, 2026-12-23)
Kod hatasindan ders cikarma: `hafiza_ders_yaz` (hata+sebep+duzeltme+test
zorunlu) ve ise baslamadan once `hafiza_ders_sor`. Dersler orta katmanda,
`dersler/<alan>` dalinda yasar; gece uyku ozetine girmez. Ayni hata tekrar
yazilirsa (satir numarasi farki sayilmaz) yeni kayit acilmaz, tekrar sayaci
artar, icerik guncellenir, gecmise islenir. Hata metnindeki gizli degerler
(token/anahtar/sifre) `[gizli-silindi]` ile silinerek yazilir; prompt-injection
taramasi derslerde de gecerlidir. HTTP: `POST /api/ders` (sifre korumali),
`GET /api/dersler?q=&alan=`. CLI: `ders-yaz`, `ders-sor`.
Test: test-voltran.py 31/31 (izole 3935). Kod yedegi: `yedek-kod-20261223-ders/`
