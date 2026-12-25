"""Gunluk hesap baglayicilari: salt-okunur + taslak odakli.
OAuth belirteci data/google-token.json icindeyse Gmail/Takvim/Drive okunur;
yoksa 'bagli degil' doner, hicbir sey gonderilmez. Telegram bildirimi yalnizca
acik onay=True ile ve token+chat tanimliysa gider."""
import json, os, urllib.request, urllib.parse
from pathlib import Path
VOLTRAN = Path(__file__).resolve().parent.parent
TOKEN_DOSYA = VOLTRAN / "data" / "google-token.json"
def _token():
    try:
        d = json.loads(TOKEN_DOSYA.read_text(encoding="utf-8"))
        return d.get("access_token") or ""
    except Exception:
        return os.environ.get("GOOGLE_ACCESS_TOKEN", "")
def durum():
    bagli = bool(_token())
    return {"gmail": bagli, "takvim": bagli, "drive": bagli,
            "telegram": bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")),
            "not": "Google bagli" if bagli else "Google bagli degil: OAuth belirteci data/google-token.json icine konmali (salt-okunur kapsam)."}
def _get(url):
    tok = _token()
    if not tok: return {"hata": "bagli degil", "durum": durum()}
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())
def gmail_ara(sorgu="", adet=10):
    q = urllib.parse.quote(sorgu or "in:inbox")
    return _get(f"https://gmail.googleapis.com/gmail/v1/users/me/messages?maxResults={int(adet)}&q={q}")
def takvim_yaklasan(adet=10):
    import datetime
    simdi = urllib.parse.quote(datetime.datetime.now(datetime.timezone.utc).isoformat())
    return _get(f"https://www.googleapis.com/calendar/v3/calendars/primary/events?timeMin={simdi}&maxResults={int(adet)}&singleEvents=true&orderBy=startTime")
def drive_ara(sorgu="", adet=10):
    q = urllib.parse.quote(f"name contains '{sorgu}'") if sorgu else ""
    return _get(f"https://www.googleapis.com/drive/v3/files?pageSize={int(adet)}" + (f"&q={q}" if q else ""))
def taslak_hazirla(kime, konu, govde):
    """Gondermez; yalnizca taslak metni uretir, onay kullanicida."""
    return {"taslak": True, "kime": kime, "konu": konu, "govde": govde,
            "not": "Gonderilmedi. Gonderim kullanici onayiyla ayrica yapilir."}
def telegram_bildir(metin, onay=False):
    if not onay: return {"hata": "onay gerekli, gonderilmedi"}
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")
    if not tok or not chat: return {"hata": "telegram tanimli degil"}
    veri = urllib.parse.urlencode({"chat_id": chat, "text": str(metin)[:1000]}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=veri)
    with urllib.request.urlopen(req, timeout=20) as r:
        return {"ok": r.status == 200}
