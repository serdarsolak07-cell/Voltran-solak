import json, urllib.request
def post(url, body, timeout=240):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())
msg = ("voltran-test klasorunun icinde envanter-test.txt adinda bir metin "
       "dosyasi olustur, icine bugunun tarihini ve saatini yaz, sonra "
       "dosyayi geri okuyup dogrula ve detayli rapor ver.")
r = post("http://127.0.0.1:3950/api/chat",
         {"message": msg, "mod": "onayli", "provider": "otomatik", "history": []})
for i in range(6):
    print("TUR", i, "DURUM:", r.get("gorev_durumu"), "ONAY:", r.get("onay"))
    print("ADIMLAR:", json.dumps(r.get("adimlar"), ensure_ascii=False))
    if not r.get("onay"):
        break
    r = post("http://127.0.0.1:3950/api/beyin-onay",
             {"oturum": r.get("oturum"), "onay_id": r["onay"]["id"], "karar": True})
print("SAGLAYICI:", r.get("saglayici"), "MODEL:", r.get("model"),
      "OTOMATIK_DEVAM:", r.get("otomatik_devam"))
print("CEVAP:\n", r.get("reply"))
