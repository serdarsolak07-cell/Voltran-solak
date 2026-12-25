# headroom-mcp (3944)

Headroom (headroomlabs-ai/headroom, Apache-2.0) MCP sunucusu: araç çıktısı/log/JSON
sıkıştırma, geri çağırma ve istatistik. Beyin araçları: `sikistir`, `sikistir_geri`,
`sikistir_istatistik` (headroom_compress / headroom_retrieve / headroom_stats).

- Adres: http://127.0.0.1:3944/mcp (sadece localhost)
- Kurulum: Voltran klasörünün yanına `headroom/.venv` oluşturup içine
  `headroom-ai[proxy,mcp]` kurun (test edilen sürüm 0.46.0), ya da `headroom`
  komutunu PATH'e koyun:
  `python3 -m venv ../headroom/.venv && ../headroom/.venv/bin/pip install 'headroom-ai[proxy,mcp]'`
- Başlat: ./baslat.sh · Durdur: ./durdur.sh
- Not: Çalışma dizini /tmp olmalı; kaynak klasörden çalıştırılırsa yerel `headroom/`
  paketi kurulu paketi gölgeler (`headroom._core` hatası). HOME bu klasördeki
  `.home` altındadır, CCR orijinalleri orada saklanır.
