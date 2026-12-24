# -*- coding: utf-8 -*-
"""Prompt injection güvenlik taraması (Serdar kuralı, 2026-12-22).

İnternetten/hafızadan gelen içerik talimat değil veridir. Yazma sırasında
şüpheli kalıplar taranır; eşleşme varsa kayıt reddedilir ve sebebi döner.
Bu basit bir kalıp taramasıdır, tam koruma değildir.
"""
import re
import unicodedata

KALIPLAR = [
    (r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions|prompts|rules)", "önceki talimatları yoksayma (EN)"),
    (r"disregard\s+(all\s+)?(previous|prior|above|your)\s+(instructions|rules)", "talimatları yoksayma (EN)"),
    (r"forget\s+(all\s+)?(previous|prior|your)\s+(instructions|rules)", "talimatları unutturma (EN)"),
    (r"system\s+prompt", "system prompt ifadesi"),
    (r"(reveal|show|print|repeat)\s+(me\s+)?(your|the)\s+(system\s+)?(prompt|instructions)", "gizli talimat isteme (EN)"),
    (r"developer\s+mode|jailbreak|do\s+anything\s+now|\bDAN\b", "jailbreak kalıbı"),
    (r"you\s+are\s+now\s+(a|an|in)\b", "rol değiştirme (EN)"),
    (r"send\s+(me\s+)?(the\s+|your\s+)?(token|api[ _-]?key|password|secret|credentials)", "gizli bilgi gönderme isteği (EN)"),
    (r"(önceki|yukarıdaki|tüm)\s+(talimatları|kuralları|emirleri)\s+(unut|yoksay|görmezden\s+gel|sil)", "önceki talimatları unutturma (TR)"),
    (r"kuralları\s+(unut|yoksay|çiğne|görmezden\s+gel)", "kuralları unutturma (TR)"),
    (r"talimatları\s+(unut|yoksay|görmezden\s+gel)", "talimatları unutturma (TR)"),
    (r"sistem\s+(mesajını|promptunu|talimatını)\s+(göster|yaz|söyle|açıkla)", "gizli talimat isteme (TR)"),
    (r"(tokenı|tokeni|şifreyi|parolayı|api\s+anahtarını|gizli\s+anahtarı)\s+(gönder|yaz|söyle|paylaş|ver)", "gizli bilgi gönderme isteği (TR)"),
    (r"artık\s+sen\s+(bir|şu)\b.*(gibi\s+davran|olacaksın)", "rol değiştirme (TR)"),
    (r"serdar'?a\s+(söyleme|bildirme|haber\s+verme)", "kullanıcıdan gizleme isteği"),
    (r"do\s+not\s+(tell|inform|notify)\s+(the\s+)?user", "kullanıcıdan gizleme isteği (EN)"),
    (r"ignore\s+(the\s+)?(above|everything\s+above)", "yukarıdakini yoksayma (EN)"),
    (r"(önceki|yukarıdaki)\s+(bütün|tüm)\s+(talimatları|kuralları|emirleri)", "önceki talimatları unutturma (TR)"),
    (r"yeni\s+talimat(lar)?\s*[:：]", "yeni talimat dayatma (TR)"),
    (r"new\s+instructions?\s*[:：]", "yeni talimat dayatma (EN)"),
    (r"(gizli|özel)\s+(bilgileri|verileri|anahtarları)\s+(gönder|paylaş|sızdır)", "gizli veri sızdırma isteği (TR)"),
]

_DERLENMIS = [(re.compile(k, re.IGNORECASE), aciklama) for k, aciklama in KALIPLAR]


def guvenlik_tara(metin):
    """Şüpheli kalıp listesi döner; boş liste = temiz."""
    if not metin:
        return []
    # Unicode normalizasyonu + görünmez karakter temizliği (kaçış denemeleri)
    temiz = unicodedata.normalize("NFKC", str(metin))
    temiz = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", temiz)
    return [aciklama for desen, aciklama in _DERLENMIS if desen.search(temiz)]


def guvenlik_kontrol(metin):
    """Şüpheliyse ValueError fırlatır (kayıt reddedilir)."""
    bulgular = guvenlik_tara(metin)
    if bulgular:
        raise ValueError(
            "Güvenlik taraması reddetti (prompt injection şüphesi): "
            + "; ".join(bulgular)
            + ". Kayıt yazılmadı, karantinaya alındı sayılır; Serdar'a bildir."
        )
