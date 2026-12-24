# Voltran Solak

Modüler ajan sistemi projesi. Parçalar: /media/s/PROJELER/parca-deposu

## skill-mcp (2026-12-23)
- local-skills-mcp, Voltran/skill-mcp altına kopyalandı (orijinal local-skills-mcp-main silinmedi).
- Depo skill'leri bağlandı: config.json skills.extraDirs=[parca-deposu], recursive+compact açık.
- Katalog: 422 skill (yerleşik + ~/.claude/skills + parca-deposu; aynı isimde depo sürümü kazanır).
- Panel: http://127.0.0.1:3921  |  MCP HTTP: http://127.0.0.1:3922/mcp (Bearer token config.json'da, 600 izin)
- Başlat: skill-mcp/baslat.sh --no-browser | Durdur: skill-mcp/durdur.sh
- Stdio MCP istemci komutu: /media/s/PROJELER/Voltran/skill-mcp/scripts/mcp.sh
- İyileştirmeler: HTTP 0.0.0.0->127.0.0.1, token yenilendi, panel POST Origin/CSRF kontrolü,
  Türkçe/Unicode arama tokenize, CRLF/BOM frontmatter toleransı. Build OK, 252 birim testi geçti.
- Test: panel overview 422 skill, MCP initialize/tools/list/search_skills/get_skill çalıştı,
  kötü Origin POST 403 aldı.

## plugin-mcp (2026-12-23)
- Voltran/plugin-mcp kuruldu (Python stdlib, bagimliliksiz). Depodaki pluginler kataloglandi: 107 plugin
  (hermes 43, claude-code 26, opencode 18, pandaos 13, agent-zero 4, cursor 2, goose 1;
  OpenCode cift manifest tek sayildi). 36 skill iceren, 10 hooks, 1 MCP iceren.
- Araclar: search_plugins, list_plugins, get_plugin, get_plugin_file, validate_plugin, plugin_stats
- Panel: http://127.0.0.1:3923 | MCP HTTP: http://127.0.0.1:3924/mcp (Bearer token config.json'da, 600 izin)
- Baslat: plugin-mcp/baslat.sh --no-browser | Durdur: plugin-mcp/durdur.sh
- Stdio MCP istemci komutu: /media/s/PROJELER/Voltran/plugin-mcp/scripts/mcp.sh
- Guvenlik: sadece 127.0.0.1, Origin/CSRF kontrolu, yol kacisi + gizli dosya engeli, 256KB sinir.
- Test: 7 birim testi OK; canli panel/overview/search, MCP initialize/tools-list/search/stats,
  yetkisiz 401, kotu Origin 403, stdio tools/list+search calisti. Hazir bekliyor, sisteme bagli degil.

## ortak-hafiza (2026-12-23)
- Ortak Hafiza, Voltran/ortak-hafiza altina kopyalandi (6,1 MB). Orijinal /media/s/PROJELER/ortak-hafiza silinmedi, 8795'te calismaya devam eder.
- DB canli orijinalden sqlite backup ile tutarli alindi: integrity ok, 224 kayit, 224 gomulu, 361 kavram.
- Kopya hazir bekler, hicbir sisteme bagli degil: panel/API/MCP http://127.0.0.1:3925 (sadece localhost, panel sifre korumali).
- Baslat: ortak-hafiza/baslat.sh | Stdio MCP: python3 ortak-hafiza/mcp_hafiza.py
- config.json ve panel-sifre.txt izinleri 600. systemd birimleri voltran-ortak-hafiza* adiyla ayrildi, kurulum.sh orijinali ezmez.
- Test: kopya saglik 200, panel 401 (sifre korumasi), arama 200, MCP initialize/tools-list (6 arac)/hafiza_sor 200; orijinal saglik test oncesi/sonrasi 200. Test sonrasi kopya durduruldu.
- Dikkat: iki kopyaya ayni anda yazilirsa hafizalar ayrisir; aktif kullanim orijinaldedir.
- 10/10 iyilestirme (v3.1): oturum cerezi (sifre cerezde degil), POST giris, Host/Origin/CSRF 403, 1MB govde siniri, CSP/guvenlik basliklari, atomik ayar+600, injection normalize, MCP protokol/isError/ping, durdur.sh+README+baslat.bat. Test: test-voltran.py 20/20 izole; canli 3925 saglik 3.1, panel 401, durduruldu; orijinal 8795 saglik OK, dokunulmadi.

## tools-mcp (2026-12-23)
- Voltran/tools-mcp kuruldu (Python stdlib, bagimliliksiz). Depodaki araclar kataloglandi: 200 arac
  (tools-modul 62, mcp-tanim 66, tool-dosya 27, mcp-sunucu 22, tool-paket 22, tool-router 1;
  hermes 83, deepseek-harness 36, agent-zero 14, spring 14, opencode 11, goose 10, ultron 9...).
  Ayni isimde en kapsamli surum kanonik isaretli (181 kanonik). Risk bayraklari: calistirma/ag/dosya.
- Araclar: search_tools, list_tools, get_tool, get_tool_file, validate_tool, tool_stats
- Panel: http://127.0.0.1:3926 | MCP HTTP: http://127.0.0.1:3927/mcp (Bearer token config.json'da, 600 izin)
- Baslat: tools-mcp/baslat.sh --no-browser | Durdur: tools-mcp/durdur.sh
- Stdio MCP istemci komutu: /media/s/PROJELER/Voltran/tools-mcp/scripts/mcp.sh
- Guvenlik: sadece 127.0.0.1, Host/Origin kontrolu, yol kacisi + gizli dosya engeli, 256KB/1MB sinir.
- Test: 8 birim test grubu + canli test (panel/overview/search, MCP initialize/tools-list/search/stats,
  yetkisiz 401, kotu Origin/Host 403, stdio) gecti. Hazir bekliyor, sisteme bagli degil.

## kod-mcp (2026-12-23)
- Voltran/kod-mcp kuruldu (Python stdlib, bagimliliksiz). Kod modulu: calisma
  kokunde (/media/s/PROJELER) arama/okuma/listeleme/analiz (py AST + regex),
  onayli (onay=true) yazma (yedek+atomik) ve komut calistirma, salt-okunur git,
  depodaki 96 kod parcasi katalogu (pandaos 24, opencode 21, hermes 13,
  claude-code 9, code-graph-rag, LSP/review/refactor parcalari...).
- Araclar (9): kod_ara, kod_dosya_oku, kod_listele, kod_analiz, kod_yaz,
  kod_calistir, kod_git, kod_parca_ara, kod_istatistik
- Panel: http://127.0.0.1:3928 | MCP HTTP: http://127.0.0.1:3929/mcp (Bearer token config.json'da, 600 izin)
- Baslat: kod-mcp/baslat.sh --no-browser | Durdur: kod-mcp/durdur.sh
- Stdio MCP istemci komutu: /media/s/PROJELER/Voltran/kod-mcp/scripts/mcp.sh
- Guvenlik: sadece 127.0.0.1, Host/Origin kontrolu, yol kacisi + gizli dosya
  engeli, 256KB/1MB/64KB sinirlar; yazma/calistirma onaysiz reddedilir.
- Test: 8 birim test grubu + canli test (panel/overview/parca arama, MCP
  initialize/tools-list/kod_ara, onaysiz yazma reddi, yetkisiz 401, kotu
  Origin/Host 403, stdio) gecti; durdur/baslat dongusu dogrulandi.
  Hazir bekliyor, sisteme bagli degil.

## ortak-hafiza hata dersi sistemi (2026-12-23, v3.2)
- Voltran kopyasina ders sistemi eklendi (orijinal 8795 dokunulmadi):
  hafiza_ders_yaz (hata+sebep+duzeltme+test zorunlu, alan/kaynak/etiket/kavram)
  + hafiza_ders_sor (ise baslamadan once ilgili dersler; bos sorguda en cok
  tekrarlananlar). Toplam 8 MCP araci (HTTP + stdio).
- Dersler orta katman, dersler/<alan> dali, dersler tablosu (parmak izi,
  tekrar sayaci); gece uyku ders dalini ozetlemez/silmez. Ayni hata tekrar
  yazilirsa yeni kayit acilmaz, sayac artar, icerik guncellenir, gecmise islenir
  (satir numarasi farki ayni ders sayilir).
- Guvenlik: gizli degerler (token/anahtar/sifre/Bearer/uzun anahtar) silinerek
  yazilir; injection taramasi + alan uzunluk dogrulamasi; POST /api/ders sifre
  korumali, GET /api/dersler listeler; istatistikte ders_sayisi/tekrar toplam.
- CLI: ders-yaz / ders-sor. Test: test-voltran.py 31/31 izole (3935; eski
  3926 tools-mcp paneliyle cakistigi icin tasindi). Kod yedegi:
  ortak-hafiza/yedek-kod-20261223-ders/

## website-templates (2026-12-23)
- Kaynak YEDEK klasorunden Voltran/website-templates olarak kopyalandi (cp -a, orijinal yerinde).
- 573 MB, ust duzey 176 oge (~173 sablon), 10370 dosya; diff -qr temiz.
- Henuz hicbir module bagli degil; web modulu kurulurken sablon kaynagi olacak.

## gozcu-mcp (2026-12-23)
- Voltran/gozcu-mcp kuruldu (Python stdlib, bagimliliksiz). Kod yazanla
  denetleyen ayri: kendi kodu yazmaz, bulgu uretir, kapiyi tutar.
  Tasarim parcalardan: Hermes onay kapisi, Claude Code inceleme/
  security-guidance desen katmani, DeepSeek fail-closed onay, hookify.
- Katmanlar: deterministik inceleme (gizli deger, tehlikeli desen,
  injection, Python AST; dosya/dizin/git diff), izinli listeden onayli
  test (ayni test 3 kez kalirsa dongu durur, insana yukseltir),
  fail-closed onay kapisi (istek MCP, karar sadece panel, 30 dk),
  hata dersi (hata+sebep+duzeltme+test, tekrar sayaci; simdilik
  durum/dersler.json, Ortak Hafiza baglantisinda hafiza_ders_yaz'a aktarilir).
- Araclar (8): gozcu_incele, gozcu_test, gozcu_bulgular, gozcu_onay_iste,
  gozcu_onay_durum, gozcu_ders_yaz, gozcu_ders_sor, gozcu_saglik
- Panel: http://127.0.0.1:3930 | MCP HTTP: http://127.0.0.1:3931/mcp (Bearer token config.json'da, 600 izin)
- Baslat: bash gozcu-mcp/baslat.sh --no-browser | Durdur: bash gozcu-mcp/durdur.sh
  (betikler +x degil, chmod onay kartina takildi; bash ile calisir)
- Stdio MCP istemci komutu: bash /media/s/PROJELER/Voltran/gozcu-mcp/scripts/mcp.sh
- Guvenlik: sadece 127.0.0.1, Host/Origin kontrolu, yol kacisi + gizli
  dosya engeli (taranmaz bile), sembolik bag atlama, 256KB/1MB/64KB
  sinirlar, kanit/cikti maskeleme; test/ders onaysiz reddedilir.
- Test: 8 birim test grubu + canli test (panel/overview, MCP initialize/
  tools-list/incele, onaysiz test reddi, onay iste->panel red->gecersiz,
  yetkisiz 401, kotu Origin/Host 403) + stdio tools/list + kendi ana
  dosyasini tarama TEMIZ + durdur/baslat dongusu gecti. Temiz durumda
  calisir halde hazir bekliyor, sisteme bagli degil.

## web-mcp (2026-12-23)
- Voltran/web-mcp kuruldu (Python stdlib, bagimliliksiz). website-templates
  yerinde durur; katalog: 171 sablon (index.html'li), 10287 dosya, ~370 MB
  sablon icerigi (klasor 573 MB, assets ekran goruntuleri dahil),
  133 bootstrap, 27 php iceren. Kategoriler: diger 42, yakinda 20,
  kurumsal 17, portfolyo-ozgecmis 16, cok-amacli 11, hosting-teknoloji 11,
  emlak 9, yonetim-paneli 8, saglik-spor 6, fotograf 6, egitim 5,
  restoran-kafe 5, ajans 4, otomotiv 3, dugun 3, guzellik-spa 2,
  muzik/otel/blog-magazin 1'er.
- Araclar (8): web_sablon_ara (Turkce esanlamli), web_sablon_listele,
  web_sablon_detay, web_sablon_dosya_oku, web_sablon_dogrula (kirik
  referans), web_sablon_onizle, web_sablon_kopyala (onay=true, PROJELER
  altina, uzerine yazmaz), web_istatistik
- Panel: http://127.0.0.1:3932 (arama+kategori+onizleme /onizle/<sablon>/,
  CSP sandbox, PHP calistirilmaz) | MCP HTTP: http://127.0.0.1:3933/mcp
  (Bearer token config.json'da, 600 izin) (gozcu 3930/3931 ile cakismaz)
- Baslat: web-mcp/baslat.sh --no-browser | Durdur: web-mcp/durdur.sh
- Stdio MCP istemci komutu: /media/s/PROJELER/Voltran/web-mcp/scripts/mcp.sh
- Guvenlik: sadece 127.0.0.1, Host/Origin kontrolu, yol kacisi + gizli
  dosya engeli, 256KB/1MB/16MB sinirlar, guvenlik basliklari.
- Test: 20 birim testi + 13 canli test (panel/health/overview/turkce arama,
  onizleme+CSP+yol kacisi, MCP initialize/tools-list/arama, yetkisiz 401,
  kotu Origin 403, stdio) gecti; durdur/baslat dongusu dogrulandi.
  Hazir bekliyor, sisteme bagli degil. Sablon lisanslari tek tek degisebilir.

## model-mcp (2026-12-23)
- 7 aktif: deepseek, gemini, xai, nvidia, openrouter, yerel, anthropic. Katalog 39 profil.
- Araclar (7): model_saglayicilar, model_sec, model_sohbet (onayli), model_modeller, model_test, model_istatistik, model_saglik.
- Panel 127.0.0.1:3934, MCP 127.0.0.1:3935/mcp, token config.json 600. Anahtarlar .env/ortam, cikta var/yok.
- Baslat bash model-mcp/baslat.sh --no-browser, durdur bash model-mcp/durdur.sh, stdio bash model-mcp/scripts/mcp.sh
- Test 11 birim + canli gecti. Hazir bekliyor, sisteme bagli degil.

## panel v2 (2026-12-23)
- Panel 127.0.0.1:3950: Spring tarzi chat + detayli ayarlar (genel/model/MCP/ses/sohbet), ayarlar.json 600.
- Mikrofon yani bot menusu (Voltran/Kodcu/Gozcu/Webci/Hafiza/Arastirmaci/Sesli Gorev) + sesli gorev butonu (konus-gonder-oku).
- Model ayarlari: 7 saglayici anahtar/base_url/test/modeller panelden (model-mcp/.env 600, deger donmez).
- MCP modulleri panelden baslat/durdur/yeniden; Hazir Sistemler: Spring/Freefall/Parcalayici/Castcut/Unsloth/Ollama/goose/ThinkRail/Yatirim/Fransa/DeepSeek Harness/Capy durum+baslat.
- Test: health/index/moduller/ayar clamp/kotu origin 403/kotu env 400/ses durum TTS+STT acik/chat anahtar-yok mesaji/model-test/web-mcp yeniden baslat gecti. Freefall panelden baslatma sandbox onayina takildi, dogrulanamadi.

- Sistem adı: Voltran Solak (2026-12-23). Klasör adı Voltran olarak kaldı; panel ve notlarda görünen ad güncellendi.

## GUI + otomatik kurulum + İngilizce (2026-12-23)
- `gui/voltran_solak_gui.py`: çift tıklayınca kendi GUI penceresinde açılır (pywebview; yoksa Chrome/Edge --app; panel kapalıysa otomatik başlatır). Logo: `gui/logo.png/.ico/.icns`.
- Otomatik kurulum: Linux/Mac `bash gui/setup.sh`, Windows `gui\setup.bat` veya `setup.ps1`. `gui/install.py` venv (.venv) + pywebview/Pillow kurar, logo üretir, masaüstüne kısayol atar (Linux .desktop, Windows .lnk, Mac .app). Bu bilgisayarda kuruldu: masaüstünde **Voltran Solak** kısayolu var (çalıştırılabilir), pywebview + Chrome doğrulandı, `gui --check` panel=ok.
- İngilizce: Panel → ⚙ Ayarlar → Genel → Arayüz dili Türkçe/English (anlık önizleme + Kaydet). Arayüz/botlar/ayarlar/modül kartları çevrilir; model cevapları ve anahtar-yok uyarısı İngilizce olur; STT dili ayardan gider. Canlı test edildi, dil Türkçe'ye geri alındı.
- Panel yedeği: `panel/panel.py.yedek-dil-20261223`. Test: `panel/test_dil.py`.

## Tailscale yayını + model anahtarları (2026-12-23)
- Panel Tailscale Serve ile sadece tailnet'e yayınlandı (Funnel değil): https://s-ms-7c56-2.tailf11b38.ts.net:3950/ -> 127.0.0.1:3950. Kapatmak: `tailscale serve --https=3950 off`. Panel Host/Origin iznine bu ts.net adresi eklendi (yedek: `panel/panel.py.yedek-tailscale-20261223`). Not: panelde şifre yok; tailnet'teki cihazlar erişebilir.
- Masaüstü txt dosyalarından anahtarlar `model-mcp/.env` içine eklendi (izin 600, değerler buraya yazılmaz): XAI_API_KEY (grok-api-anahtari.txt), NVIDIA_API_KEY + OPENROUTER_API_KEY (NVIDIA_Nemotron3Ultra_API_Anahtari.txt). Panel Ayarlar > Model'de anahtar var görünüyor.
- NVIDIA varsayılan modeli listede olmayan llama-3.3 yerine nvidia/nemotron-3-ultra-550b-a55b yapıldı (model_mcp.py + panel.py; yedekler .yedek-model-20261223).
- Test: OpenRouter çalışıyor (3,4 sn), NVIDIA chat cevap verdi ("calisiyorum dostum", 23 sn; ping testi bir kez 503 kapasite hatası verdi). xAI anahtarı xAI tarafından "Incorrect API key" ile reddedildi; yenisi gerekirse console.x.ai'den alınıp panelden girilmeli.

- 2026-12-23 port degisikligi: Voltran Solak paneli 3940 -> 3950 tasindi (Serdar istegi; Bukalemun A2A koprusu 8001 portunda ayri calisiyor, cakisma yoktu). Tailscale serve https 3950 (tailnet only): https://s-ms-7c56-2.tailf11b38.ts.net:3950/ . Panel/GUI/README guncellendi, yedekler *.yedek-port-20261223.

## 2026-12-23 Panel arayüz + üslup düzeltmesi (Serdar geri bildirimi)
- Mesaj kutusu büyütüldü: 16px yazı, min 56px, yazdıkça/mikrofonla otomatik genişler (growInp, max %42 ekran).
- Kenar çubuğu açılır/kapanır: üstte ☰; telefonda kayan çekmece, masaüstünde gizle/göster, durum hatırlanır. Geçmiş her zaman localStorage'a kaydedilir, aktif sohbet hatırlanır.
- Ayarlar tek düğme üstte '⚙ Ayarlar'. Modüller/Hazır Sistemler katlanır (kapalı başlar), Sohbetler açık.
- Üslup kuralı (USLUP_KURALI) sunucuda her isteğe eklenir + 7 bot promptuna işlendi; bot sistem promptu artık gerçekten gönderiliyor: doğrudan cevap, akıl/ders yok, yasak diye kestirip atma, yasal/ücretsiz alternatifi adım adım öner, iş istenirse eylem planı önerip onay iste, daha iyi yol görürse iş arkadaşı gibi fikir öner (son karar Serdar'ın).
- Test: py_compile + node --check OK, health OK 3950 (7 modül), Tailscale health OK. OpenRouter chat: IPTV'ye yasak demeden ücretsiz seçenekler; kuruluma VLC+iptv-org planı ve 'başlayalım mı?' NVIDIA 60sn exec sınırını aştı.
- Dürüst not: panel sadece sohbet, araç çalıştıramaz; gerçek eylem için orkestratör/araç bağlantısı gerekir (henüz yok).
- Yedek: panel/panel.py.yedek-arayuz-20261223; betik: panel/duzeltme-20261223.py

- 2026-12-23 panel Unsloth düzeni: sade sol menü (logo, Yeni sohbet, Modüller, Hazır Sistemler, Ortak Hafıza, Web Şablonları başlıkları, Son konuşmalar, altta tek Ayarlar), geniş yazı kutusu içinde + menüsü (botlar + MCP/ayar kısayolları + görev), mikrofon/sesli görev/gönder kutunun içinde, model üstte tek düğme, boş ekranda logo + 'Bugün ne yapalım dostum?'. Modüller Ayarlar>MCP Modüller, hazır sistemler Ayarlar>Hazır Sistemler sekmesinde (durum/aç/başlat korundu). Logo gui/logo.png, /logo.png + favicon. Yedek panel.py.yedek-unsloth-20261223. Port 3950 aynı.

- 2026-12-23 panel mikrofon duzeltmesi: mikrofon 3 dakika (180 sn) acik kalir, geri sayim gostergesi gorunur; Web Speech continuous + durursa otomatik yeniden baslar, sessizlikte kapanmaz; yerel Whisper kaydi da 3 dk. Yazi kaybolmaz, yeni konusma mevcut metnin sonuna eklenir. Sesli gorevde erken gonderme yok; sadece kullanici durdurunca veya 3 dk dolunca gonderir. Yedek panel/panel.py.yedek-mikrofon-20261223, betik panel/mikrofon-duzeltme-20261223.py. Test: py_compile + node --check OK, health OK 3950 (7 modul), sayfa 200.

- 2026-12-23 mikrofon tekrar düzeltmesi: Web Speech onresult artık her olayda metni baştan kuruyor (resultIndex yok), aynı kesin/ara sonuç tekrar eklenmiyor, ara sonuç kesinleşeni içeriyorsa çıkarılıyor; oturum yenilenince kesin metin bir kez işleniyor. 3 dakika ve metni koruma korundu. Yedek panel/panel.py.yedek-mikrofon-tekrar-20261223. JS+Python sözdizimi ve health (3950) OK.

## beyin-mcp (yonetici beyin / orkestrator) (2026-12-23)
- Voltran/beyin-mcp kuruldu: panel 127.0.0.1:3936, MCP 127.0.0.1:3937/mcp
  (bos port kontrolu yapildi), token config.json 600. Baslat
  beyin-mcp/baslat.sh --no-browser, durdur beyin-mcp/durdur.sh, stdio
  scripts/mcp.sh.
- Modeli model-mcp uzerinden cagirir (anahtar kopyalanmaz), tool-calling
  + metin protokolu yedegi. Bagli: kod 3929, gozcu 3931, skill 3922,
  tools 3927, plugin 3924, web 3933, model 3935, orijinal Ortak Hafiza
  8795 (kopya 3925 kapali, iki hafizaya yazilmaz).
- Akis: gorev -> plan -> onay -> uygula -> gozcu -> rapor. Iki mod:
  onayli (varsayilan) ve tam otomatik (arti menusu, rozet gorunur;
  silme gibi geri donusuzde yine sorar). Panel sohbeti beyne bagli,
  adimlar + Onayla/Reddet + Devam et sohbette, gunluk
  durum/sohbet-gunlugu.jsonl. Baglam % gostergesi, %80 ozetleme.
- Test: soru aracsiz cevap, onayli gorevde voltran-test/merhaba.txt
  olustu gozcu temiz, otomatik modda otomatik.txt olustu, 8 birim test.
- IPTV testi (2026-12-23): beyin klasor + 416 kanal listesi + betik
  yapti ama uzun isi yarida birakti (model kodu metin verdi, dongu
  bitti sandi). Asagidaki kalicilik yamasi bu yuzden yapildi.

## IPTV sonucu + gece guncelleme (2026-12-23)
- Beyin IPTV gorevini bitirdi (temiz gorev, otomatik mod, 1 otomatik
  devam): kur.py duzeltildi, 160 kanal test, 97 calisiyor,
  iptv/kanallar.m3u + kanallar.json + index.html (hls.js, arama, koyu
  tema). 8890'da dogrulandi (index 200, 97 kanal). Masaustu kisayolu
  sandbox ev yazma engeline takildi; iptv/IPTV.desktop hazir,
  autostart/kur.sh masaustune kopyalar.
- Her gece 02:00 guncelleme: iptv/guncelle.py (iptv-org TR+FR indir,
  birlestir, paralel test, calisanlari birak, eski liste korunur) +
  voltran-iptv-guncelle.timer (OnCalendar 02:00, Persistent=true:
  bilgisayar kapaliysa acilista telafi) + voltran-baslat.sh telafi
  kontrolu (son guncelleme en son 02:00'den eskiyse calistirir).
  Kurulum tek komut: bash /media/s/PROJELER/Voltran/autostart/kur.sh
  (Voltran acilis + IPTV timer + kisayol; sudo yok).

## beyin envanter + soru ayrimi (2026-12-23)
- Sistem istemine Voltran envanteri eklendi (8 modul + sayilar, panel
  3950, onayli/otomatik mod, hazir sistemler, botlar, mikrofon 3 dk,
  baglam %80 ozetleme, Devam et, gorev kaliciligi, Tailscale :3950).
  tools-mcp yalnizca katalog (calistirmaz), gozcu tam guvenlik denetimi
  degil, skill/plugin otomatik entegrasyon yok; uydurma yetenek/sinir
  yasak.
- Detayli rapor kurali: adimlar, dokunulan dosyalar (tam yol), komut/
  test sonuclari, kalan eksikler; "yaptim bitti" yok. Tarih/saat date
  komutuyla alinir.
- Salt soru eylem degil: "neler yapabiliyorsun" artik eylem sayilmiyor
  (eski hata: "yap" alt dizgisi), zorla arac/otomatik devam yok;
  arama gerekmiyorsa model aracsiz cevap verir. Gercek iste otomatik
  devam/tamamlama kontrolu/adim siniri/ayni hata 3 kez aynen.
- Test (panel, otomatik saglayici -> openrouter deepseek/deepseek-chat):
  soru envantere dayali detayli cevap, adimlar bos (arac yok),
  otomatik_devam 0. Is testi onayli mod: voltran-test/envanter-test.txt
  olustu, gozcu temiz, detayli rapor; model tarihi uydurdu
  (2026-12-24 12:34:56), date kurali bu yuzden eklendi.
- Model notu: panel saglayici "otomatik", model adi bos; beyin sirasi
  openrouter ilk, varsayilan deepseek/deepseek-chat (:free degil,
  ucretli ama ucuz). Model ara ara uydurma sinir ekliyor; guclu model
  secimi Serdar'in karari, degistirilmedi.
- Yedek: beyin-mcp/beyin_mcp.py.yedek-envanter-20261223-2346 (+ test
  yedegi). Yama: beyin-mcp/yama-envanter-20261223.py.

## NVIDIA ilk sira + internet envanteri + sohbet silme (2026-12-23)
- Beyin saglayici sirasi: nvidia (Nemotron 3 Ultra) ilk, sonra
  openrouter, deepseek, gemini, xai, yerel, anthropic. Panelde
  saglayici "otomatik" ise beyin bu zinciri model-mcp'ye gonderir
  (model-mcp zincir destegi eklendi); panelden secim yapilmissa o
  gecerli (test aninda panel secimi "nvidia" idi, bozulmadi).
- TEST SONUCU: ayni soru ("bu platformda neler yapabiliyorsun",
  otomatik) NVIDIA'dan cevap ALAMADI: NVIDIA ucu 404 donuyor
  ("Function ... Not found for account"; model listede gorunuyor,
  anahtar calisiyor, nano modeli 200 veriyor; ultra fonksiyonu
  hesapta su an yok/kaldirilmis olabilir). Iki kez denendi, ikisi de
  404 (0,2 sn). Zincir openrouter deepseek/deepseek-chat'a dustu,
  cevap ~6 sn, aracsiz, envantere uygun; interneti dogru anlatti
  (curl/wget/git ile indirebilirim, web arama/tarayici yok dedi).
  Onceki DeepSeek cevabindaki "internetten indiremem / ucretli API
  kullanamam" uydurmasi bu cevapta yok. NVIDIA cevabi alinamadigi
  icin model karsilastirmasi yapilamadi; ultra geri gelirse sira
  zaten ilk sirada, kendiliginden o cevap verecek.
- Internet gercegi envantere yazildi: kod_calistir ile curl/wget/git
  calisir (dogrulandi: curl https://example.com HTTP/2 200,
  git ls-remote HEAD dondu). Ayri web arama araci ve tarayici
  modulu yok; adres bilinirse curl ile cekilir, arama motoru yok.
- Panel sohbet silme: Son konusmalar listesinde her sohbetin yaninda
  cop dugmesi; onay sorulur (TR/EN), aktif sohbet silinirse yeni bos
  sohbet acilir. Sohbetin beyin oturum kimlikleri artik panelde
  saklanir; silmede beyin kaydi (durum/gorevler/<id>.json) + gunluk
  satirlari da silinir (POST /api/sohbet-sil -> beyin /api/gorev-sil).
  Kimligi saklanmamis ESKI sohbetlerde sadece panel gecmisi silinir,
  beyin kayitlari kalir (hangi kaydin hangi sohbete ait oldugu
  bilinmedigi icin risk alinmadi).
- Test: birim testleri beyin (sira/envanter/gorev_sil) + model
  (zincir) OK; panel JS node --check OK; test oturumu silindi
  (dosya 1, gunluk 2 satir gitti, dogrulandi); panel saglik 8 modul.
- Yedekler: *.yedek-nvidia-sil-20261223-2354. Yamalar:
  beyin-mcp/yama-nvidia-sil-20261223.py,
  beyin-mcp/yama-test-nvidia-sil-20261223.py.

## NVIDIA Super VL + yerel model secimi + dosya/proje (2026-12-24)
- NVIDIA katalogu (33 model) test edildi: kimi-k3.1-pro, qwen4-35b-a3b,
  glm-5.3-flash 45 sn'de cevap vermedi (timeout); nemotron-3.5-super-vl-
  120b-a12b 5,8 sn'de cevap verdi. Varsayilan NVIDIA modeli Ultra yerine
  Super VL yapildi (Ultra hesapta 404; geri gelirse elle degistirilir).
  Beyin sirasi ayni: nvidia ilk, sonra openrouter, deepseek, gemini,
  xai, yerel, anthropic.
- Nemotron thinking acikken 1024 token dusunmeye gidip bos cevap
  veriyordu; model-mcp artik NVIDIA Nemotron'da enable_thinking=false
  gonderiyor. Test: ayni soru 13,1 sn NVIDIA Super VL, aracsiz, envantere
  uygun; proje isi 11,9 sn, arac cagrisi + gozcu temiz.
- Yerel durum (2026-12-24): Ollama 11434 acik (9 model, yuklu yok),
  LM Studio 1234 kapali, Unsloth 8888 acik (Ternary-Bonsai-2.5-27B-GGUF
  Q2_0 yuklu, llama-server). nvidia-smi sandbox'ta NVML hatasi veriyor,
  VRAM olculemedi.
- Panel Ayarlar>Model: Yerel model secimi (Ollama/LM Studio/Unsloth
  listesi, kapali servis "calismiyor" gorunur), secim kalici
  (ayarlar.json yerel_model/yerel_kaynak + model-mcp/.env YEREL_MODEL/
  YEREL_BASE_URL). Secili model ust saglayici listesinde ve kartta adiyla
  gorunur. Ilk acilista yuklu model secildi: Unsloth Ternary-Bonsai.
  Beyin zincirde yerele duserse de secili model kullanilir.
- Dosya/klasor secimi: + menu > Dosya sec / Klasor sec; PROJELER icinde
  sunucu tarafi secici, secilenler mesaj kutusunda etiket, kaldirilabilir.
  Sinir: dosya 20000, toplam 60000 karakter, klasorde 200 dosya listesi;
  .env/config/sir icerigi baglama konmaz (kilit isareti).
- Projeler: sol menude Projeler bolumu; kayitli projeler alt alta,
  tiklayinca aktif (belirgin isaretli), + dugmesi yeni proje acar
  (var olan klasor adi yazilirsa o kayda alinir). Aktif proje kalici
  (ayarlar.json aktif_proje/kayitli_projeler); beyin isleri aktif proje
  klasorunde yapar. Proje yok = PROJELER koku.
- Test projesi: /media/s/PROJELER/voltran-test-proje (README + test.txt,
  silinmedi). NOT: panel MuseLink sandbox oturumundan baslatilirsa
  PROJELER kokune yeni klasor acamaz (izin); kendi baslaticisindan
  acilinca calisir. Var olan klasoru secmek her durumda calisir.
- Yedekler: *.yedek-nvidia-yerel-20261224-0002,
  *.yedek-dosya-proje-20261224-0010, panel.py.yedek-proje-liste-*.
  Yamalar: yama-nvidia-yerel-20261224.py, yama-dosya-proje-20261224.py.

- 2026-12-24 bağlam yönetimi güçlendirildi: %80 özetleme artık görev döngüsü içinde de çalışıyor, model özetleyemezse yerel yedek özet kullanılıyor, eski mesajlar beyin-mcp/durum/baglam-arsiv/ altına arşivleniyor (silme yok), özetler oturum kaydında tutuluyor. Yedek: beyin_mcp.py.yedek-baglam-20261224

## 2026-12-24 Beyin, guvenlik, akis ve guvenilirlik iyilestirmeleri
- Gizli dosya korumasi: kod-mcp, tools-mcp, plugin-mcp, web-mcp, gozcu-mcp,
  panel ve beyin-mcp gizli dosya filtresi genisletildi (.env*, config.json*,
  config.toml*, panel-sifre*, *.pem*, *.key*, id_rsa*, id_ed25519* okunamaz).
  ortak-hafiza/config.json.yedek-* izinleri 600 yapildi.
- Coklu arac cagrisi: beyin-mcp artik bir turda donen tum arac cagrilarini
  sirayla isliyor; onay veya gozcu kritik bulgusunda kalanlar kuyrukta bekleyip
  onay sonrasinda suruyor.
- Canli adim akisi ve Durdur: panelde gorev calisirken adimlar canli gorunur,
  Durdur dugmesi calisan gorevi temizce durdurup kaydeder (Devam et ile surer).
- Guvenilirlik: autostart/voltran-gozetmen.sh ve voltran-solak.service
  (Type=simple, Restart=on-failure) coken modulleri yeniden baslatir. Tum
  Python modullerinde 512 KB sinirli donen istek logu (.run/istek.log) acildi.
- Duzen: yedek ve yama dosyalari silinmeden _yedekler/ altina tasindi;
  yerel git deposu kuruldu (uzak depo yok, sir dosyalari .gitignore disinda).
- Eski metinler guncellendi (panelde sifre olmamasi kisisel Tailscale agi icin
  Serdar'in tercihi). Web arama araci simdilik eklenmedi (arama-ajan ayri
  incelenecek).

## 2026-12-24 talimat-mcp baglantisi
- speckit-unsloth -> Voltran/talimat-mcp tasindi, port 3939 (panel+MCP, localhost).
- Beyne 7 arac eklendi (toplam 25): talimat_uret, sartname_yaz, netlestir,
  plan_yaz, gorev_bol, talimat_proje_listele, bos_port_oner. Yazma araclari
  onayli modda onay ister. Panel modul listesi, calistir/durdur, autostart ve
  gozetmen listelerine eklendi. Beyin SISTEM metnindeki eski "arama araci yok"
  satiri duzeltildi (web_ara var, tarayici modulu yok).
- Test: saglik 3939 ok, tools/list 7 arac, talimat_uret test projesi uretti
  (talimat-mcp/specs/voltran-baglanti-testi/), beyin health arac_sayisi=25,
  moduller.talimat=true, panel 200. Eski bagimsiz 8793 sunucusu kapatildi.
- Sinir: uretim kural tabanli sablon; model zekasi yok, ciktiyi beyin modeli
  fikre gore zenginlestirmeli.

## 2026-12-24 otomatik paralel/sirali arac yurutme
- Beyin kuyrugu otomatik gruplanir: bagimsiz okuma/arama araclari en cok
  4'u ayni anda paralel (BEYIN_MAX_PARALEL_ARAC ile 1-8), yazma/komut/
  kopyalama/hafiza-talimat yazma ve onay isteyen cagrilar bariyer olup
  sirayla calisir. web_incele/web_ara, birebir tekrar ve onceki cagri
  isareti bagimli sayilir. Sonuclar modele orijinal sirayla islenir;
  gozcu/onay akisi degismedi. Panel adimlarinda "paralel calisti" gorunur.
- Test: beyin-mcp/test_paralel_arac.py OK (3 okuma ayni anda, onay
  bariyeri, hata izolasyonu); test_coklu_ve_durdur + test_gozcu_kontrol OK.
  Canli: kod_ara+plugin_ara+web_sablon_ara paralel, sira korundu.
  Beyin yeniden baslatildi, health ok (25 arac, 10 modul).
- Sinir: paralellik yalniz okuma/arama; bagimsiz yazmalar da guvenlik
  icin sirali. Calisan paralel grubun ortasinda Durdur, grup bitince
  etkili olur (MCP cagrisi yariyolda kesilmez).

## 2026-12-24 arama-mcp dort iyilestirme
- Ozet modeli: ARAMA_ANSWER_MODELS sirasi
  qwen3-8b-abliterated:latest -> qwen3-4b-abliterated:latest (eski) -> llama3.2:1b -> qwen2.5:0.5b.
  Ilk kurulu model kullanilir; hata verirse siradaki denenir. 14B secilmedi: Unsloth
  ekran kartinda ~8,7 GB tuttugu icin 14B sigmazdi; 8B ~5,8 GB (%82 GPU / %18 CPU).
  Sicaklik 0.1 (ARAMA_ANSWER_TEMPERATURE). Istem: sayilar yalnizca kaynaklardan,
  sayi iceren cumlede [n], celiskide taze kaynak esas, Turkce soruya Turkce cevap.
  Cevaptaki sayi kaynaklarda yoksa bir kez yeniden uretilir; yine tutmazsa ilk
  kaynagin metni oldugu gibi [1] ile verilir (extractive).
- Taze kaynaklar (yeni kanal "guncel", app/fresh.py; anahtar gerektirmez):
  hava -> Open-Meteo; haber -> Google News RSS (son 3 gun) + SearXNG haber
  kategorisi (time_range=day, olmazsa week); fiyat -> CoinGecko (kripto),
  Frankfurter/ECB (doviz), SearXNG taze web (time_range=week/month).
  Dis istekler SSRF korumali safe_get ile yapilir. Hava/haber/fiyat sorgularinda
  taze kaynaklar one alinir. Ayni adresli eski web ozeti yerine taze veri tutulur.
- Panel adimi: beyin web_ara cagirinca adimlarda
  '🔎 Web araması: "aranan kelimeler" → N kaynak' gorunur (derin aramada "(derin)").
  web_incele: '🔍 Web inceleme: "baslik" (adres)'.
- Kaynak numaralari: beyin web_ara sonucunu modele okunur bicimde verir
  (arama cevabi + ayni numaralarla [n] baslik / adres / ozet listesi). Sistem
  isteminde numara koruma kurali var. Son cevapta govdede gecen [n] numaralari
  icin "Kaynaklar:" listesi kayitli baslik + URL ile beyin tarafindan yazilir
  (model URL yerine yayinci adi yazsa bile). Ayni gorevde 2. aramadan itibaren
  numaralar [B1], [C1] diye oneklenir.
- Test: arama-mcp 34 kontrol gecti. Beyin MCP (beyin_gorev) uctan uca:
  Lyon hava sorusu -> adim '🔎 Web araması: "Lyon bugün hava durumu" → 12 kaynak',
  cevap 5,7 / 10,1 / 5,3 °C [1] + Kaynaklar [1] Open-Meteo URL.
  Fransa haber sorusu -> adim '🔎 Web araması (derin): ...', cevap [2][3][4][5][6][9]
  + Kaynaklar listesi URL'lerle. test_beyin_mcp eski "web arama araci" ifadesi
  yuzunden kaliyordu; beklenen metin "web_ara araci VAR" olarak guncellendi.
- Sinir: Google News baglantilari news.google.com yonlendirme adresleri; ECB kuru
  gunluk referans kuru; beyin bazen aramayi Ingilizce kelimelerle yapar
  ("Paris weather forecast tomorrow"); test gorevleri beyin kayitlarinda kaldi
  (silinmedi).

## 2026-12-24 22:02 - Panel cevabi harf harf (token token) akis + uctan uca test
- model-mcp: yeni uc POST /api/sohbet-akis (3934, sadece 127.0.0.1). Saglayiciya
  stream=True ile istek atar, NDJSON olaylari dondurur: basladi / parca (yalnizca
  asistan metni) / bitti (tam cevap + arac_cagrilari) / hata. OpenAI uyumlu SSE ve
  Anthropic SSE ayristirilir; arac cagrisi parcalari toplanir, metin olarak
  gonderilmez. Yedek zinciri tool_sohbet ile ayni; yarida koparsa elde olan verilir.
- beyin-mcp: model_cagir canlida model-mcp akis ucunu kullanir (testler mcp_call'u
  degistirdiginde eski yol). Parcalar oturum['akis'] alanina yazilir; <think>
  bloklari ve arac JSON'u gizlenir, arac cagrisi gelirse akan metin temizlenir.
  Durdur (iptal) akisi ~0,5 sn icinde keser (select ile bekleme; soket zaman asimi
  tamponlu okuyucuyu bozdugu icin kullanilmadi - ilk surumdeki takilma buydu).
  gorev-durum cevabina akis/akis_no eklendi. Yeni SSE ucu GET /api/gorev-akis.
  Akis ucu yoksa (404) eski tek parca cagriya doner. BEYIN_AKIS=0 ile kapatilir.
- panel: GET /api/chat-akis beyin SSE akisini tarayiciya aktarir (token tarayiciya
  gitmez). Arayuz EventSource ile dinler, olmazsa 400 ms yoklamaya gecer. Akan
  metin ayni bot balonunda guncellenir (tekrar yok), yanip sonen imlec, adimlar
  altta; bitince son cevap (Kaynaklar listesi dahil) yerine yazilir. Durdur
  dugmesi gorev calisirken gorunur.
- Testler: model-mcp/test_model_akis.py, beyin-mcp/test_akis.py, panel/test_akis.py
  (yeni). Tum mevcut paketler gecti (model 12, beyin 5 dosya, panel 3 dosya,
  arama-mcp 34 kontrol).
- Uctan uca (panel 3950, bulut: nvidia nemotron): "Kediler neden mirlar?"
  tarayicida 28 artan metin parcasi (1,35-4,42 sn), 4,73 sn'de tam cevap.
  Durdur: tarayicida dugmeye tiklandiktan 0,31 sn sonra durdu, durum
  'durduruldu' kaydedildi, Devam et dugmesi gorundu.
- Panel saglayici secimi xai; xAI anahtari gecersiz (400). yedek=True oldugu icin
  calisan bulut modeline (nvidia) geciyor ve akis orada suruyor.
- Sinir: Devam et / Onayla sonrasi cevap hala tek parca gelir (bu yollar
  senkron). Panelin aktif projesi voltran-test-proje oldugu icin bazi bilgi
  sorulari eylem sayilip otomatik devam/onay isteyebiliyor (onceki davranis).

## 24 Aralik 2026 — 5 Eksik Yetenek Tamamlandi (Bulut Varsayilan, Onay/Devam Akisi, Canli Durum, Katalog Kur, Headless Tarayici)
- **Varsayilan bulut saglayici:** Panelde kayitli `xai` (400 hatasi veren anahtar) yerine `openrouter` (`deepseek/deepseek-chat`) varsayilan yapildi (`panel/ayarlar.json` ve `panel/panel.py` `DEFAULTS`). NVIDIA NIM ile karsilastirildi; OpenRouter arac cagrisinda daha kararli calisti, ayrica `beyin-mcp` `metin_arac_ayikla` XML `<tool_call>` bicimini de okuyacak sekilde genisletildi. `beyin-mcp` sistem promptu calisan/anahtarsiz saglayicilari gercek duruma gore guncellendi.
- **Devam et & Onayla sonrasinda canli akis:** `beyin-mcp`'ye `/api/devam-baslat` (`devam_et_arka`) ve `/api/onay-baslat` (`onay_ver_arka`) uclari eklendi (`_arka_aktif` ile yaris kosulu giderildi); `panel/panel.py`'de `/api/beyin-devam-baslat`, `/api/beyin-onay-baslat` ve JS `beyinOnay`/`beyinDevam` ayni `gorevIzle` SSE + `Durdur` yoluna baglandi.
- **Canli modul & saglayici durumu (`modul_durumu`):** `beyin-mcp/yeni_araclar.py` icinde onaysiz, paralel (14 is parcacigi) saglik araci eklendi; tum Voltran modulleri (3921-3939, panel 3950, Ortak Hafiza 8795) ve `model-mcp` saglayicilarini tek cagrida raporlar. Ayrica `skill-mcp` `server.token` okuma duzeltildi.
- **Katalog kurulumu (`katalog_kur`):** `skill`, `plugin`, `tools`, `web` kataloglarindaki ogeleri PROJELER altindaki aktif proje klasorune guvenle kuran onayli arac eklendi (yol kacisi, korunan klasor ve gizli dosya filtreleri dahil).
- **Headless tarayici JS sayfa okuyucu (`web_sayfa_oku`):** Playwright + sistem Google Chrome ile genel `http(s)` sayfalarini JS renderli okuyan, SSRF korumali (`127.0.0.1`, `localhost`, ozel IP, CGNAT/Tailscale, `file://` engelli), enjeksiyon satir temizlikli ve guvenilmez-veri sinirli arac eklendi (HTTP yedekli).
- **Testler:** `beyin-mcp/test_yeni_yetenekler.py` (5/5), tum `beyin-mcp`, `panel` (JS `node --check` dahil) ve `model-mcp` testleri (12 paket) gecti. Canli panel (3950) testinde `openrouter` ile `modul_durumu` (3,82 sn, 19 SSE parcasi) ve `Devam et` SSE akisi (1,49 sn, 4 SSE parcasi) dogrulandi.

## 2026-12-24 — Etkileşimli Tarayıcı, X11 Masaüstü Kontrolü, Sert Finansal Engel ve Emülatör Destekli Oyun Öğrenme

- **Yeni modül:** `beyin-mcp/etkilesim_araclari.py` ve `beyin-mcp/beyin_mcp.py` entegrasyonu.
- **Etkileşimli Tarayıcı (`tarayici_*`):** Kalıcı Playwright + Google Chrome oturumu (5 dk boşta kalınca otomatik kapanır): `tarayici_ac`, `tarayici_ekran`, `tarayici_tikla`, `tarayici_yaz`, `tarayici_kapat`. SSRF korumalı, çıktılar enjeksiyon temizlemeli ve ekran görüntüleri `/tmp/voltran-ekran/` altında.
- **X11 Masaüstü Kontrolü (`masaustu_*`):** `s-MS-7C56` X11 (`DISPLAY=:0`, `XTest v2.2`, `PIL.ImageGrab`) üzerinde ek kurulum/sudo olmadan çalışan `masaustu_ekran`, `masaustu_tikla`, `masaustu_tus`. Ekran sınır kontrolü, 120 işlem/dk hız sınırı ve tehlikeli sistem kısayol engeli (`Ctrl+Alt+Del`, `Super+L`, `Alt+F4`, `Ctrl+Alt+F*`, `Ctrl+Alt+Backspace`) aktif.
- **Sert Finansal / Ücretli İşlem Engeli:** Ödeme, bankacılık, PayPal/Stripe, checkout, mağaza/shop, oyun içi satın alma (elmas/altın/coin), abonelik, kredi kartı numarası ve IBAN girişleri onay dahi sormadan kod tarafında sert engellenir (`SERT ENGEL`).
- **Dengeli Onay Süzgeci:** Normal tıklama, kaydırma, arama kutusuna yazma, ekran görüntüsü, masaüstü oyun kontrolü ve `oyun_profili` onay istemez. Yalnızca finansal olmayan hassas işlemler (kayıt/giriş/form gönderme, API anahtarı oluşturma, şifre alanı) onaylı modda onay ister; hesap silme tam otomatik modda bile onay ister.
- **Oyun Öğrenme & Emülatör Profili (`oyun_profili`):** `beyin-mcp/durum/oyunlar/` altında emülatör tipine göre (`RetroArch`, `Dolphin`, `PCSX2`, `PPSSPP`, `MAME`, `Wine`, `tarayici`, `native` vb.) tuş ve strateji kayıtları. `SISTEM` istemine oyun oynamadan önce `oyun_profili` kontrolü, `web_ara` aramalarında emülatör tipini asla unutmama ve kaydetmeden oynamaya başlamama kuralı eklendi.
- **Testler:** `test_etkilesim.py` + tüm `beyin-mcp` (8 paket) ve `panel` (4 paket) testleri geçti.
