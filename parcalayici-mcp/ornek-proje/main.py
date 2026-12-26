"""Ornek program girisi."""
from hesap import Fatura
from yardimci import temizle

def main():
    f = Fatura()
    f.ekle(temizle("  iscilik "), 100)
    print(f.ozet())

if __name__ == "__main__":
    main()
