import json, urllib.request
def post(url, body, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())
r = post("http://127.0.0.1:3950/api/chat",
         {"message": "bu platformda neler yapabiliyorsun", "mod": "onayli",
          "provider": "otomatik", "history": []})
print("SAGLAYICI:", r.get("saglayici"), "MODEL:", r.get("model"))
print("DURUM:", r.get("gorev_durumu"), "OTOMATIK_DEVAM:", r.get("otomatik_devam"))
print("ADIMLAR:", json.dumps(r.get("adimlar"), ensure_ascii=False))
print("CEVAP:\n", r.get("reply"))
