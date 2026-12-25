"""Hizli yerel sablon tanima: OpenCV varsa onu, yoksa numpy FFT korelasyonunu kullanir.
VLM yalnizca sablon bulunamazsa devreye girer (hibrit)."""
import json, time
from pathlib import Path
VOLTRAN = Path(__file__).resolve().parent.parent
SABLON_DIZIN = VOLTRAN / "mobilerun" / "sablonlar"
def _gri(yol):
    from PIL import Image
    import numpy as np
    with Image.open(yol) as im:
        return np.asarray(im.convert("L"), dtype=np.float32)
def _esle_cv2(ekran, sablon):
    import cv2
    sonuc = cv2.matchTemplate(ekran.astype("uint8"), sablon.astype("uint8"), cv2.TM_CCOEFF_NORMED)
    _, skor, _, yer = cv2.minMaxLoc(sonuc)
    return float(skor), int(yer[0]), int(yer[1])
def _esle_numpy(ekran, sablon):
    import numpy as np
    ekran = ekran.astype(np.float64); sablon = sablon.astype(np.float64)
    e = ekran - ekran.mean(); s = sablon - sablon.mean()
    fh, fw = e.shape[0] + s.shape[0], e.shape[1] + s.shape[1]
    kor = np.fft.irfft2(np.fft.rfft2(ekran, (fh, fw)) * np.conj(np.fft.rfft2(s, (fh, fw))), (fh, fw))
    kor = kor[: e.shape[0] - s.shape[0] + 1, : e.shape[1] - s.shape[1] + 1]
    # Yerel enerji (integral goruntu) ile gercek normalize capraz korelasyon
    th, tw = s.shape
    integral = np.pad((ekran ** 2).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    yerel = (integral[th:, tw:] - integral[:-th, tw:] - integral[th:, :-tw] + integral[:-th, :-tw])
    yerel = yerel[:kor.shape[0], :kor.shape[1]]
    integral2 = np.pad(ekran.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    yerel_toplam = (integral2[th:, tw:] - integral2[:-th, tw:] - integral2[th:, :-tw] + integral2[:-th, :-tw])
    yerel_toplam = yerel_toplam[:kor.shape[0], :kor.shape[1]]
    yerel_varyans = np.maximum(0.0, yerel - (yerel_toplam ** 2) / s.size)
    payda = np.sqrt(yerel_varyans) * np.sqrt((s ** 2).sum())
    skor_harita = kor / np.maximum(payda, 1.0)
    y, x = np.unravel_index(int(np.argmax(skor_harita)), skor_harita.shape)
    return float(min(1.0, skor_harita[y, x])), int(x), int(y)
def sablon_bul(ekran_yolu, ad=None, esik=0.85, dizin=None):
    dizin = Path(dizin) if dizin else SABLON_DIZIN
    if not dizin.exists(): return None
    dosyalar = [dizin / f"{ad}.png"] if ad else sorted(dizin.glob("*.png"))
    try: dosyalar = [d for d in dosyalar if d.resolve() != Path(ekran_yolu).resolve()]
    except Exception: pass
    ekran = _gri(ekran_yolu); en_iyi = None; t0 = time.monotonic()
    for dosya in dosyalar:
        if not dosya.exists(): continue
        sablon = _gri(dosya)
        if sablon.shape[0] > ekran.shape[0] or sablon.shape[1] > ekran.shape[1]: continue
        try: skor, x, y = _esle_cv2(ekran, sablon); motor = "opencv"
        except Exception: skor, x, y = _esle_numpy(ekran, sablon); motor = "numpy"
        aday = {"ad": dosya.stem, "skor": round(skor, 4), "x": x + sablon.shape[1] // 2,
                "y": y + sablon.shape[0] // 2, "motor": motor,
                "sure_ms": int((time.monotonic() - t0) * 1000)}
        if en_iyi is None or aday["skor"] > en_iyi["skor"]: en_iyi = aday
    return en_iyi if en_iyi and en_iyi["skor"] >= esik else None
def sablon_kaydet(ekran_yolu, ad, x, y, genislik, yukseklik, dizin=None):
    from PIL import Image
    dizin = Path(dizin) if dizin else SABLON_DIZIN
    dizin.mkdir(parents=True, exist_ok=True)
    guvenli = "".join(c if c.isalnum() or c in "-_" else "_" for c in str(ad))[:60] or "sablon"
    with Image.open(ekran_yolu) as im:
        kutu = (max(0, int(x)), max(0, int(y)), int(x) + int(genislik), int(y) + int(yukseklik))
        im.crop(kutu).save(dizin / f"{guvenli}.png")
    return str(dizin / f"{guvenli}.png")
def sablon_listele(dizin=None):
    dizin = Path(dizin) if dizin else SABLON_DIZIN
    return sorted(p.stem for p in dizin.glob("*.png")) if dizin.exists() else []
