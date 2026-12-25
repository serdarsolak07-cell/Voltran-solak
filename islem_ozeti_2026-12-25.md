# Voltran Solak — Son İşlerin Özeti (25 Aralık 2026, 01:20–02:05 CET)

Bu dosya, bundan sonra gelen ajanın veya geliştiricinin son durumu hızlıca görüp kaldığı yerden devam edebilmesi için hazırlanmıştır.

## Tamamlanan İşler
1. **Ortak Hafıza RAG entegrasyonu tamamlandı (`commit 96f04a7`):**
   - `beyin-mcp` artık her yeni mesajda ve devam turunda Ortak Hafıza'yı (port `8795`) 3 saniye zaman aşımıyla otomatik sorgulayıp çekirdek bilgi + en alakalı 5 kaydı (kayıt başına 2400 karakter, maskeli) bağlama ekliyor.
   - `SISTEM` talimatına sürekli RAG kuralı eklendi; mevcut 8 test paketi + 8/8 yeni `test_rag_otomatik.py` testi geçti, canlı testte `#340` ve `#341` doğru okundu.
   - Ortak Hafıza kayıtları: `#339` (işlem özeti), `#340` (geliştirme eksikleri), `#341` (otonom oyun döngüsü), `#342` (gece işlem özeti).
2. **Onaylı modda hafıza yazma onayı kaldırıldı (`commit b3d336a`):**
   - `beyin-mcp` onaylı moddayken yalnızca `hafiza_yaz` onaysız çalışıyor; dosya yazma ve komut çalıştırma onayları aynen duruyor. `beyin-mcp` sağlıklı şekilde yeniden başlatıldı (`/api/health` -> `ok: true`).
3. **Otonom oyun döngüsü hazır (`commit c7e6c72`):**
   - Dosyalar: `mobilerun/otonom_oyun.py`, `mobilerun/otonom_baslat.sh`, `mobilerun/test_otonom_oyun.py`.
   - OpenCV kullanmadan mevcut `mobil-mcp` (3940) ve hibrit görsel `model-mcp` (3934) ile çalışıyor; 26/26 çevrimdışı birim testi geçti.
   - Güvenlik sınırları: ödeme/mağaza/yasaklı kelime engeli, yanlış uygulama durdurması, üst çubuk (`y < 80`) koruması, üst üste 3 aynı ekranda veya 3 hatada otomatik durma, `touch /tmp/voltran-otonom-dur` ile durdurma.
   - **Durum:** Canlı telefonda henüz denenmedi; önce `--kuru-calistir` ile kuru çalıştırma bekliyor. Telefon şarjı bittiği için oyun canlı testi yarına kaldı.
4. **Gece uyku servisi doğrulandı:**
   - `ortak-hafiza-uyku.timer` 25 Aralık 02:00:00 CET'de devreye girdi, otomatik veritabanı yedeği aldı (`hafiza-20261225-020000.db`). 7 günden eski kısa kayıt olmadığı için özetleme/silme sıfır oldu ve temiz kapandı.

## Kalan Geliştirme Eksikleri (`gelistirme_eksikler.txt`)
1. Yavaş ekran sorgusu (sık butonlar için yerel OpenCV / şablon eşleştirmesi)
2. Uzun çok adımlı döngülerde takılmalar (adım izleyici, checkpoint, araç zorlaması)
3. Ekran koordinat isabeti (çift aşamalı kırpma / yüksek kontrastlı ızgara)
4. Gmail, Google Takvim ve Google Drive bağlayıcıları
5. Zamanlı rutinler ve proaktif bildirimler
6. Merkezi servis bakım ve hata takip arayüzü
7. Web panelinde arka plan işlemlerinin canlı akışı

## Yarın Kaldığımız Yerden Devam
- Telefon şarj olunca `cd /media/s/PROJELER/Voltran/mobilerun && ./otonom_baslat.sh --kuru-calistir` ile dokunmadan test, ardından canlı deneme (Last Shelter Merkez Lv.3 oldu; yeşil tikli görev ödülünün toplanması ve bağlı kadının kurtarılması bekliyor).
- Ardından `gelistirme_eksikler.txt` listesindeki kalan maddeler sırayla ele alınabilir.

---

## Önceki Oturum Özeti (24–25 Aralık 2026, 01:13'e kadar)

VOLTRAN SOLAK — İŞLEM ÖZETİ (HAFIZA TAZELİĞİ)
Tarih: 24–25 Aralık 2026 (Paris saati / CET)
Klasör: /media/s/PROJELER/Voltran

======================================================================
1. MOBİLERUN MCP KURULUMU VE KABLOSUZ TELEFON BAĞLANTISI
======================================================================
- Mobilerun 1.0.0, `/media/s/PROJELER/Voltran/mobilerun/.venv` içine kuruldu ve yerel JSON-RPC MCP köprüsü (`mobil-mcp`, port 3940) Voltran Solak'a bağlandı (commit `494ba5c`).
- Portal APK gerekmeden `AndroidDriver (portal_mode="disabled")` ve `adb` üzerinden Redmi 13'e Wi-Fi ADB (`192.168.1.1`, kablosuz seri otomatik eşleştirme, commit `202e21e`) ile bağlanıldı.
- 7 telefon aracı eklendi: `telefon_durum`, `telefon_ekran`, `telefon_dokun`, `telefon_kaydir`, `telefon_tus`, `telefon_yazi`, `telefon_uygulama`.
- Ödeme, mağaza, Google Play, banka ve kart ekranları için sert finansal güvenlik engeli ve doğal insan temposu aktif edildi.

======================================================================
2. HIZLI EKRAN MODU VE DOĞAL TEMPO İYİLEŞTİRMESİ
======================================================================
- `telefon_ekran` aracına `hizli=True` modu eklendi (commit `394ba5c`): oyunlarda ağır `uiautomator` arayüz ağacı okuması atlanıyor, paket/aktivite düzeyindeki finansal engel korunuyor.
- Canlı Wi-Fi ADB ölçümü (Redmi 13):
  - Normal mod (`hizli=False`): ortanca ~7,2 sn (7183 ms)
  - Hızlı mod (`hizli=True`): ortanca ~3,9 sn (3858 ms) — yaklaşık %46 hızlanma.
- Doğal tempo 250–750 ms, 3 px sapma ve 30 adımda 3 sn mola olarak güncellendi.
- `/saglik` uç noktasındaki kablosuz seri kontrolü düzeltildi (`telefon_bagli: true`); `test_mobil_mcp.py` 38/38 geçti.

======================================================================
3. YEREL GPU (RTX 5060 Ti 16G) VE QWEN3-VL 8B TESTİ
======================================================================
- Unsloth Studio (~8,7 GB VRAM tutan `Ternary-Bonsai-2.5-27B`) kalıcı kapatılmadan geçici olarak durduruldu (`hafiza` 8765 ve `ortak-hafiza` 8795 çalışmaya devam ediyor).
  - Unsloth'u geri başlatma komutu: `/home/s/.local/bin/unsloth-web-baslat.sh` (sonraki oturum açılışında da otomatik başlar).
- Ollama'daki `qwen3-vl:8b-instruct` (5,8 GB) %100 GPU'ya yüklendi (toplam 8,6 GB dolu / 7,2 GB boş VRAM).
- Yeni oyun ekran görüntüsünde sıcak yanıt süresi ~4,1–4,9 sn ölçüldü (ücretsiz ve yerel, fakat buluttaki ~2,1–2,6 sn'lik GPT-4o Mini'den yavaş).

======================================================================
4. HİBRİT GÖRSEL MODEL YÖNLENDİRMESİ (BULUT + YEREL GPU)
======================================================================
- `model-mcp` (port 3934, `/api/gorsel-incele`) ve `beyin-mcp` (port 3936, `ekrani_incele`) içine hibrit yönlendirme eklendi (commit `c356aa6`), tüm testler (+12 yeni hibrit testi) geçti, servisler yeniden başlatıldı:
  - `hibrit` (varsayılan): 1) OpenRouter `openai/gpt-4o-mini` (8 sn eşik) -> 2) Yerel Ollama `qwen3-vl:8b-instruct` (GPU, 25 sn) -> 3) OpenRouter `qwen/qwen3-vl-8b-instruct` -> 4) NVIDIA Nemotron.
  - `yerel`: Doğrudan yerel GPU (`qwen3-vl:8b-instruct`), hata olursa buluta düşer.
  - `bulut`: Yalnızca bulut zinciri.
- Canlı ölçüm: `hibrit` ~2,6 sn, `yerel` sıcak ~4,1 sn.
- Canlı OpenRouter maliyet hesabı: `gpt-4o-mini` ile 100 ekran görüntüsü ~$0,04 (aylık günde 100 ekran ~$1,25).

======================================================================
5. LAST SHELTER: SURVIVAL CANLI TEST DURUMU
======================================================================
- Wi-Fi Mobilerun üzerinden birden fazla tur başarıyla oynatıldı (sıfır ödeme/mağaza/elmas harcaması):
  - Koridor zombi savaşı kazanıldı, Jeneratör kuruldu, Hızlı Konuşlandırma yapıldı, Merkez Lv.2'ye ücretsiz kaynakla yükseltildi.
  - Isabella kurtarıldı, yeni kahraman olarak açıldı ve 10. seviyeye çıkarıldı; 1. Bölüm ödülü toplandı, 2. Bölüm açıldı, Duvar inşa edildi ve "Tarım Bölgesini Temizle" tamamlandı.
  - Şu anki durum: Elmas 70 (sadece oyun içi ücretsiz ödüller), bağlı kadının arkasındaki kapı kilitli ve açılması için **3. Seviye Merkez** gerekiyor.

======================================================================
6. KAYDEDİLEN DİĞER BELGELER
======================================================================
- `/media/s/PROJELER/Voltran/gelistirme_eksikler.txt`: Voltran Solak için 7 maddelik 2026 geliştirme ve eksikler listesi (OpenCV hızlı buton tanıma, uzun döngü kararlılığı, koordinat isabeti, günlük hesap bağlayıcıları, zamanlı rutin/bildirim, merkezi bakım arayüzü, web panelinde canlı arka plan etkinlik akışı).

---

## Ek: Panel Ayarlarına Google Bağlantı Bölümü (25 Aralık 2026, 02:39 CET, Muse)

- Serdar'ın isteğiyle Voltran paneli (3950) **Ayarlar** içine **Google Bağlantısı** sekmesi eklendi; ayrıca ＋ menüsünde kısayolu var.
- Sekmede Gmail / Google Takvim / Google Drive durumu (bağlı / bağlı değil), hizmet tercihleri (aç/kapa, `panel/ayarlar.json` içinde `google_gmail`, `google_takvim`, `google_drive`), salt-okunur kapsamlar ve hazır olduğunda bağlanma adımları görünüyor.
- Yeni uç nokta: `GET /api/google-durum` — `ortak/baglayicilar.py` durumunu okur; **belirteç değeri asla dönmez/gösterilmez**.
- Bağlantı isteğe bağlı: şu an Google bağlı değil (`bagli: false`), acelesi yok; bağlanmak istenirse OAuth belirteci `data/google-token.json` (600 izin) içine konur, panelden "Durumu yenile" ile doğrulanır. Gönderim/değiştirme yok, salt-okunur + taslak odaklı.
- Test: `panel/test_google.py` geçti (sekme HTML'de, durum uç noktası, tercih kaydet/geri al, belirteç sızıntısı yok). Panel yeniden başlatıldı, canlıda doğrulandı.
- Yedek: `_yedekler/panel.py.yedek-20261225-google`.
- Kalan eksikler: gerçek Google OAuth bağlantısı (Serdar hazır olduğunda, birlikte), gerçek buton şablon kaydı + otonom oyun canlı telefon testi.

## Ek: Oyuncu Modu (25 Aralık 2026, Muse)

- Serdar'ın isteğiyle görev modlarına (Genel/Kod/Görsel/Yerel/Ucuz/Zor iş) **🎮 Oyuncu** eklendi: panel ＋ menüsündeki Görev seçiminde ve Ayarlar > Model > Varsayılan görevde görünür, ayar olarak kaydedilir.
- Beyin: `gorev=oyuncu` ise sistem talimatına OYUNCU MODU eklenir — yalnız telefon/masaüstü oyunu, kod/genel işle karışmaz; önce oyun profili, telefon oyununda telefon_* araçları + şablon/ekran inceleme, insan temposu, mağaza/ödeme ekranına asla girmez, dur denince durur.
- Model rotası: `oyuncu` = gemini → nvidia → openrouter → yerel (görsel ağırlıklı).
- Test: `panel/test_oyuncu.py` + sağlayıcı yönlendirme testleri + py_compile geçti. Panel/model/beyin yeniden başlatıldı, canlıda Oyuncu seçeneği (2 yerde) ve sağlık doğrulandı.
- Sorun/çözüm: MuseLink ortamında PYTHONHOME/PYTHONPATH sızıntısı python'u bozuyor; komutlarda unset edildi (sonraki ajan dikkat etsin). Canlı telefon oyunu testi yapılmadı (telefon şarjda).
- Kalan eksikler: gerçek buton şablon kaydı + otonom oyun canlı telefon testi, Google OAuth (acelesi yok).

## Ek: Playwright MCP + Chrome DevTools MCP slim (25 Aralık 2026, Muse)

- Serdar onayıyla iki ayrı tarayıcı modülü bağlandı (port envanterinde
  3942/3943 boştu, canlı ss ile de doğrulandı):
  - **tarayici-mcp (3942)**: Microsoft Playwright MCP `@playwright/mcp`
    0.0.88, headless Chrome, izole profil, `--no-sandbox`,
    http://127.0.0.1:3942/mcp. 25 araçtan güvenli alt küme beyne bağlandı:
    pw_ac, pw_ekran, pw_tikla, pw_yaz, pw_tus, pw_bekle, pw_geri,
    pw_sekmeler, pw_konsol, pw_ag, pw_kapat. `browser_run_code_unsafe`
    ve dosya yükleme bilerek bağlanmadı.
  - **devtools-mcp (3943)**: Google Chrome DevTools MCP
    `chrome-devtools-mcp` 1.17.0 **slim** (yalnız navigate/evaluate/
    screenshot), mcp-proxy köprüsüyle http://127.0.0.1:3943/mcp,
    istatistik/CrUX kapalı. Beyin araçları: dt_ac, dt_js (onaylı), dt_goruntu.
- Beyin: oturumlu MCP desteği eklendi (initialize + Mcp-Session-Id,
  oturum düşerse bir kez yeniden açar); finansal engel pw/dt için de
  geçerli (ödeme/mağaza/banka adresi, kart/IBAN girişi sert engelli).
  Araç sayısı 54 -> 68, modül 12 -> 14 (hepsi açık).
- Panelde iki yeni modül kartı (toplam 15/15 açık), bakim-mcp sağlık
  listesi 15/15, başlat/durdur/autostart/gözetmen listelerine eklendi,
  ADRESLER.txt güncellendi. İç tarayici_* araçları da duruyor.
- Testler: iki modülde initialize+tools/list (25 ve 3 araç), beyin
  üzerinden example.com açma (PW snapshot + DT navigate + dt_js başlık
  "Example Domain"), PayPal adresi engeli, paralel araç + oyuncu testleri,
  py_compile. Beyin/panel/bakım yeniden başlatıldı, canlı sağlık doğrulandı.
- Karşılaşılan sorunlar/çözümler (sonraki ajan dikkat):
  1. İki sunucu da oturumsuz tools/call kabul etmiyor (400); beyne oturum
     yönetimi eklendi.
  2. MuseLink sandbox'ında TMPDIR silinen iş klasörüne işaret ediyordu,
     Playwright mkdtemp hatası verdi; baslat.sh içinde TMPDIR modülün
     `.run/tmp` klasörüne sabitlendi.
  3. Chrome sandbox içinde açılamadı ("Target page closed");
     PW `--no-sandbox`, DevTools `--chromeArg=--no-sandbox` eklendi.
  4. npm önbelleği (~/.npm) root-owned dosyalar yüzünden EACCES veriyor;
     `npm_config_cache=$PWD/.run/npm-cache` ile kuruldu.
  5. PYTHONHOME/PYTHONPATH/LD_LIBRARY_PATH sızıntısı python ve curl'ü
     bozuyor; komutlarda unset edilmeli.
- Kalan eksikler: gerçek buton şablon kaydı + otonom oyun canlı telefon
  testi, Google OAuth (acelesi yok). Tarayıcı profilleri izole olduğu
  için girişli siteler bu modüllerde çalışmaz (bilerek).

## Ek: OpenCV (cv2) Kurulumu (25 Aralık 2026, Muse)

- Serdar'ın uyarısıyla kontrol edildi: cv2 hiçbir ortamda yoktu (sistem
  python3'te numpy+PIL vardı, mobilerun/.venv'de üçü de yoktu); şablon
  tanıma sessizce NumPy yedeğine düşüyordu.
- Kuruldu: `opencv-python-headless` 5.1.0.95 (cv2 5.1.0) + numpy 2.5.5 +
  Pillow 13.0.0, uv ile iki ortama:
  - `mobilerun/.venv` (otonom oyun döngüsü + şablon aracı)
  - `ortak/.venv` (yeni paylaşımlı ortam; bakim-mcp artık bunu kullanır,
    yoksa sistem python3'e düşer: baslat.sh + scripts/mcp.sh güncellendi)
- Bağımlılık listesi: `ortak/requirements.txt` (kurulum komutu içinde).
  Sistem python3'e bilerek kurulmadı (externally-managed; Voltran ortamı
  venv'lerde tutuldu). Şablon aracı kullanım satırları venv python'una
  çevrildi.
- Hız ölçümü (1080x2400 sentetik ekran, 200x120 şablon, skor 1.0,
  koordinat doğru x=800 y=1560):
  - NumPy yedeği: ~542-547 ms
  - OpenCV: ~51-57 ms (yaklaşık 10 kat hızlı; ilk çağrı ~100 ms)
- Testler: iki venv'de cv2 import; `bakim-mcp/test_bakim.py` (motor:
  opencv, 28 ms) ve `mobilerun/test_sablon_araci.py` + `ornek-test`
  geçti. bakim-mcp yeniden başlatıldı (ortak/.venv ile), canlı MCP
  sablon_bul çağrısı motor=opencv döndü (geçici test şablonu silindi,
  sablonlar klasörü yine boş). Panel 15 modül, beyin 14/14, 68 araç.
- Sorun/çözüm: MuseLink sandbox'ında /tmp yazılamıyor, test dosyaları
  data/tmp altına alındı; PYTHONHOME sızıntısı yine unset edildi;
  kabuk değişken genişletmesi başlatıcı yazımını bozdu, base64 ile
  düzeltildi. Yedekler _yedekler/*20261225-opencv*.
- Kalan eksikler: gerçek buton şablon kaydı + otonom oyun canlı telefon
  testi (telefon şarjda), Google OAuth (acelesi yok).

## Ek: Telefon Bağlantısı Ayarı — Wi-Fi + Kablo (25 Aralık 2026, Muse)

- Panel Ayarlar içine **Telefon Bağlantısı** sekmesi eklendi (+ menüsünde
  kısayolu da var). Aynı bölümde iki yol birlikte:
  - **📶 Wi-Fi (kablosuz ADB):** IP + bağlantı portu kaydet, Bağlan /
    Bağlantıyı kes, durum gösterimi. Port boş bırakılırsa `adb mdns
    services` ile otomatik port aranır. Eşleştirme kodu saklanmaz.
  - **🔌 Kablo (USB):** kablolu cihazı kontrol et düğmesi + adımlar.
  - Tercih edilen bağlantı tipi ve otomatik bağlanma tercihi ayarlarda
    saklanır (`telefon_baglanti_tipi/ip/port/otomatik_baglan`,
    varsayılan IP 192.168.1.149, port 0=otomatik).
- Yeni uç noktalar: `GET /api/telefon-durum`,
  `POST /api/telefon-baglan`, `POST /api/telefon-kes`. Cihazlar
  wifi/kablo/emülatör diye ayrılır, mobil modül (3940) durumu da döner.
- Test: `panel/test_telefon.py` geçti (sekme, IP/port alanı, wifi+kablo
  düğmeleri, ayar kaydı, kablolu kontrol, geçersiz IP/portsuz reddi);
  google + oyuncu testleri de geçti. Panel yeniden başlatıldı, 15 modül.
- Canlı deneme (25 Ara ~03:10): Serdar'ın söylediği 192.168.1.149
  adresine otomatik port (mDNS boş) ve 6969 portuyla bağlanmayı denedik;
  ikisi de olmadı: `No route to host`, `adb devices` ve mDNS boş,
  telefon_bagli=false. Yani telefonda Kablosuz hata ayıklama ekranındaki
  güncel IP:port değeri gerekli (IP/port değişmiş olabilir) veya kablo.
  Ekran görüntüsü bu yüzden alınamadı; dokunma yapılmadı.
- Sorun/çözüm: panel yeniden başlatıcısı, komut satırında
  `panel/panel.py` geçen kabuğu da öldürüyor (exit 143); panel klasöründen
  `python3 yeniden_baslat.py` çalıştırılmalı. PYTHONHOME sızıntısı yine
  unset edildi.
- Kalan eksikler: güncel IP:port ile Wi-Fi bağlantısı veya kablo,
  gerçek buton şablon kaydı + otonom oyun canlı telefon testi,
  Google OAuth (acelesi yok).

## Ek: Telefon Bağlantısı + QR Eşleştirme (25 Aralık 2026, Muse)

- Canlı bağlantı: Serdar'ın verdiği 192.168.1.1:4969 ve 192.168.1.254:37661
  adresleri "Connection refused" verdi; ama telefon aslında mDNS TLS ile
  zaten bağlıydı (`adb-tgbm9hpnlvayylvo-HDf2AP._adb-tls-connect._tcp`,
  192.168.1.1:42285, Redmi 13 / 24040RN64Y). Mobil modül `telefon_ekran`
  ile salt-okunur ekran görüntüsü alındı (dokunma yok): telefonda
  "Kablosuz hata ayıklama" ekranı açık, IP:port 192.168.1.1:42285,
  eşlenen cihaz s@s-MS-7C56 "Şu anda bağlı". Panelden
  192.168.1.1:42285'e bağlanıldı ve ayarlara kaydedildi
  (wifi_bagli=true, mobil modül telefon_bagli=true).
- Düzeltme: `_adb-tls-connect` seri adlı cihaz artık "kablo" değil
  "wifi" sayılıyor (telefon_durum tip sınıflandırması).
- **QR kodu ile eşleştirme eklendi** (Telefon Bağlantısı sekmesi,
  Wi-Fi bölümünün üstünde): "QR kodu göster" düğmesi tek kullanımlık
  servis adı (`studio-<10 rastgele>`) + şifre üretir, AOSP/Android Studio
  formatında `WIFI:T:ADB;S:servis;P:şifre;;` QR'i panelde SVG gösterir
  (qrencode ile; yoksa hata mesajı). Arka planda 120 sn boyunca
  `adb mdns services` izlenir; telefon QR'i tarayınca yayınladığı
  `_adb-tls-pairing._tcp` servisi isimle eşleşince `adb pair ip:port`
  (şifre stdin ile, diske yazılmaz), sonra aynı IP'nin
  `_adb-tls-connect._tcp` servisine `adb connect` yapılır ve IP:port
  ayarlara kaydedilir. Durum panelde canlı güncellenir
  (bekliyor/eslesiyor/baglandi/hata/zaman_asimi), İptal düğmesi var.
- Yeni uçlar: `POST /api/telefon-qr-baslat`, `GET /api/telefon-qr-durum`,
  `POST /api/telefon-qr-iptal`.
- Test: `panel/test_telefon.py` QR kontrolleriyle genişletildi
  (QR bölümü, servis adı, SVG, bekliyor durumu, iptal) ve geçti;
  google + oyuncu testleri de geçti. Panel yeniden başlatıldı (15 modül).
  Gerçek QR tarama testi yapılmadı (telefon zaten eşli/bağlı; Serdar
  isterse panelden QR gösterip telefondan tarayarak denenebilir).
- Sorun/çözüm: MuseLink sandbox'ında curl libcurl hatası veriyor,
  panel uçları python urllib ile çağrıldı; PYTHONHOME/PYTHONPATH
  sızıntısı `env -u` ile temizlendi. Yedek:
  panel/panel.py.yedek-20261225-qr-oncesi.
- Kalan eksikler: gerçek buton şablon kaydı + otonom oyun canlı telefon
  testi (telefon artık bağlı, hazır), QR tarama canlı testi (isteğe
  bağlı), Google OAuth (acelesi yok).

## Ek: Sağ üst TR|EN düğmesi + TR/EN README + otomatik kurulum (25 Aralık 2026, Muse)

- Panel üst barının sağına görünür **TR | EN** dil düğmesi eklendi
  (ses düğmesinin solunda, hap biçiminde, aktif dil vurgulu).
  `setLang()` anında çevirir ve `/api/ayarlar` ile kalıcı kaydeder;
  Ayarlar → Genel → Arayüz dili seçimi de artık aynı yoldan kalıcı
  (önceden yalnızca önizlemeydi, kaydedilmiyordu — düzeltildi).
- Kök dizine görsel şablonlu **README.md (English)** ve
  **README.tr.md (Türkçe)** yazıldı: sağ üstte dil bağlantıları,
  logo, rozetler, hızlı başlangıç, modül tablosu, mimari şeması
  (mermaid), kurulum ayrıntısı, güvenlik, testler, sorun giderme.
  GitHub'a **gönderilmedi** (yalnızca hazırlandı).
- Otomatik kurulum betikleri: `kurulum.py` (çapraz platform çekirdek:
  Python/Node kontrolü, arama/ortak/mobilerun .venv + requirements,
  Node modüllerinde npm install, skill-mcp derleme) +
  `kurulum.sh` (Linux/macOS), `kurulum.bat` + `kurulum.ps1`
  (Windows). Çapraz-platform başlatıcı: `voltran_baslat.py` +
  `voltran-baslat.bat` (çekirdek Python modülleri + panel + arama;
  Linux'ta tam başlatıcı `voltran-calistir.sh` 15 modülün hepsini açar).
- Platform dürüstlüğü README'de yazılı: Linux tam testli;
  Windows/macOS çekirdek çalışır, Node tarayıcı modülleri ve telefon
  kontrolü yol ayarı isteyebilir (Chrome/adb konumu).
- Test: `panel/test_dil.py` genişletildi (sağ üst TR|EN varlığı, üst
  barda oluşu, kalıcı kayıt, en->tr geri dönüş) ve geçti; google,
  oyuncu, telefon testleri de geçti. Panel yeniden başlatıldı
  (3950 cevap veriyor). `voltran_baslat.py --no-browser` çalışan
  modülleri tanıyıp ikinci kez açmadan tamamlandı. Tam `kurulum.py`
  çalıştırılmadı (bağımlılıklar zaten kurulu; betik sözdizimi ve
  bash -n kontrolü geçti).
- Sorun/çözüm: MuseLink sandbox'ında panel süreci görünmüyor ve
  /tmp yazılamıyor; panel yeniden başlatma unsandboxed çalıştırıldı,
  aktarım dosyaları data/tmp üzerinden base64 parçalarıyla gitti,
  PYTHONHOME sızıntısı unset edildi.
- Kalan eksikler: GitHub'a koyma kararı Serdar'da (önce sır taraması +
  .gitignore kontrolü), gerçek buton şablon kaydı + otonom oyun canlı
  testi, Google OAuth (acelesi yok), Windows/macOS'ta canlı kurulum testi.

## Ek: Hazır Sistemler ekleme + otomatik tarama (25 Aralık 2026, Muse)

- Sorun: Hazır Sistemler listesi kodda sabitti (Serdar'ın programları +
  `/media/s/PROJELER/...` yolları); başka bilgisayarda tarama/ekleme yoktu,
  liste yanlış/boş çıkacaktı.
- Yapılan: Ayarlar → Hazır Sistemler'e **🔍 Bilgisayarı tara ve ekle**
  düğmesi + **➕ Kendi programını ekle** formu (ad, adres/port, isteğe
  bağlı başlatma komutu) + kullanıcı sistemlerinde **Sil** düğmesi.
  Uçlar: `POST /api/sistemler-tara`, `/api/sistem-ekle`, `/api/sistem-sil`.
  Liste `panel/kullanici-sistemleri.json` (600, .gitignore'da) içinde.
- Tarama: dinleyen yerel portlar (Linux `ss`, Win/Mac `netstat`) + bilinen
  servis listesi (Ollama 11434, LM Studio 1234, ComfyUI 8188, n8n 5678,
  Jupyter 8888, Open WebUI 8080, …); HTTP başlığı olanlar otomatik eklenir,
  başlıksız servisler + masaüstü kısayolları (.desktop/.app/.lnk) aday
  gösterilir, tek tıkla eklenir. Sistem portları (<1024) ve Voltran
  modül portları (3921-3943, 3950) atlanır. Yerleşik sistemler yalnızca
  yolu bu bilgisayarda varsa veya portu açıksa gösterilir.
- README.md (EN) + README.tr.md (TR) öne çıkanlara ve ilk açılış
  adımlarına tarama/ekleme yazıldı; panel/README.md güncellendi.
  GitHub'a gönderilmedi.
- Test: yeni `panel/test_sistemler.py` geçti (ekle/sil/doğrulama/kuru
  tarama; canlı listeye dokunmaz). Kuru tarama bu bilgisayarda 29
  adlandırılmış servis + 61 aday buldu. Panel host'ta yeniden başlatıldı
  (kod-mcp üzerinden; sandbox içinden başlatma eski paneli değiştirmiyor),
  canlı ekle→sil ve HTML'de tarama düğmesi doğrulandı.
- Sorun/çözüm: sandbox `panel/yeniden_baslat.py` panel.pid'i ezip sahte
  pid yazdı; gözetmen loguna "panel coktu" düştü, asıl panel kod-mcp
  `kod_calistir` ile host'ta yeniden başlatılınca pid düzeldi.
- Kalan eksikler: GitHub kararı + sır taraması, gerçek şablon + oyun
  canlı testi, Google OAuth, Windows/macOS canlı kurulum + tarama testi.
