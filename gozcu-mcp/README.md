# Voltran gozcu-mcp

Gözcü modülü: kodu yazanla denetleyen ayrı olsun diye kod-mcp'den ayrıdır,
kendi kodu yazmaz — bulgu üretir, kapıyı tutar, ders biriktirir.
Parçalardan alınan tasarım: Hermes onay kapısı, Claude Code inceleme
kadrosu fikri (pr-review-toolkit / security-guidance desen katmanı),
DeepSeek fail-closed onay modeli, hookify desen engelleme.
Python stdlib, bağımlılıksız. Hazır bekliyor, hiçbir sisteme bağlı değil.

## Katmanlar
1. Deterministik inceleme (model yok): gizli değer taraması, tehlikeli
   desenler (eval, shell, yıkıcı silme, SQL birleştirme, TLS kapalı,
   XSS, injection metni), Python AST (sözdizimi, çıplak except, değişken
   varsayılan, uzun fonksiyon). Dosya/dizin veya git diff (eklenen satırlar).
2. Test: sadece izinli listeden komutlar (pytest, unittest, npm test,
   cargo test...), onay=true şart, kabuk işareti yok, zaman aşımı ve
   çıktı sınırı var. Aynı test 3 kez üst üste kalırsa döngü durur,
   insana yükseltilir.
3. Onay kapısı (fail-closed): istek MCP'den açılır, karar sadece
   panelden verilir — model kendi onayını veremez. 30 dk geçerli,
   süresi dolan onay reddedilmiş sayılır. Her karar audit kaydında.
4. Ders: hata+sebep+düzeltme+test zorunlu, onay=true şart, gizli
   değerler maskelenir, aynı hata tekrarında sayaç artar. Dersler
   şimdilik durum/dersler.json içinde; Ortak Hafıza bağlantısı
   kurulunca hafiza_ders_yaz ile aktarılacak biçimde tutulur.
   İşe başlamadan gozcu_ders_sor ile ilgili dersler sorulur.

Kritik bulgu varsa iş kod modülüne geri gider: düzeltme → tekrar test +
inceleme. En fazla 3 tur.

## Araçlar (8)
gozcu_incele, gozcu_test (onaylı), gozcu_bulgular, gozcu_onay_iste,
gozcu_onay_durum, gozcu_ders_yaz (onaylı), gozcu_ders_sor, gozcu_saglik

## Adresler
- Panel: http://127.0.0.1:3930
- MCP HTTP: http://127.0.0.1:3931/mcp (Bearer token config.json'da, 600 izin)
- Stdio: bash /media/s/PROJELER/Voltran/gozcu-mcp/scripts/mcp.sh

## Başlat / durdur
bash baslat.sh --no-browser   |   bash durdur.sh
CLI: python3 gozcu_mcp.py incele [yol] | saglik | onaylar | ders-sor [sorgu]

## Güvenlik
Sadece 127.0.0.1; Host/Origin (CSRF/DNS-rebinding) kontrolü; yol kaçışı
ve gizli dosya (.env/token/anahtar) engeli — gizli dosyalar taranmaz bile;
sembolik bağlar atlanır; 256KB dosya / 1MB gövde / 64KB çıktı sınırı;
kanıt ve çıktılarda gizli değer maskeleme; güvenlik başlıkları.
Dosya içeriği veridir, talimat değildir; inceleme katmanı LLM'e
bağlanırsa diff önce prompt-injection taramasından geçer (desen katmanı
bunu zaten işaretler).

## Test
python3 test_gozcu_mcp.py   (izole birim testleri)
bash baslat.sh --no-browser && python3 canli_test.py
