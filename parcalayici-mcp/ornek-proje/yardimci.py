"""Yardimci araclar: metin temizleme ve sayi bicimleme."""

def temizle(metin):
    return " ".join(metin.strip().split())

def para_bicimle(tutar):
    return f"{tutar:,.2f} EUR"
