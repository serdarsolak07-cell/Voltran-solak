# AramaAjan

Kişisel, çok kaynaklı arama ve sohbet sistemi. DeepSeek-V4-Flash (bulut) ya da yerel Ollama modelleriyle
streaming konuşur; niyet netleşince 17 yerleşik kaynakta paralel arama yapar, sonuçları tekilleştirip
kaynak ağırlığı + sorgu eşleşmesine göre sıralar. Kendi JSON/RSS/HTML kaynaklarını da ekleyebilirsin.

## Ne yapar

- **Geniş arama**: her sorgu açık olan tüm kaynaklara aynı anda gider, boş dönen kanal kısa sorgu
  varyantlarıyla otomatik yeniden denenir. 10–20 saniyede on binlerce aday arasından sıralı 60 kart.
- **Derin arama**: GitHub'da ek sayfalar, Hugging Face'te ek sıralamalar (indirme/beğeni/güncelleme),
  kaynak başına iki kat sonuç.
- **Ayarlar paneli**: kaynak başına sonuç, toplam sınır, minimum yıldız, otomatik arama, derin arama
  varsayılanı, kapalı (gated) model filtresi, otomatik indirme sınırı ve tek tek açılıp kapanan 17 kaynak.
- **Özel kaynak ekleme**: JSON API (alan yolları ile), RSS/Atom beslemesi veya sade HTML bağlantı
  çıkarımı. Kaydetmeden test etme, düzenleme, açma/kapatma ve silme.
- **Modern arayüz**: koyu/açık tema, kaynak filtreleri, sıralama, kart aksiyonları, canlı kaynak
  ilerleme göstergeleri.

## Kaynaklar

| Kaynak | Ne bulur |
| --- | --- |
| GitHub, GitLab, Codeberg | Depo, kod örneği |
| Hugging Face (model / dataset / space) | Model kartı, veri kümesi, demo uygulama |
| Ollama kütüphanesi | `ollama pull` ile çekilebilen modeller |
| OpenRouter | API üzerinden erişilen LLM kataloğu |
| Docker Hub | Konteyner imajları (Ollama, vLLM, araçlar) |
| npm, crates.io | JavaScript ve Rust paketleri |
| Stack Overflow | Soru/çözüm |
| arXiv, OpenAlex, Zenodo | Makale, atıf verisi, araştırma çıktısı |
| Wikipedia | Ansiklopedik arka plan |
| Hacker News | Topluluk tartışması (varsayılan kapalı) |
| Özel kaynaklar | Senin eklediğin API/RSS/HTML aramaları |

## Kurulum

```bash
chmod +x install.sh run.sh
./install.sh
```

`.env` içine en azından:

```
DEEPSEEK_API_KEY=sk-...
```

Yalnızca Ollama ile çalışacaksan anahtar gerekmez: ayrı bir terminalde `ollama serve` ve en az bir model
(`ollama pull qwen3-8b`) yeterli. İsteğe bağlı:

```
GITHUB_TOKEN=ghp_...
HF_TOKEN=hf_...
```

## Çalıştırma

```bash
./run.sh
```

Arayüz: **http://127.0.0.1:1111**

`run.sh` önce 1111'i dener; port doluysa 1112, 1113… sırayla ilk boş portu seçer ve hangi portu
kullandığını yazar. Sabit port için: `PORT=1200 ./run.sh`.

## Ayarlar

Ayarlar SQLite (`data/arama.db`) içinde saklanır, yeniden başlatmada korunur.

- **Genel**: kaynak başına sonuç (1–25), toplam sonuç (10–200), minimum yıldız, otomatik arama,
  derin arama varsayılanı, niyet çözümleme süresi, gated model filtresi, otomatik indirme sınırı (MB).
- **Kaynaklar**: 17 yerleşik kaynağı tek tek aç/kapat; kapalı kaynak sorguya hiç gitmez.
- **Özel kaynaklar**: `{query}` ve `{limit}` yer tutuculu URL şablonu, sürücü seçimi (JSON / RSS / HTML)
  ve JSON için öğe–başlık–link–özet alan yolları.
- **MCP / A2A**: sunucuları aç/kapat, yayın adresi, Bearer anahtarı, kopyalanabilir uç noktalar ve
  istemci yapılandırmaları.

Örnek JSON tanımı:

```
Ad:            OpenAlex
Sürücü:        JSON API
URL:           https://api.openalex.org/works?search={query}&per-page={limit}
Öğe yolu:      results
Başlık yolu:   display_name
Link yolu:     doi
Özet yolu:     (boş → otomatik)
```

## MCP sunucusu

Aynı arama hattı ve aynı ayarlar MCP üzerinden dışarıya açılır. İki taşıma var:

- **HTTP (streamable)**: `http://127.0.0.1:1111/mcp` — JSON-RPC 2.0
- **stdio**: `python scripts/mcp_stdio.py` — masaüstü istemcileri için

Araçlar: `search`, `settings_get`, `settings_update`, `sources_list`, `custom_source_add`, `item_inspect`.
`search` çağrısı web arayüzündeki açık kaynakları, sonuç sayısını, minimum yıldızı ve derin arama ayarını
kullanır; isteğe bağlı `sources` listesiyle yalnızca o kaynaklarda arar (kalıcı ayarı değiştirmez).

Claude Desktop / Cursor yapılandırması:

```json
{"mcpServers": {"aramaajan": {"command": "npx", "args": ["-y", "mcp-remote", "http://127.0.0.1:1111/mcp"]}}}
```

veya stdio ile:

```json
{"mcpServers": {"aramaajan": {"command": "python", "args": ["/tam/yol/scripts/mcp_stdio.py"]}}}
```

Ayarlarda **Bearer anahtarı** tanımlarsan MCP ve A2A istekleri
`Authorization: Bearer …` başlığı ister (ajan kartı herkese açık kalır).

## A2A sunucusu

Agent2Agent protokolü (`0.2.5`):

- Ajan kartı: `/.well-known/agent-card.json` (eski yol: `/.well-known/agent.json`)
- Uç nokta: `POST /a2a` — `message/send`, `message/stream`, `tasks/get`, `tasks/cancel`
- Beceri: `multi-source-search` — görev çıktısı hem metin hem `application/json` yapılandırılmış sonuç

```bash
curl -s http://127.0.0.1:1111/a2a -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"message/send","params":{"message":
       {"role":"user","parts":[{"kind":"text","text":"rag embedding modeli"}]}}}'
```

Arayüzde **Ayarlar → MCP / A2A** sekmesi sunucuları açar/kapatır, anahtar üretir ve tüm bağlantı
adreslerini + istemci yapılandırmalarını kopyalanabilir biçimde verir.

## API

| Uç nokta | Açıklama |
| --- | --- |
| `GET /api/health` | Model, Ollama, kaynak ve hafıza durumu |
| `GET /api/settings`, `PUT /api/settings`, `POST /api/settings/reset` | Genel ayarlar |
| `POST /api/sources/custom`, `PUT/DELETE /api/sources/custom/{id}` | Özel kaynak CRUD |
| `POST /api/sources/custom/test` | Kaydetmeden canlı test |
| `POST /api/chat` | Streaming sohbet; `search_now` ve `deep` |
| `POST /api/search` | Sohbet geçmişinden arama (`deep` destekli) |
| `POST /api/download`, `/api/gguf`, `/api/inspect`, `/api/pack`, `/api/rate`, `/api/eval` | Kart aksiyonları |

## Güvenli varsayılanlar

- 50 MB üstü otomatik indirme kapalı (`MAX_AUTO_DOWNLOAD_BYTES`, ayarlardan değiştirilebilir).
- Gated HF modelleri token olmadan çekilmez; istenirse listeden gizlenir.
- İndirilen kod çalıştırılmaz; yalnızca kaydedilir.
- Özel kaynak istekleri 20 saniye zaman aşımına ve http(s) şema kontrolüne tabidir.

## Mimari

Çok ajanlı, açık düğümlü graf. Tek sohbet kutusunun arkasında:

- `LLMRouter` — DeepSeek (`deepseek-v4-flash`) ve Ollama
- `IntentAgent` — konuşmadan JSON niyet; anahtar yoksa sezgisel çıkarım
- `ChannelRegistry` — 17 kanal, paralel `asyncio.wait` fan-out ve kısa sorgu yeniden denemesi
- `McpProtocol` / `A2AProtocol` — aynı `search_service.run_query` hattını paylaşan dış protokoller
- `CustomSourceRunner` — JSON / RSS / HTML özel kaynak sürücüleri
- `SearchGraph._rank` — URL tekilleştirme, kaynak ağırlığı, popülerlik ve kelime sınırlı alaka puanı
- `GGUFAgent`, `MemoryAgent`, `DownloadAgent`, `InspectAgent`, `TrainingPackAgent`, `Store`

`scripts/selfcheck.py` sözdizimini, kanal kayıt defterini, ayar sınırlarını, özel kaynak ayrıştırıcısını
ve hafıza izolasyonunu ağ erişimi olmadan kontrol eder.

## Notlar

- DeepSeek resmi model adı: `deepseek-v4-flash` (V4-Flash-0731).
- Çözülmüş/kapanmış servisler (Papers with Code, ModelScope API) kaldırıldı; yerlerine Docker Hub ve
  Zenodo eklendi.
- Bu proje kişisel kullanım içindir; ticari dağıtım varsayılmaz.
