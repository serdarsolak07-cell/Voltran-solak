# tarayici-mcp — Playwright MCP (3942)

Voltran'ın ayrı tarayıcı modülü. Microsoft'un resmi Playwright MCP sunucusu
(`@playwright/mcp` 0.0.88), headless Chrome (`/usr/bin/google-chrome`),
izole profil (girişler saklanmaz), yalnızca 127.0.0.1:3942.

- Adres: http://127.0.0.1:3942/mcp (streamable HTTP, initialize + oturum ister)
- Başlat: `bash baslat.sh` · Durdur: `bash durdur.sh` · stdio: `scripts/mcp.sh`
- Beyin araçları: pw_ac, pw_ekran, pw_tikla, pw_yaz, pw_tus, pw_bekle,
  pw_geri, pw_sekmeler, pw_konsol, pw_ag, pw_kapat (25 araçtan güvenli alt küme;
  browser_run_code_unsafe ve dosya yükleme bilerek bağlanmadı)
- Ödeme/mağaza/banka adresleri ve kart/IBAN girişi beyinde sert engellidir.
- Çıktılar: `cikti/` · Log: `.run/tarayici-mcp.log`
- Kurulum: `npm install` (node_modules git'e girmez). npm önbelleği sorunu
  çıkarsa: `npm_config_cache=$PWD/../.run/npm-cache npm install`
