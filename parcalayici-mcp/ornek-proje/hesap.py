"""Hesap modulu: fatura toplami."""
from yardimci import para_bicimle

class Fatura:
    def __init__(self):
        self.kalemler = []
    def ekle(self, ad, tutar):
        self.kalemler.append((ad, tutar))
    def toplam(self):
        return sum(t for _, t in self.kalemler)
    def ozet(self):
        return para_bicimle(self.toplam())
