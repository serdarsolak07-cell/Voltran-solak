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
