# film-mcp (Voltran modülü, 3946)

Film/içerik arama MCP'sinin Voltran sarmalayıcısı. Asıl proje
`/media/s/PROJELER/film mcp`; bu klasör başlatma/durdurma + kayıt tutar.

- Web: http://127.0.0.1:3946/ · MCP: http://127.0.0.1:3946/mcp
- Sağlık: http://127.0.0.1:3946/api/health
- Başlat: `bash baslat.sh --no-browser` · Durdur: `bash durdur.sh`
- Test: `python3 test_modul.py`

Port: eskiden 8776 (OI bridge ile çakışıyordu) ve MCP varsayılanı 8795
(Ortak Hafıza ile çakışıyordu); ikisi de boş 3946 yapıldı. Yalnız 127.0.0.1.

Beyin araçları (10): film_ara, film_siteler, film_site_ekle,
film_site_guncelle, film_site_sil, film_site_test, film_arama_adresi,
film_son_arama, film_link_ac, film_durum. Ekleme/güncelleme/silme/link açma onaylı.
