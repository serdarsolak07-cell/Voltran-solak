# Plan: Voltran Baglanti Testi

## Yaklaşım
1. Önce şartname (spec.md) + netleştirme cevapları kesinleşir.
2. En küçük çalışan çekirdek yapılır, test edilir; sonra genişletilir.
3. Mevcut sistemlere dokunulmaz; yeni proje kendi klasöründe yaşar.

## Teknik kararlar
- Klasör: /media/s/PROJELER/<proje-adi> (masaüstü şişirilmez)
- Önerilen boş port (canlı kontrol): 8800; servis 127.0.0.1'e bağlanır, test edilmeden adres verilmez.
- Bağımlılık az tutulur; sanal ortam gerekirse requirements.txt + otomatik kurulum yazılır.
- Anahtarlar .env içinde (600), koda gömülmez.

## Riskler
- Bağlam taşması: büyük sistem istemi + küçük model = kilitlenme. Görevler küçük parçalara bölünür.
- Port çakışması: envanter kontrolü zorunlu.
- Yarım bırakma: her aşama test + notlar.md ile kapatılır.
