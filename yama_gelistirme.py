#!/usr/bin/env python3
"""gelistirme_eksikler entegrasyon yamasi (idempotent)."""
from pathlib import Path
V = Path(__file__).resolve().parent
def yama(dosya, eski, yeni, ad):
    p = V / dosya; t = p.read_text(encoding="utf-8")
    if yeni in t: print("zaten", ad); return
    assert eski in t, f"bulunamadi: {ad}"
    p.write_text(t.replace(eski, yeni, 1), encoding="utf-8"); print("yama", ad)
# Panel modul + stdio
yama("panel/panel.py", '    ("mobilerun", "Mobil / Mobilerun", 3940, 3940, "Telefon kontrolü (Redmi 13, Mobilerun + ADB)"),',
     '    ("mobilerun", "Mobil / Mobilerun", 3940, 3940, "Telefon kontrolü (Redmi 13, Mobilerun + ADB)"),\n    ("bakim-mcp", "Bakım / Sağlık", 3941, 3941, "Sistem sağlığı, etkinlik akışı, rutinler, bağlayıcılar"),', "panel modul")
yama("panel/panel.py", '    "mobilerun": "bash /media/s/PROJELER/Voltran/mobilerun/scripts/mcp.sh",',
     '    "mobilerun": "bash /media/s/PROJELER/Voltran/mobilerun/scripts/mcp.sh",\n    "bakim-mcp": "bash /media/s/PROJELER/Voltran/bakim-mcp/scripts/mcp.sh",', "panel stdio")
# Panel sekme + pane
yama("panel/panel.py", '<button class="tab" data-p="sohbet">Sohbet</button></div>',
     '<button class="tab" data-p="sohbet">Sohbet</button><button class="tab" data-p="saglik" onclick="loadSaglik()">Sağlık &amp; Etkinlik</button></div>', "panel sekme")
yama("panel/panel.py", '<div class="pane" id="p-mcp">',
     '''<div class="pane" id="p-saglik">
<p class="mut">Merkezi bakım: modül durumu, GPU, yedek, görevler ve canlı arka plan etkinlik akışı (bakim-mcp 3941).</p>
<button class="btn ghost sm" onclick="loadSaglik()">Yenile</button>
<div id="saglik-ozet" style="margin:10px 0"></div><div id="etkinlik-liste"></div></div>
<div class="pane" id="p-mcp">''', "panel pane")
yama("panel/panel.py", "async function loadMods(){",
     """async function loadSaglik(){try{const s=await jget('/api/saglik');const e=await jget('/api/etkinlik');
$('saglik-ozet').innerHTML='<b>'+s.acik_sayisi+'/'+s.toplam+' modül açık</b> · GPU: '+(s.gpu||'-')+'<br>Görevler: '+JSON.stringify(s.gorev_durumlari||{})+'<br>Son yedek: '+(s.son_yedek||'-')+'<br>'+s.moduller.map(m=>(m.acik?'🟢':'🔴')+' '+m.id+' :'+m.port).join(' · ');
$('etkinlik-liste').innerHTML='<h4>Canlı Etkinlik Akışı</h4>'+(e.etkinlikler||[]).slice(0,50).map(x=>'<div class="mut">'+new Date(x.zaman*1000).toLocaleTimeString()+' · '+x.kaynak+' · '+x.olay+' · '+(x.detay||'')+'</div>').join('');
}catch(err){$('saglik-ozet').textContent='Bakım modülü kapalı (3941): '+err}}
async function loadMods(){""", "panel js")
yama("panel/panel.py", '        elif p == "/api/modules":',
     '''        elif p in ("/api/saglik", "/api/etkinlik"):
            try:
                _u = "http://127.0.0.1:3941" + p
                with urllib.request.urlopen(_u, timeout=5) as _r:
                    self._send(200, json.loads(_r.read().decode()))
            except Exception as _e:
                self._send(502, {"error": f"bakim-mcp kapali: {_e}"})
        elif p == "/api/modules":''', "panel proxy")
# Beyin modul + araclar
yama("beyin-mcp/beyin_mcp.py", '    "mobil": (3940, None),',
     '    "mobil": (3940, None), "bakim": (3941, None),', "beyin modul")
yama("beyin-mcp/beyin_mcp.py", ' "modul_durumu":',
     ''' "sistem_sagligi": ("bakim", "sistem_sagligi", "Merkezi bakim: tum moduller, GPU/VRAM, son yedek, gorev durumlari, baglayicilar (bakim-mcp 3941)", S({}), False, False),
 "etkinlikler": ("bakim", "etkinlikler", "Canli arka plan etkinlik akisi: telefon dokunuslari, rutinler, modul olaylari", S({"limit": INT}), False, False),
 "rutin_listele": ("bakim", "rutin_listele", "Zamanli rutinleri listele", S({}), False, False),
 "rutin_ekle": ("bakim", "rutin_ekle", "Zamanli rutin ekle: aralik_dakika veya saat HH:MM", S({"ad": STR, "gorev": STR, "aralik_dakika": INT, "saat": STR}, ["ad", "gorev"]), True, False),
 "baglayici_durum": ("bakim", "baglayici_durum", "Gmail/Takvim/Drive/Telegram baglanti durumu (salt-okunur/taslak)", S({}), False, False),
 "gmail_ara": ("bakim", "gmail_ara", "Gmail salt-okunur arama (bagliysa)", S({"sorgu": STR, "adet": INT}), False, False),
 "takvim_yaklasan": ("bakim", "takvim_yaklasan", "Yaklasan takvim etkinlikleri (bagliysa)", S({"adet": INT}), False, False),
 "drive_ara": ("bakim", "drive_ara", "Google Drive dosya arama (bagliysa)", S({"sorgu": STR, "adet": INT}), False, False),
 "sablon_bul": ("bakim", "sablon_bul", "Ekranda kayitli buton sablonunu hizli yerel tanima ile bul (VLM oncesi)", S({"ekran_yolu": STR, "ad": STR}, ["ekran_yolu"]), False, False),
 "modul_durumu":''', "beyin araclar")
# Baslat/durdur/gozetmen
yama("voltran-calistir.sh", "talimat-mcp mobilerun beyin-mcp", "talimat-mcp mobilerun bakim-mcp beyin-mcp", "calistir")
yama("voltran-durdur.sh", "beyin-mcp mobilerun talimat-mcp", "beyin-mcp bakim-mcp mobilerun talimat-mcp", "durdur")
yama("autostart/voltran-baslat.sh", "talimat-mcp mobilerun beyin-mcp", "talimat-mcp mobilerun bakim-mcp beyin-mcp", "autostart")
yama("autostart/voltran-gozetmen.sh", '  "mobilerun:.run/mobil-mcp.pid"',
     '  "mobilerun:.run/mobil-mcp.pid"\n  "bakim-mcp:.run/bakim-mcp.pid"', "gozetmen")
# Otonom oyun: sablon + izleyici + etkinlik
yama("mobilerun/otonom_oyun.py", "from datetime import datetime",
     """from datetime import datetime
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
try:
    from ortak import etkinlik as _etkinlik
    from ortak.durum_izleyici import DurumIzleyici as _Izleyici
    from ortak.sablon_tanima import sablon_bul as _sablon_bul, sablon_listele as _sablon_listele
except Exception:
    _etkinlik = _Izleyici = _sablon_bul = _sablon_listele = None""", "otonom import")
yama("mobilerun/otonom_oyun.py", "    gecmis = []\n    eylem_sayisi = 0",
     """    gecmis = []
    eylem_sayisi = 0
    izleyici = _Izleyici("/tmp/voltran-otonom-checkpoint.json", esik=2) if _Izleyici else None
    if _etkinlik: _etkinlik.yaz("otonom-oyun", "basladi", args.oyun)""", "otonom izleyici")
yama("mobilerun/otonom_oyun.py", "        # 4) gorsel karar",
     """        # 3b) hizli sablon tanima: kayitli buton bulunursa VLM'e sormadan dokun
        if _sablon_bul and _sablon_listele and _sablon_listele() and not args.kuru_calistir:
            try:
                _sb = _sablon_bul(yol)
            except Exception:
                _sb = None
            if _sb and koordinat_guvenli_mi(_sb["x"], _sb["y"], genislik, yukseklik)[0]:
                log("adim %d: sablon '%s' skor=%.2f xy=(%s,%s) %sms -> dokunuldu (VLM atlandi)"
                    % (adim, _sb["ad"], _sb["skor"], _sb["x"], _sb["y"], _sb["sure_ms"]))
                if _etkinlik: _etkinlik.yaz("otonom-oyun", "sablon_dokunus", _sb["ad"], x=_sb["x"], y=_sb["y"])
                istemci.mobil_arac("telefon_dokun", {"x": _sb["x"], "y": _sb["y"]})
                eylem_sayisi += 1
                _bekle_kesilebilir(args.bekle, args.dur_dosyasi)
                continue
        # 4) gorsel karar""", "otonom sablon")
yama("mobilerun/otonom_oyun.py", '                eylem_sayisi += 1\n                log(ozet + " -> yapildi")',
     '''                eylem_sayisi += 1
                log(ozet + " -> yapildi")
                if _etkinlik: _etkinlik.yaz("otonom-oyun", karar["eylem"], karar["neden"][:120], x=karar["x"], y=karar["y"])
                if izleyici:
                    _karar = izleyici.kaydet({"eylem": karar["eylem"], "x": karar["x"], "y": karar["y"]}, yol, karar["neden"])
                    if _karar == "dur":
                        return dur("durum izleyici: ayni eylem ayni ekranda sonuc vermedi, checkpoint kaydedildi")
                    if _karar == "strateji_degistir":
                        log("durum izleyici: ayni eylem tekrarlandi, sonraki adimda farkli strateji dene")
                        gecmis.append("UYARI: onceki eylem ekrani degistirmedi, farkli yere/eyleme git")''', "otonom takip")
# Model: iki asamali bolge
yama("model-mcp/model_mcp.py", "def gorsel_incele(args):",
     '''def bolge_kirp(yol, x, y, yaricap=160, buyut=3):
    """Iki asamali hedefleme yardimcisi (ortak.koordinat)."""
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from ortak.koordinat import bolge_kirp as _bk
    return _bk(yol, x, y, yaricap, buyut)

def gorsel_incele(args):''', "model bolge")
yama("model-mcp/model_mcp.py", "    izgara_yolu = None\n    try:\n        izgara_yolu = izgara_ciz(yol)",
     """    bolge_bilgi = None
    if args.get("bolge_x") is not None and args.get("bolge_y") is not None:
        try:
            bolge_bilgi = bolge_kirp(yol, int(args["bolge_x"]), int(args["bolge_y"]))
            yol = Path(bolge_bilgi["dosya"])
            soru += (" Bu kirpilmis/buyutulmus bolgedir; kirmizi arti onceki tahmindir. "
                     "Tam merkezi bu goruntude bul.")
        except Exception:
            bolge_bilgi = None
    izgara_yolu = None
    try:
        izgara_yolu = izgara_ciz(yol)""", "model bolge kullanim")
print("YAMA TAMAM")
