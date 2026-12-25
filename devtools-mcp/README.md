# devtools-mcp — Chrome DevTools MCP slim (3943)

Voltran'ın ayrı hata-ayıklama modülü. Google'ın resmi Chrome DevTools MCP
sunucusu (`chrome-devtools-mcp` 1.17.0) **slim** modda: yalnız 3 araç
(navigate, evaluate, screenshot). Headless Chrome, izole profil,
kullanım istatistiği ve CrUX kapalı, yalnızca 127.0.0.1:3943.

- Adres: http://127.0.0.1:3943/mcp (mcp-proxy köprüsüyle streamable HTTP;
  sunucunun kendisi stdio'dur, `scripts/mcp.sh` doğrudan stdio verir)
- Başlat: `bash baslat.sh` · Durdur: `bash durdur.sh`
- Beyin araçları: dt_ac, dt_js (onaylı modda onay ister), dt_goruntu
- Ödeme/mağaza/banka adresleri beyinde sert engellidir.
- Log: `.run/devtools-mcp.log`
- Kurulum: `npm install` (node_modules git'e girmez).
