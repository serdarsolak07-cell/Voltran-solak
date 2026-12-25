"""Uzun donguler icin durum izleyici + kontrol noktasi (checkpoint).
Ayni eylem ayni ekranda sonuc vermezse once strateji degistir, tekrar olursa temiz dur."""
import hashlib, json, time
from pathlib import Path
class DurumIzleyici:
    def __init__(self, checkpoint_yolu=None, esik=2):
        self.yol = Path(checkpoint_yolu) if checkpoint_yolu else None
        self.esik = max(2, int(esik)); self.adim = 0
        self.son_eylem = None; self.son_imza = None; self.tekrar = 0; self.gecmis = []
    @staticmethod
    def imza(dosya_yolu):
        try:
            h = hashlib.sha256()
            with open(dosya_yolu, "rb") as f:
                for parca in iter(lambda: f.read(65536), b""): h.update(parca)
            return h.hexdigest()[:16]
        except OSError:
            return ""
    def kaydet(self, eylem, ekran_yolu=None, detay=""):
        """Donus: 'devam' | 'strateji_degistir' | 'dur'"""
        self.adim += 1
        imza = self.imza(ekran_yolu) if ekran_yolu else ""
        anahtar = json.dumps(eylem, sort_keys=True, ensure_ascii=False) if isinstance(eylem, dict) else str(eylem)
        if anahtar == self.son_eylem and imza and imza == self.son_imza:
            self.tekrar += 1
        else:
            self.tekrar = 0
        self.son_eylem, self.son_imza = anahtar, imza
        karar = "dur" if self.tekrar >= self.esik else ("strateji_degistir" if self.tekrar == self.esik - 1 else "devam")
        self.gecmis.append({"adim": self.adim, "eylem": anahtar[:200], "imza": imza, "tekrar": self.tekrar, "karar": karar, "detay": str(detay)[:200], "zaman": time.time()})
        self.gecmis = self.gecmis[-100:]
        self.checkpoint()
        return karar
    def checkpoint(self):
        if not self.yol: return None
        try:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            veri = {"adim": self.adim, "son_eylem": self.son_eylem, "son_imza": self.son_imza,
                    "tekrar": self.tekrar, "gecmis": self.gecmis, "zaman": time.time()}
            gecici = self.yol.with_suffix(".tmp")
            gecici.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
            gecici.replace(self.yol)
            return str(self.yol)
        except OSError:
            return None
    @classmethod
    def yukle(cls, yol, esik=2):
        d = cls(yol, esik)
        try:
            v = json.loads(Path(yol).read_text(encoding="utf-8"))
            d.adim, d.son_eylem, d.son_imza = v.get("adim", 0), v.get("son_eylem"), v.get("son_imza")
            d.tekrar, d.gecmis = v.get("tekrar", 0), v.get("gecmis", [])
        except Exception:
            pass
        return d
def arac_cagrisi_dogrula(cagri, sema):
    """Basit sema dogrulama: zorunlu alan + tip. Donus (ok, hata)."""
    if not isinstance(cagri, dict): return False, "arac cagrisi nesne degil"
    for alan, tip in (sema or {}).items():
        if alan not in cagri: return False, f"zorunlu alan eksik: {alan}"
        if tip and not isinstance(cagri[alan], tip): return False, f"{alan} tipi yanlis"
    return True, ""
