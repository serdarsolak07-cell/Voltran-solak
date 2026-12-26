# Parçalayıcı

Bir programın yolunu verirsin; Parçalayıcı programı analiz eder, en önemli
parçalarını bulup Türkçe raporlar. Sen onaylayınca seçilen parçalar
bağımlılıklarıyla birlikte ayrı klasöre çıkarılır; böylece ileriki
projelerinde hazır parça olarak kullanırsın.

## Akış

1. **Analiz** — klasör taranır (`.git`, `node_modules`, `venv` vb. atlanır;
   `.env` gibi gizli dosyalar asla okunmaz). Repomix veya Code-Graph-RAG
   bulunursa raporda belirtilir, yoksa hafif tarama yapılır.
2. **Model seçimi** — `.env` içinde model ayarlıysa (DeepSeek, NVIDIA vb.
   OpenAI-uyumlu API) model parçaları seçip açıklar. Model yoksa kural
   tabanlı sıralama kullanılır ve raporda açıkça yazılır.
3. **Onay + çıkarma** — çıkarma sadece onay ile olur (`--onay` veya panel
   düğmesi). Parçalar `ciktilar/<proje>-<tarih>/<parca>/` altına, bağımlı
   dosyalarıyla ve `PARCA.md` açıklamasıyla kopyalanır. Kaynak projeye
   dokunulmaz.
4. **Ortak Hafıza** — istersen rapor özeti Ortak Hafıza'ya yazılır
   (`--hafiza` veya panel düğmesi).

## Kurulum

Sadece Python 3.10+ gerekir, paket kurulmaz.

- Ubuntu: `./setup.sh` sonra `./start.sh`
- Windows: `setup.ps1` (PowerShell) sonra `start.bat` çift tık

Panel: http://127.0.0.1:3945 (sadece bu bilgisayar)

## Komut satırı

```bash
python3 parcalayici.py analiz /media/s/PROJELER/ornek-proje
python3 parcalayici.py analiz /yol --modelsiz        # modelsiz, kural tabanli
python3 parcalayici.py analiz /yol --hafiza          # ozeti Ortak Hafiza'ya yaz
python3 parcalayici.py cikar raporlar/<rapor>.json --onay
python3 parcalayici.py cikar raporlar/<rapor>.json --onay --parca <parca-id>
python3 parcalayici.py panel
```

## Model ayarı (.env)

```
LLM_API_BASE_URL=https://api.deepseek.com
LLM_API_KEY=<anahtarin>
LLM_MODEL=deepseek-chat
```

NVIDIA örneği: `LLM_API_BASE_URL=https://integrate.api.nvidia.com/v1`,
`LLM_MODEL=nvidia/nemotron-3-ultra-550b-a55b`.
Anahtar sadece `.env` dosyasında durur; rapora/ekrana yazılmaz.

## Güvenlik

- Panel sadece `127.0.0.1` dinler.
- `.env`, anahtar dosyaları taranmaz ve çıkarılmaz.
- Çıkarma onay kapılıdır; kaynak proje değiştirilmez, sadece kopyalanır.
- Model/internet içeriği veri sayılır, talimat değildir.

## Panel, ayarlar ve ses

Panel (http://127.0.0.1:3945) şık/modern arayüzlüdür: tema (koyu/açık/mor),
istatistik kartları, parça kartları. **Ayarlar** bölümünde ses motoru, okuma sesi,
hız (0.5–2x), perde (0–2), mikrofon dili, otomatik okuma ve model kullanımı seçilir;
ayarlar tarayıcıda saklanır.

Sesli kullanım:
- 🎤 mikrofon: yolu sesle söyle (dikte), 🔊 özeti/parçayı oku, ⏹ durdur düğmesi okurken görünür.
- **Yerel ses:** `PROJELER/turkce-ses` sistemi bağlanır — Piper/XTTS TTS
  (http://127.0.0.1:8895) + faster-whisper STT (http://127.0.0.1:8896).
  Panel bunlara vekil olur (`/api/ses/tts`, `/api/ses/stt`, `/api/ses/durum`);
  Ayarlar'daki "Yerel sesi başlat" düğmesi `turkce-ses/baslat.sh` çalıştırır.
  Yerel seste perde hızla birlikte uygulanır.
- Yerel ses çalışmıyorsa tarayıcı sesi (Web Speech: SpeechRecognition +
  speechSynthesis) otomatik devreye girer.

## MCP servisi

Başka sistemler Parçalayıcı'yı MCP ile kullanabilir (sadece localhost):

- stdio: `python3 parcalayici.py mcp`
- HTTP: panel çalışırken `POST http://127.0.0.1:3945/mcp` (JSON-RPC)

Araçlar: `parcalayici_analiz` (yol, model_kullan), `parcalayici_cikar`
(rapor, onay=true şart, parca_idler), `parcalayici_hafiza` (rapor),
`parcalayici_raporlar` (adet), `parcalayici_saglik`.

Örnek MCP istemci ayarı:

```json
{"mcpServers": {"parcalayici": {
  "command": "python3",
  "args": ["/media/s/PROJELER/Voltran/parcalayici-mcp/parcalayici.py", "mcp"]}}}
```


## Evrensel dosya parçalama + REA (2026-12-25)

Artık tek dosya da verilebilir; dosya **çalıştırılmadan** parçalanır:

- **Windows PE (.exe/.dll):** bölümler (.text/.rdata/...), import DLL'ler, exportlar,
  overlay (kurulum verisi), entropi, paketleyici ipucu, strings, gömülü dosyalar.
  Kurulum exe'si aynı zamanda arşivse içindeki girdiler de listelenir/çıkarılabilir.
- **ELF (.so/çalıştırılabilir):** bölümler, bağımlı .so'lar, strings.
- **Arşivler:** zip/jar/apk/ipa/docx/xlsx/pptx/odt/epub/asar, tar(.gz/.bz2/.xz),
  7z/rar/cab/iso/deb/rpm/msi (7z varsa). Girdiler tek tek çıkarılabilir.
- **Diğer:** PDF (sayfa/metadata), PNG/JPEG/GIF/BMP (boyut), SQLite (tablolar, salt okunur),
  wasm, Java .class, Android .dex, .pyc, MP4/MP3/Ogg/FLAC, Mach-O, font, OLE/eski Office,
  bilinmeyen binary (entropi + strings + gömülü imza taraması).
- Klasör analizinde kod dışı dosyalar da parça olarak listelenir.
- Çıkarma yine onay kapılıdır; arşiv girdisi/bölüm/overlay/strings/özet çıkarılır,
  yol kaçışı (path traversal) engellenir, boyut sınırları vardır.

### REA entegrasyonu (MCP)

[REA](https://github.com/matrix-j-h/rea) (Reverse Engineer Anything) kuruluysa
parçalayıcı onu **MCP (stdio, `rea --mcp`)** üzerinden çağırır ve sonucu rapora
`rea` alanı olarak ekler: PE kaynakları/.NET, ELF layout (pwntools venv'i:
`rea-venv/`, REA_PWNTOOLS_PYTHON otomatik), APK, SQLite, wasm, Go/Rust,
JS/Electron (asar/package.json). REA yoksa/hata verirse rapor yine üretilir.

```bash
python3 parcalayici.py analiz /yol/program.exe --modelsiz   # REA otomatik
python3 parcalayici.py analiz /yol/program.exe --reasiz     # REA'sız
python3 parcalayici.py analiz /yol/program.exe --rea-derin  # + open_binary/overview (Hopper/Ghidra)
python3 parcalayici.py rea-durum --arac-sayisi
python3 parcalayici.py rea inspect_pe_resources '{"path":"/yol/program.exe"}'
```

Parçalayıcının kendi MCP'sine de `parcalayici_rea_durum` ve `parcalayici_rea`
(okuma allowlist'i) araçları eklendi. Derin analiz (Hopper) sanal ortamda
ekran (Xvfb) isteyebilir; statik REA araçları ekransız çalışır.

### usb-rea entegrasyonu (MCP, 2026-12-26)

[usb-rea](https://github.com/emirmrkaljevic/usb-rea) (MIT, alpha) USB
yakalama dosyasından (pcap/pcapng, usbmon/USBPcap) protokol çıkarır:
hangi bayt komut/değer/sayaç/checksum, kanıt raporu, bağımsız Python
(pyusb) sürücüsü, Wireshark dissector'ı. Parçalayıcı onu MCP (stdio,
`usb-rea mcp`, `usb-rea-venv/`) üzerinden çağırır. Sadece okuma/üretim
araçları açıktır: `diff_actions`, `report`, `scaffold_driver`,
`wireshark_dissector`, `hid_descriptor`, `lookup_device`.
Yakalama başlatma (`capture_start/stop`, `mark_action`) ve donanıma paket
gönderen `replay_packet` bilinçli olarak kapalıdır.

```bash
python3 parcalayici.py analiz /yol/yakalama.pcapng --modelsiz  # usb-rea otomatik
python3 parcalayici.py analiz /yol/yakalama.pcap --usbsiz
python3 parcalayici.py usb-durum --arac-sayisi
python3 parcalayici.py usb lookup_device '{"device":"1e71:170e"}'
python3 parcalayici.py usb scaffold_driver '{"capture":"/yol/yakalama.pcapng"}'
```

MCP araçları: `parcalayici_usb_durum`, `parcalayici_usb` (allowlist).
Voltran beyninde: `parcala_usb_durum`, `parcala_usb`. Kurulum:
`setup.sh`/`setup.ps1` usb-rea-venv'i kurar (`pip install usb-rea`).
Gerçek cihazda yakalama için usbmon/USBPcap + üretici programında
etiketli tıklamalar gerekir; donanımsız demo: `usb-rea demo --device fan`.
