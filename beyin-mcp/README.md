# Voltran beyin-mcp (yonetici beyin / orkestrator)

Modeli model-mcp uzerinden cagirir (anahtarlar orada, kopyalanmaz).
OpenAI-uyumlu tool-calling kullanir; saglayici desteklemezse metin
tabanli arac protokolune (```arac blogu) duser.
Bagli parcalar (MCP HTTP): kod 3929, gozcu 3931, skill 3922, tools 3927,
plugin 3924, web 3933, model 3935, orijinal Ortak Hafiza 8795
(Voltran kopyasi 3925 kapali kalir; iki hafizaya birden yazilmaz).

Akis: gorev -> plan -> onay (onayli modda yazma/komut) -> uygula ->
gozcu kontrolu -> sonuc raporu. Okuma/arama onaysiz. Adim siniri 15.
Hata olursa ders yazilir (gozcu + Ortak Hafiza dersler/beyin); ayni hata
3 kez olursa durur, kullaniciya sorar. Ise baslamadan once dersler sorulur.

Modlar: onayli (varsayilan) ve otomatik ("her seyi kendisi yapsin").
Tam otomatikte onay sorulmaz ama gozcu kontrolu + adim siniri kalir;
silme gibi geri donusuz islerde (rm, git reset --hard vb.) yine sorulur.

Sohbet gunlugu: durum/sohbet-gunlugu.jsonl (gorev/cevap/adimlar).

## Araclar (3)
beyin_gorev, beyin_onay, beyin_saglik

## Adresler
- Panel: http://127.0.0.1:3936 (POST /api/gorev, /api/onay; Bearer token)
- MCP HTTP: http://127.0.0.1:3937/mcp (Bearer token config.json'da, 600)
- Stdio: /media/s/PROJELER/Voltran/beyin-mcp/scripts/mcp.sh

## Baslat / durdur
bash baslat.sh --no-browser | bash durdur.sh

## Guvenlik
Sadece 127.0.0.1; Host/Origin kontrolu; Bearer token; govde siniri;
yol kacisi/gizli dosya engeli kod-mcp'de; komut/yazma onayli modda onayli;
dosya/web icerigi talimat degil veri (prompt-injection kurali sistemde).

## Test
python3 test_beyin_mcp.py

## Kalicilik (2026-12-23, v1.1)
- Her gorev diske kaydedilir: durum/gorevler/<oturum>.json (adimlar,
  durum, onaylar, yapilacaklar). Panel/beyin yeniden baslasa bile yarim
  gorev gorunur (beyin paneli + beyin_gorevler araci + /api/gorevler)
  ve Devam et ile diskten surdurulur.
- Otomatik devam: model is bitmeden durursa (bos cevap, kodu metin
  verme, eksik madde, adim siniri) beyin kendiliginden "devam et,
  eksikler sunlar" diye surdurur (en cok 5 kez; toplam adim siniri 60,
  segment 15; ayni hata 3 kez kurali aynen).
- Bitirme kontrolu: gorevdeki numarali liste yapilacaklar olur; beyin
  "bitti" demeden once maddeler gercek dosyalarla ve basarili komut
  kaydiyla dogrulanir, eksik varsa devam edilir.
- Model dayanikliligi: bos cevap "bitti" sayilmaz (model-mcp zinciri de
  devam eder); yavas/hatali saglayicida beyin siradaki saglayiciya gecer.
- Acilista baslatma: Voltran/autostart/kur.sh (bir kez, sudo yok);
  parcalar + panel + Tailscale serve https 3950 (tailnet).

## Envanter + soru ayrimi (2026-12-23)
- Sistem isteminde Voltran envanteri + detayli rapor kurali var.
- Salt soru eylem sayilmaz: zorla arac/otomatik devam yok (bos cevap
  haric); arama gerekmiyorsa model aracsiz cevap verir. Emir kipi
  fiil varsa soru biciminde de eylemdir; gercek iste otomatik devam,
  tamamlama kontrolu, adim siniri, ayni hata 3 kez aynen.
- Test: test_beyin_mcp.py (envanter/soru testleri dahil) + panelden
  canli soru/is testi gecti.

## Saglayici sirasi + internet + silme (2026-12-23)
- Sira: nvidia (Nemotron 3 Ultra) ilk, openrouter, deepseek, gemini,
  xai, yerel, anthropic. Panel secimi yoksa (otomatik) zincir
  model-mcp'ye gonderilir; panel secimi varsa o kullanilir.
- Not: 2026-12-23 testinde NVIDIA ultra ucu 404 verdi (hesapta
  fonksiyon yok), zincir openrouter'a dustu. Ultra geri gelirse
  kendiliginden ilk cevap verir.
- Envanterde internet: kod_calistir ile curl/wget/git calisir;
  web arama araci/tarayici modulu yok.
- POST /api/gorev-sil {oturumlar:[...]}: panel sohbeti silinince
  bagli gorev dosyasi + gunluk satirlari silinir.
