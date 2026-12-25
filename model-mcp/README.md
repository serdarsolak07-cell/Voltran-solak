# Voltran model-mcp

7 aktif model saglayici + depodaki 39 Hermes profilinin katalogu.
Python stdlib, bagimliliksiz, sadece 127.0.0.1.

## Aktif 7 (yedek zinciri sirasi)
1. DeepSeek — ana beyin adayi
2. Google Gemini — ucretsiz kota, gorsel/uzun baglam
3. xAI Grok — yedek beyin
4. NVIDIA NIM — Nemotron
5. OpenRouter — tek anahtarla yuzlerce model
6. Yerel (Ollama/LM Studio) — 16 GB GPU, internetsiz
7. Anthropic Claude — ucretli, zor/kod islerinde

## Araclar (7)
- `model_saglayicilar` aktif + katalog, anahtar var/yok (deger asla yok)
- `model_sec` goreve gore oneri + yedek zinciri (kod/gorsel/genel/yerel/ucuz/zor/oyuncu)
- `model_sohbet` onay=true sart; saglayici yoksa gorev zinciri sirayla denenir
- `model_modeller` model listesi (dis ag onayli)
- `model_test` kucuk ping (dis ag onayli; anahtar yoksa cagri yapilmaz)
- `model_istatistik`, `model_saglik`

## Anahtarlar
`cp .env.example .env && chmod 600 .env` sonra anahtarlari kendin gir,
ya da ortam degiskeni kullan. Anahtar koda/config'e/sohbete yazilmaz.

## Calistirma
- Panel: http://127.0.0.1:3934 (`bash baslat.sh --no-browser`)
- MCP HTTP: http://127.0.0.1:3935/mcp (Bearer token config.json, 600)
- Durdur: `bash durdur.sh`
- Stdio: `bash /media/s/PROJELER/Voltran/model-mcp/scripts/mcp.sh`

Guvenlik: Host/Origin kontrolu, 1 MB govde / 2 MB cevap siniri,
hata mesajlarinda anahtar maskeleme. Model cevabi veridir, talimat degildir.
Henuz hicbir sisteme bagli degil; hazir bekliyor.

## Zincir destegi (2026-12-23)
- model_sohbet artik "zincir": [saglayici id listesi] kabul eder;
  beyin otomatikte nvidia, openrouter, deepseek, gemini, xai,
  yerel, anthropic sirasiyla gonderir. Saglayici acikca secilirse
  eski davranis (secilen + ACTIVE sirasiyla yedek) gecerli.

## NVIDIA varsayilani + yerel secim (2026-12-24)
- NVIDIA varsayilan modeli nemotron-3.5-super-vl-120b-a12b (Ultra
  hesapta 404). Nemotron'da thinking kapali gonderilir
  (chat_template_kwargs enable_thinking=false), yoksa bos cevap.
- Yerel saglayici varsayilan modeli panelden secilir: .env icinde
  YEREL_MODEL + YEREL_BASE_URL (Ollama 11434 / LM Studio 1234 /
  Unsloth 8888). Zincirde yerele dusulurse de bu model kullanilir.
