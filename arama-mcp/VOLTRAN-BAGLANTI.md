# arama-mcp — Voltran bağlantısı

Durum: bağlantı 24 Aralık 2026'da uygulandı (beyin, başlatıcılar, gözetmen, panel).

- Modül: `/media/s/PROJELER/Voltran/arama-mcp` (arama-ajan kopyası; orijinal değişmedi)
- Adres: MCP `http://127.0.0.1:3938/mcp` (JSON-RPC, `tools/call`), arayüz `http://127.0.0.1:3938`
- Başlat/durdur: `bash arama-mcp/baslat.sh` / `bash arama-mcp/durdur.sh`
- Araçlar: `search(query, deep?, sources?)`, `item_inspect(item)`, `sources_list`, `settings_get`, `settings_update`, `custom_source_add`
- Beyne yalnızca `search` ve `item_inspect` açıldı (ikisi de salt-okunur, onaysız).

## beyin-mcp/beyin_mcp.py

MODULLER içine:

    "arama": (3938, None),

ARACLAR içine:

    "web_ara": ("arama", "search", "Internette/web'de ara (arama-mcp 3938): genel web (SearXNG) + GitHub, Hugging Face, arXiv vb. Kaynak numarali kisa cevap ve ozetli sonuclar doner", S({"query": STR, "deep": BOOL}, ["query"]), False, False),
    "web_incele": ("arama", "item_inspect", "web_ara sonucundaki bir kaydi incele (README/model karti ozeti)", S({"item": {"type": "object"}}, ["item"]), False, False),

Sistem istemine (SISTEM) eklenen satır:

    - WEB ARAMA: Guncel bilgi (haber, hava durumu, fiyat, surum), internetteki
      bir konu/kutuphane/model ya da bilmedigin bir sey sorulursa web_ara
      kullan; cevabi kaynak numaralariyla ver. Bir sonucu ayrintili incelemek
      icin web_incele kullan. Bilgisayardaki dosyalar icin kod_ara kullan.

Envantere eklenen satır:

    9. arama-mcp (3938): web arama (genel web + teknik kaynaklar), kaynak
       numarali kisa cevap verir. Araclari: web_ara, web_incele.

## Başlatıcılar

- `voltran-calistir.sh` ve `autostart/voltran-baslat.sh`: modül döngüsüne `arama-mcp` eklendi.
- `voltran-durdur.sh`: durdurma döngüsüne `arama-mcp` eklendi.
- `autostart/voltran-gozetmen.sh`: `MODS` listesine `"arama-mcp:.run/arama-mcp.pid"` eklendi.
  (Gözetmen o sırada çalışmıyordu; değişiklik bir sonraki başlangıçta geçerli olur.)

## panel/panel.py

    ("arama-mcp", "Web Arama", 3938, 3938, "Web araması + kaynaklı kısa cevap"),
    "arama-mcp": "/media/s/PROJELER/Voltran/arama-mcp/.venv/bin/python /media/s/PROJELER/Voltran/arama-mcp/scripts/mcp_stdio.py",

Not: `mcp_call` dönen metni JSON olarak çözmeye çalışır; arama çıktısı düz metin olduğu için beyin sonucu `{"metin": "..."}` olarak alır.

## 2026-12-24 dort iyilestirme

- Ozet modeli sirasi (app/answer.py, ARAMA_ANSWER_MODELS):
  qwen3-8b-abliterated:latest, qwen3-4b-abliterated:latest, llama3.2:1b, qwen2.5:0.5b.
  Ilk kurulu kullanilir, hata olursa sonraki. Sicaklik ARAMA_ANSWER_TEMPERATURE=0.1.
  Sayi dogrulamasi: kaynakta olmayan sayi varsa yeniden uretim, sonra cikarimsal cevap.
- Taze kaynak kanali "guncel" (app/fresh.py): hava=Open-Meteo,
  haber=Google News RSS + SearXNG news (day/week), fiyat=CoinGecko + Frankfurter/ECB + SearXNG taze web.
- Beyin (beyin-mcp/beyin_mcp.py):
  - Panel adimi: '🔎 Web araması: "kelimeler" → N kaynak', '🔍 Web inceleme: "baslik" (adres)'.
  - Modele giden web_ara sonucu: "WEB ARAMA SONUCU — aranan kelimeler", arama cevabi,
    "KAYNAKLAR" listesi [n] baslik / adres / ozet, numarayi koruma kurali.
  - Son cevap: "Kaynaklar:" listesi [n] Baslik - URL olarak beyin tarafindan duzeltilir.
  - Ayni gorevde sonraki aramalar [B1], [C1] onekli.
