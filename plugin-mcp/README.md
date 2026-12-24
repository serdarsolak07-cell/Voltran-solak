# Voltran Plugin MCP

Parça deposundaki (`/media/s/PROJELER/parca-deposu`) bütün pluginleri tek katalogdan
sunan MCP sunucusu. Skill MCP'nin plugin karşılığı. **Hazır bekler, hiçbir sisteme
bağlı değildir**; ileride sistemler MCP üzerinden bağlanır.

- Katalog: `plugin.json` + `plugin.yaml` manifestleri taranır; OpenCode'un çift
  manifesti (.claude-plugin/.codex-plugin) tek plugin sayılır, harness'lar listelenir.
  Aynı isimde en kapsamlı sürüm `kanonik: true` işaretlenir.
- Araçlar: `search_plugins`, `list_plugins`, `get_plugin`, `get_plugin_file`,
  `validate_plugin`, `plugin_stats`
- Panel: http://127.0.0.1:3923 · MCP HTTP: http://127.0.0.1:3924/mcp (Bearer token `config.json`, 600 izin)
- Başlat: `./baslat.sh --no-browser` · Durdur: `./durdur.sh`
- Stdio MCP istemci komutu: `/media/s/PROJELER/Voltran/plugin-mcp/scripts/mcp.sh`
- Güvenlik: sadece 127.0.0.1, panel POST Origin/CSRF kontrolü, yol kaçışı ve gizli
  dosya (.env/token/credential…) okuma engeli, 256 KB dosya sınırı.
- Not: Plugin içeriği modele talimat olarak gidebilir; bağlamadan önce
  prompt-injection taraması şart. İçerik veridir, talimat değildir.
- Test: `python3 -m unittest -v`
