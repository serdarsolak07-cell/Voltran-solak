# Şartname: Test Projesi

- Tarih: 2026-12-25 00:07
- Durum: Taslak (netleştirme sonrası kesinleşir)

## 1. Amaç
Evdeki kameraları tek panelde gösteren Türkçe bir panel istiyorum.

## 2. Kullanıcı ve kullanım
- Kişisel kullanım (anayasa ilkesi I). Tek kullanıcı: sahibi.
- Arayüz dili Türkçe (anayasa ilkesi II); kod adları/günlükler İngilizce olabilir.

## 3. Kapsam içi
- Yukarıdaki amacın çalışan en küçük hâli (MVP) önce yapılır, test edilir.
- Panel/servis localhost'a bağlanır; dışa açılacaksa ayrıca karar verilir.
- Port seçilmeden önce masaüstü `port-envanteri` klasöründeki güncel envantere bakılır,
  boş port seçilir, servis cevap verince adres verilir.

## 4. Kapsam dışı
- Satış / çok kullanıcılı barındırma yok.
- İstenmeyen özellik eklenmez; fikirde yoksa sorulur.

## 5. Kısıtlar
- Belirtilmedi; netleştirme sorularıyla kesinleşecek.
- Anahtar/şifre koda ve sohbete yazılmaz; `.env` içinde, izinleri kilitli tutulur.
- Model/API seçimi sahibinindir; talimat tek modele zorlamaz.

## 6. Başarı ölçütü
- [ ] Servis/panel açılıyor ve cevap veriyor (HTTP 200).
- [ ] Ana akış uçtan uca test edildi, sonucu raporlandı.
- [ ] Test geçmeden "bitti" denmez (anayasa ilkesi III).
- [ ] notlar.md içinde adres, port, başlatma komutu yazılı.
