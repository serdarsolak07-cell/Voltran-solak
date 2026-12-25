# Voltran Solak Panel v2

Spring tarzı chat arayüzü + detaylı ayarlar. http://127.0.0.1:3950 (sadece localhost)
Başlat: `bash baslat.sh` · Durdur: `bash durdur.sh` · Python stdlib, bağımlılıksız.

## Bölümler
- **Chat:** çoklu sohbet geçmişi (tarayıcıda), markdown, kopyala/oku, Enter gönderir.
- **🤖 Bot menüsü (mikrofon yanı):** Voltran Solak, Kodcu, Gözcü, Webci, Hafıza,
  Araştırmacı, Sesli Görev. Bot; sistem promptu + görev ayarını değiştirir.
- **🎤 Mikrofon:** tarayıcı Web Speech veya yerel Whisper (turkce-ses 8896).
- **🎙️ Sesli görev:** konuş → otomatik gönder → cevap sesli okunur.
- **⚙ Ayarlar:**
  - Genel: tema (koyu/açık/mor), vurgu rengi, yazı boyutu, dar sidebar, yenileme.
  - Model: sağlayıcı, görev, model adı, sıcaklık, max token, yedek zinciri,
    sistem promptu; 7 sağlayıcı için anahtar kaydet/sil (model-mcp/.env, 600,
    değer panele dönmez), özel base_url, test, model listesi.
  - MCP Modüller: 8 modülün panel/MCP adresi, stdio komutu, başlat/durdur/yeniden.
  - Ses: mikrofon motoru, dil, otomatik gönder; TTS motoru (tarayıcı/Piper/XTTS),
    otomatik oku, hız/perde, yerel ses servisi başlat/durdur, ses testi.
  - Sohbet: geçmiş sakla, Enter ayarı, geçmiş mesaj sayısı, dışa aktar/temizle.
- **Hazır Sistemler (sol menü):** Spring 3000, Freefall 8866, Parçalayıcı 8799,
  Ortak Hafıza orijinal 8795, Castcut 47832, Türkçe Ses 8895, Unsloth 8888,
  Ollama 11434, goose, ThinkRail 24243, Yatırım 8092, Fransa Gizlilik 5055,
  DeepSeek Harness 3080, Capy. Durum noktası + aç bağlantısı + başlat (whitelist).

Ayarlar `ayarlar.json` (600) içinde saklanır. Host/Origin kontrolü var.
Chat, model-mcp (3935) üzerinden konuşur; anahtar girilince doğrudan model cevaplar.

- **Dil:** Panel sağ üstünde görünür **TR | EN** düğmeleri (2026-12-25) + ⚙ Ayarlar → Genel → Arayüz dili. Seçim kalıcı kaydedilir (ayarlar.json), aktif dil vurgulanır.
- **GUI:** masaüstü kısayolu / `gui/` klasörü (otomatik kurulum Win/Linux/Mac).

## Sohbet silme (2026-12-23)
- Son konusmalar listesinde her sohbetin yaninda cop dugmesi var;
  onaydan sonra sohbet silinir, aktif sohbetse yeni bos sohbet acilir.
  Sohbetin beyin oturum kimlikleri saklanir ve silmede beyin
  kayitlari da silinir (/api/sohbet-sil). Eski sohbetlerde kimlik
  yoksa sadece panel gecmisi silinir. TR/EN cevirileri var.

## Yerel model + dosya/proje (2026-12-24)
- Ayarlar > Model: yerel model secimi (Ollama/LM Studio/Unsloth,
  kapali servis gorunur), kalici; secili model adi ust listede gorunur.
- + menu: Dosya sec / Klasor sec (PROJELER icinde secici, etiketler,
  sinirlar ve .env korumasi arayuzde yazar).
- Sol menu Projeler: kayitli projeler alt alta, tikla aktif yap,
  + ile yeni proje. Aktif proje kalici, beyin isleri orada yapar.
