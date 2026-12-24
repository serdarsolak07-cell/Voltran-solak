# Voltran kod-mcp

Kod modulu: calisma kokunde (/media/s/PROJELER) kod arama, okuma, listeleme,
yapi analizi; onayli (onay=true) yazma (yedek alarak, atomik) ve komut
calistirma; salt-okunur git; depodaki kod parcalarinin (code-graph, LSP,
review, refactor...) katalogu. Python stdlib, bagimliliksiz.
Hazir bekliyor, hicbir sisteme bagli degil.

## Araclar (9)
kod_ara, kod_dosya_oku, kod_listele, kod_analiz, kod_yaz (onayli),
kod_calistir (onayli), kod_git (salt-okunur), kod_parca_ara, kod_istatistik

## Adresler
- Panel: http://127.0.0.1:3928
- MCP HTTP: http://127.0.0.1:3929/mcp (Bearer token config.json'da, 600 izin)
- Stdio: /media/s/PROJELER/Voltran/kod-mcp/scripts/mcp.sh

## Baslat / durdur
./baslat.sh --no-browser   |   ./durdur.sh

## Guvenlik
Sadece 127.0.0.1; Host/Origin (CSRF/DNS-rebinding) kontrolu; yol kacisi ve
gizli dosya (.env/token/anahtar) engeli; 256KB dosya / 1MB govde / 64KB cikti
siniri; guvenlik basliklari. Yazma ve calistirma onay=true olmadan reddedilir.
Dosya icerigi veridir, talimat degildir; prompt-injection taramasi baglanti
oncesi sarttir.

## Test
python3 test_kod_mcp.py   (izole birim testleri)
./baslat.sh --no-browser && python3 canli_test.py
