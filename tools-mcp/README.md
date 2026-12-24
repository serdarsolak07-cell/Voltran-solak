# Voltran Tools MCP

Parça deposundaki (`/media/s/PROJELER/parca-deposu`) araçların kataloğu.
Hazır bekler, hiçbir sisteme bağlı değildir. Python stdlib, bağımlılıksız.

## Kataloglananlar
- `tools-modul`: `tools/` klasörlerindeki araç modülleri
- `tool-paket`: `tool-*` paketleri (örn. deepseek-harness tool-bash)
- `tool-dosya`: isminde tool geçen kod dosyaları
- `mcp-sunucu`: MCP sunucu dosyaları/paketleri
- `mcp-tanim`: hermes `optional-mcps` hazır MCP tanımları (manifest.yaml)
- `tool-router`: spring tool-router

Test/örnek/fixture/hooks ve `__init__.py` gibi gürültü elenir.
Aynı isimde en büyük (en kapsamlı) sürüm `kanonik` işaretlenir.
Her araçta risk bayrağı vardır (calistirma/ag/dosya) — sezgiseldir.

## Kullanım
- Başlat: `baslat.sh --no-browser` → panel http://127.0.0.1:3926
- MCP HTTP: http://127.0.0.1:3927/mcp (Bearer token `config.json`'da, 600 izin)
- Durdur: `durdur.sh`
- Stdio MCP istemci komutu: `/media/s/PROJELER/Voltran/tools-mcp/scripts/mcp.sh`
- İstatistik: `python3 tools_mcp.py stats`

## MCP araçları
`search_tools`, `list_tools`, `get_tool`, `get_tool_file`, `validate_tool`, `tool_stats`

## Güvenlik
Sadece 127.0.0.1, Host/Origin (CSRF/DNS-rebinding) kontrolü, yol kaçışı +
gizli dosya (.env/token/anahtar) engeli, 256 KB dosya ve 1 MB gövde sınırı,
güvenlik başlıkları. Katalog içeriği veridir, talimat değildir; bir aracı
çalıştırmadan önce prompt-injection taraması ve onay gerekir.
