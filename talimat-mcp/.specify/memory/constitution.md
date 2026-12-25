# Speckit Unsloth Constitution

## Core Principles

### I. Kişisel Kullanım

Bu proje kişiseldir. Özellikler, metinler ve varsayılanlar yalnızca
sahibinin kendi kullanımına hizmet eder. Satış, çok kullanıcılı barındırma
veya herkese açık bir ürün için yapılan iş anayasaya aykırıdır.

Gerekçe: Sahip, projeyi kişisel olarak tanımladı.

### II. Türkçe Arayüz

Kullanıcının gördüğü her metin Türkçe olmak zorundadır. Buna etiketler,
düğmeler, hatalar, boş durumlar ve yardım yazıları dahildir. Kod adları ve
makine günlükleri İngilizce kalabilir. Bir ekran, Türkçe okuyan birinin
işi İngilizce arayüz metni olmadan bitirebildiği zaman bu ilkeye uyar.

Gerekçe: Sahip, arayüzün Türkçe olmasını istedi.

### III. Test Kapısı

Testi geçmeyen veya değişen davranışı kapsayan testi olmayan iş bitmiş
sayılamaz. İlgili testler geçmeden bir değişiklik tamamlandı diye
raporlanamaz. Değişen davranışın testi yoksa, o testi eklemek aynı işin
parçasıdır.

Gerekçe: Sahip, test geçmeden işin bitmiş sayılmayacağını söyledi.

## Kapsam

Proje bu makinede tek kişiye hizmet eder. Yeni iş, sahibin hangi işine
yaradığını belirtmek zorundadır. Başka kişiler için hesap, ödeme akışı ve
ticari paketleme bu anayasa değişmeden kapsama girmez.

## Tamamlanma Kuralı

Bir iş ancak şu üçü birlikte doğruysa biter:

- O işin kullanıcıya görünen metni Türkçedir.
- Değişikliği kapsayan testler geçmiştir.
- Özet, çalıştırılan kontrolü adıyla söyler.

## Governance

Bu anayasa; spec, plan ve uygulama notlarındaki çelişen alışkanlıkların
önüne geçer. Değişiklik bu dosyaya yazılır, sürüm artar ve Last Amended
tarihi güncellenir.

- MAJOR: Bir ilkeyi kaldırmak veya yeniden tanımlamak.
- MINOR: Yeni ilke veya anlamlı yeni kural eklemek.
- PATCH: Kuralı değiştirmeyen sözcük düzeltmesi.

Değişikliği sahip onaylar. İkinci bir onaycı yoktur. Bir iş bitmiş
denmeden önce üç ilkeye karşı kontrol edilir.

**Version**: 1.0.0 | **Ratified**: 2026-11-08 | **Last Amended**: 2026-11-08
