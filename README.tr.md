<div align="right">

**🇹🇷 Türkçe** &nbsp;|&nbsp; **[🇬🇧 English](README.md)**

</div>

<div align="center">

<img src="gui/logo.svg" alt="Voltran Solak logosu" width="160">

# Voltran Solak

### Modüler, önce-yerel bir yapay zekâ ajan sistemi — tek panel, çok MCP modülü

*Beceriler, eklentiler, araçlar, kod, web, hafıza, ses ve telefon kontrolü;
her biri kendi modülünde, MCP ile birbirine bağlı. Bir parça bozulursa
geri kalanı çalışmaya devam eder.*

![Panel](https://img.shields.io/badge/panel-127.0.0.1%3A3950-blue)
![Modüller](https://img.shields.io/badge/mod%C3%BCl-17-green)
![Araçlar](https://img.shields.io/badge/beyin%20arac%C4%B1-78-orange)
![Dil](https://img.shields.io/badge/aray%C3%BCz-TR%20%7C%20EN-purple)
![Önce yerel](https://img.shields.io/badge/%C3%B6nce--yerel-evet-success)

</div>


**Anahtar kelimeler:** yapay zeka ajanı, yerel yapay zeka asistanı, MCP, Model Context Protocol, çok ajanlı sistem, kendi bilgisayarında AI, Ollama, LM Studio, yerel LLM, yapay zeka otomasyonu, tarayıcı otomasyonu, telefon kontrolü, sesli asistan, Türkçe yapay zeka asistanı, tersine mühendislik, binary analiz, dosya parçalayıcı

---

## 🚀 Hızlı başlangıç (3 adım)

> **Gerekenler:** Python 3.10+ (3.12 önerilir), Node.js 22+.
> Tam test edilen platform Linux'tur; Windows/macOS'ta çekirdek
> (panel + Python modülleri) aşağıdaki çapraz-platform betikleriyle çalışır.
> Chrome/Chromium yalnızca tarayıcı modülleri için gerekir.
> Sohbet için bir model gerekir: ücretsiz/ücretli bir API anahtarı
> **veya** yerel model (Ollama / LM Studio / Unsloth).

| Adım | 🐧 Linux | 🍎 macOS | 🪟 Windows |
|---|---|---|---|
| **1. Kur** | `bash kurulum.sh` | `bash kurulum.sh` | `kurulum.bat` çift tıkla (veya `py kurulum.py`) |
| **2. Başlat** | `bash voltran-calistir.sh` | `python3 voltran_baslat.py` | `voltran-baslat.bat` çift tıkla (veya `py voltran_baslat.py`) |
| **3. Aç** | http://127.0.0.1:3950 | http://127.0.0.1:3950 | http://127.0.0.1:3950 |

Kurulum otomatiktir: Python/Node kontrolü yapar, sanal ortamları
oluşturur, Node paketlerini kurar ve `skill-mcp`'yi derler.
Hiçbir şey bir yere yüklenmez. Windows'ta Python kurarken
**“Add python.exe to PATH”** seçeneğini işaretle, Node.js 22+'ı
https://nodejs.org/ adresinden kur. macOS'ta:
`brew install python@3.12 node` (veya resmi kurulum dosyaları).

> **Platform dürüstlüğü:** Linux 17 modülün hepsini başlatır.
> Çapraz-platform başlatıcı (`voltran_baslat.py`) Windows/macOS'ta
> çekirdek Python modüllerini + paneli + aramayı başlatır; Node
> tarayıcı modülleri ve telefon kontrolü Linux'ta test edilmiştir,
> başka sistemlerde yol ayarı (Chrome/adb konumu) isteyebilir.

Her şeyi durdurmak için:

```bash
bash voltran-durdur.sh
```

Zaten çalışan parçalar ikinci kez açılmaz; başlatma betiğini tekrar
çalıştırmak güvenlidir.

### İlk açılışta yapılacaklar

1. **http://127.0.0.1:3950** adresini aç.
2. Dil: panelin **sağ üstündeki** görünür **TR | EN** düğmelerini
   kullan (veya Ayarlar → Genel → Arayüz dili).
3. Model ekle: **⚙ Ayarlar → Model** → bir API anahtarı yapıştır
   (DeepSeek, Gemini, NVIDIA NIM, OpenRouter, xAI, Anthropic…)
   **veya** yerel Ollama/LM Studio/Unsloth modeli seç.
   Anahtarlar yalnızca kendi bilgisayarında `model-mcp/.env`
   içinde (izin `600`) saklanır, panelde geri gösterilmez.
4. İsteğe bağlı: **⚙ Ayarlar → Hazır Sistemler → 🔍 Bilgisayarı
   tara ve ekle** ile yerel programlarını/servislerini keşfet ya da
   **➕ Kendi programını ekle** formuyla kendin ekle.
5. Merhaba de. Beyin işi doğru modüllere yönlendirir.

---

## 🧩 İçinde ne var?

Voltran tek büyük program değildir. Bağımsız **MCP modüllerine**
bağlı bir **beyindir** (orkestratör). Her modülün kendi klasörü,
kendi başlat/durdur betiği ve kendi localhost portu vardır; tek
başına geliştirilebilir, yeniden başlatılabilir, değiştirilebilir.

```mermaid
flowchart LR
    U([Sen]) --> P[Panel<br/>127.0.0.1:3950]
    P --> B[Beyin / Orkestratör<br/>beyin-mcp 3936]
    B --> M[Model kapısı<br/>model-mcp 3934]
    M --> API[Bulut API'leri<br/>veya yerel Ollama]
    B --> S[skill-mcp 3921]
    B --> PL[plugin-mcp 3923]
    B --> T[tools-mcp 3926]
    B --> C[kod-mcp 3928]
    B --> G[gozcu-mcp 3930]
    B --> W[web-mcp 3932]
    B --> A[arama-mcp 3938]
    B --> TA[talimat-mcp 3939]
    B --> MO[mobilerun 3940]
    B --> BA[bakim-mcp 3941]
    B --> BR[tarayici-mcp 3942]
    B --> DT[devtools-mcp 3943]
    B --> HR[headroom-mcp 3944]
    B --> PA[parcalayici-mcp 3945]
```

| Modül | Port | Ne yapar |
|---|---|---|
| **panel** | 3950 | Sohbet arayüzü, ayarlar, modül kontrolü, TR \| EN düğmesi |
| **beyin-mcp** | 3936/3937 | Orkestratör beyin, görev yönlendirme, paralel araçlar |
| **model-mcp** | 3934/3935 | Model kapısı: bulut sağlayıcılar + yerel modeller, yedek zinciri |
| **skill-mcp** | 3921/3922 | Beceri kataloğu (beceri ara / oku / doğrula) |
| **plugin-mcp** | 3923/3924 | Eklenti kataloğu |
| **tools-mcp** | 3926/3927 | Genel araç kataloğu |
| **kod-mcp** | 3928/3929 | Kod arama/okuma/yazma (onaylı) |
| **gozcu-mcp** | 3930/3931 | Gözcü: inceleme, sır tarama, onay kapısı |
| **web-mcp** | 3932/3933 | Web / site şablonları |
| **arama-mcp** | 3938 | Kaynaklı web araması |
| **talimat-mcp** | 3939 | Şartname / plan / görev / talimat üretici (SpecKit) |
| **mobilerun** | 3940 | ADB ile Android telefon kontrolü (ekran, dokunma, kaydırma) |
| **bakim-mcp** | 3941 | Sağlık, etkinlik akışı, rutinler, bağlayıcılar |
| **tarayici-mcp** | 3942 | Playwright MCP tarayıcı otomasyonu (izole profil) |
| **devtools-mcp** | 3943 | Chrome DevTools MCP, slim (izole profil) |
| **headroom-mcp** | 3944 | Headroom token sıkıştırma: araç çıktısı/log/JSON modele gitmeden sıkıştırılır, orijinal hash ile geri çağrılır, istatistik (3 beyin aracı) |
| **parcalayici-mcp** | 3945 | Evrensel dosya/program parçalayıcı (Parçalayıcı + REA): klasörü veya tek dosyayı (exe/dll/ELF/APK/arşiv/PDF/SQLite/wasm…) **çalıştırmadan** parçalar, önemli parçaları raporlar, seçilenleri onayla çıkarır; isteğe bağlı REA (Reverse Engineer Anything) MCP derin incelemesi (7 beyin aracı) |
| **ortak-hafiza** | 3925 | Ortak hafıza kopyası (varsayılan kapalı) |

Bütün portlar yalnızca **127.0.0.1**'e bağlıdır. Varsayılan olarak
hiçbir şey internete açılmaz.

### Öne çıkanlar

- 🤖 **Görev modları:** Genel, Kod, Görsel, Yerel, Ucuz, Zor iş ve
  telefon/masaüstü oyunları için 🎮 Oyuncu modu.
- 🛡️ **Onaylı mod:** dosya yazma ve komutlar onayını isteyebilir;
  gözcü modülü işi bağımsız inceler.
- **Paralel araçlar:** bağımsız okuma/arama çağrıları paralel
  çalışır (en fazla 4); yazmalar her zaman tek tek yapılır.
- 🔬 **Parçalayıcı + REA:** bir program klasörünü veya tek dosyayı
  (exe/dll/ELF/APK/arşiv/PDF/SQLite/wasm…) **çalıştırmadan** parçalar,
  önemli parçaları raporlar; seçilen parçalar yalnızca onayınla çıkarılır.
  İsteğe bağlı REA MCP bağlantısı derin statik inceleme ekler.
- 🧠 **Ortak Hafıza:** ajanlar ortak hafızayı okur/yazar; ilgili
  kayıtlar her turun başında otomatik çekilir.
- 🎤 **Ses:** tarayıcı konuşması veya yerel Whisper STT +
  Piper/XTTS TTS.
- 📱 **Telefon bağlantısı:** Ayarlar → Telefon Bağlantısı'ndan
  Wi-Fi ADB, USB kablosu veya QR eşleştirme.
- 🔗 **Google (isteğe bağlı):** Gmail / Takvim / Drive, salt-okunur;
  yalnızca kendi OAuth belirtecini eklersen bağlanır.
- 🌍 **İki dilli arayüz:** Türkçe ve İngilizce; panelin sağ
  üstündeki **TR | EN** düğmeleriyle her an değiştirilebilir.
- 🖥️ **Hazır Sistemler + otomatik tarama:** Ayarlar → Hazır
  Sistemler, *senin* bilgisayarındaki yerel programları/servisleri
  canlı durum noktası, aç bağlantısı ve başlat düğmesiyle listeler.
  **🔍 Bilgisayarı tara ve ekle** düğmesine bas; Voltran çalışan
  yerel web servislerini (Ollama, n8n, ComfyUI, Jupyter, …) bulup
  kendiliğinden ekler, masaüstü kısayollarını da tek tıkla
  ekleyebileceğin adaylar olarak gösterir. **➕ Kendi programını
  ekle** formuyla (ad + adres/port + isteğe bağlı başlatma komutu)
  istediğin programı kendin de ekleyip sonra silebilirsin. Listen
  yalnızca kendi bilgisayarında `panel/kullanici-sistemleri.json`
  içinde saklanır (repoya girmez); yeni kurulumda boş başlar ve
  yazarın bilgisayarından değil, seninkinden dolar.

---

## 🛠️ Kurulum ayrıntısı

`kurulum.py` (`kurulum.sh` / `kurulum.bat` / `kurulum.ps1` ile) yalnızca şunları yapar:

1. `python3` ve `node`/`npm` var mı bakar, eksikse söyler.
2. Gereken modüller için Python sanal ortamı oluşturur
   (`arama-mcp/.venv`, `ortak/.venv`, `mobilerun/.venv`) ve o
   modülün `requirements.txt` dosyasını kurar.
3. Node modüllerinde (`skill-mcp`, `tarayici-mcp`, `devtools-mcp`)
   `npm install` çalıştırır ve `skill-mcp`'yi derler.
4. Başlatma komutunu yazar. Servis **başlatmaz**, anahtar istemez,
   hiçbir şey yüklemez.

Python modüllerinin çoğu yalnızca standart kütüphane kullanır,
kurulum bile gerekmez.

İsteğe bağlı ekler:

| Ek | Ne için |
|---|---|
| Google Chrome / Chromium | `tarayici-mcp`, `devtools-mcp` |
| `adb` (Android platform-tools) | `mobilerun` telefon kontrolü |
| `qrencode` | Panelde QR telefon eşleştirme |
| Ollama / LM Studio / Unsloth | tamamen yerel modeller |
| SearXNG | `arama-mcp` web arama arka ucu |

### Tek modül çalıştırma

Her modül tek başına da çalışabilir:

```bash
bash panel/baslat.sh        # yalnızca panel  -> http://127.0.0.1:3950
bash beyin-mcp/baslat.sh    # yalnızca beyin
bash panel/durdur.sh        # paneli durdur
```

### Masaüstü kısayolu

`Voltran-Solak.desktop` her şeyi başlatır ve paneli açar.
İlk kullanımda sağ tık → "Başlatmaya İzin Ver" gerekebilir.

---

## 🔐 Güvenlik notları

- Panel ve modüller yalnızca **127.0.0.1** dinler; panel ayrıca
  Host/Origin kontrolü yapar.
- API anahtarları `model-mcp/.env` içinde (izin `600`) durur,
  panelde geri gösterilmez, `.env` dosyaları git'e girmez.
- Tarayıcı modülleri **izole profil** kullanır — giriş yaptığın
  oturumların açılmaz.
- Telefon kontrolünde sert finansal engel vardır: ödeme/mağaza/
  banka ekranlarına dokunulmaz.
- Bir kopyayı yayınlamadan önce sır taraması yap ve `.gitignore`
  dosyasını kontrol et — kişisel ayarlar, veritabanları, loglar ve
  `website-templates/` klasörü varsayılan olarak dışarıdadır.

---

## 🧪 Testler

```bash
python3 panel/test_dil.py       # TR | EN düğmesi + dil kalıcılığı
python3 panel/test_telefon.py   # telefon bağlantısı / QR
python3 panel/test_google.py    # Google ayar sekmesi
python3 panel/test_oyuncu.py    # oyuncu modu
```

Her modül klasöründe kendi `test_*.py` dosyası da vardır.

---

## ❓ Sorun giderme

| Sorun | Çözüm |
|---|---|
| Panel açılmıyor | `bash voltran-calistir.sh`, sonra `http://127.0.0.1:3950` aç. `panel/panel.log` dosyasına bak. |
| Bir modül kırmızı/kapalı | Ayarlar → MCP Modüller → Başlat. Logu `<modül>/.run/` içinde. |
| "Model yok / anahtar yok" | Ayarlar → Model: API anahtarı ekle veya Ollama başlatıp yerel model seç. |
| Port kullanımda | Başka kopya çalışıyor; `bash voltran-durdur.sh`, sonra tekrar başlat. |
| Telefon bağlanmıyor | Ayarlar → Telefon Bağlantısı: telefondaki Kablosuz hata ayıklama ekranındaki güncel IP:port, USB kablosu veya QR eşleştirme kullan. |
| Tarayıcı modülü hata veriyor | Chrome/Chromium kur; `tarayici-mcp/.run/` loglarına bak. |

---

## 📌 Durum

Kişisel proje; Linux'ta her gün kullanılıyor. Ajan tarafı güçlü
kısım; telefon oyunu otomasyonu deneysel (güvenilir oyun için
gerçek buton şablonlarının kaydedilmesi hâlâ gerekli). Google
bağlantısı isteğe bağlıdır, belirteç eklemeden kapalıdır.

İçindeki üçüncü taraf bileşenler kendi lisanslarını korur
(örn. `skill-mcp` MIT, © KDPA LLC — `LICENSE` dosyasına bak).

<div align="center">

**Voltran Solak** — parça parça yapıldı, MCP ile birleştirildi

[🇬🇧 English README](README.md)

</div>
