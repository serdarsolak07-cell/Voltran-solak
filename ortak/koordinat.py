"""Iki asamali hedefleme: once bolgeyi kirp/buyut, sonra tam merkezi bul."""
from pathlib import Path
def bolge_kirp(yol, x, y, yaricap=160, buyut=3):
    from PIL import Image, ImageDraw
    yol = Path(yol)
    with Image.open(yol) as im:
        w, h = im.size
        x0, y0 = max(0, int(x) - yaricap), max(0, int(y) - yaricap)
        x1, y1 = min(w, int(x) + yaricap), min(h, int(y) + yaricap)
        kirp = im.crop((x0, y0, x1, y1)).convert("RGB")
    kirp = kirp.resize((kirp.width * buyut, kirp.height * buyut), Image.NEAREST)
    ciz = ImageDraw.Draw(kirp)
    cx, cy = (int(x) - x0) * buyut, (int(y) - y0) * buyut
    ciz.line([(cx - 20, cy), (cx + 20, cy)], fill=(255, 0, 0), width=3)
    ciz.line([(cx, cy - 20), (cx, cy + 20)], fill=(255, 0, 0), width=3)
    hedef = yol.with_name(yol.stem + "-bolge.png")
    kirp.save(hedef)
    return {"dosya": str(hedef), "x0": x0, "y0": y0, "buyut": buyut,
            "merkez": [int(x), int(y)],
            "not": "Kirpilmis goruntude bulunan noktayi buyut'e bolup x0/y0 ekleyerek orijinal koordinata cevir."}
def kirptan_orijinal(x0, y0, buyut, kx, ky):
    return int(x0 + kx / buyut), int(y0 + ky / buyut)
