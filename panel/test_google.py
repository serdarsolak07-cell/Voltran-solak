import json, urllib.request
B="http://127.0.0.1:3950"
def get(p):
    with urllib.request.urlopen(B+p,timeout=15) as r: return r.status,r.read().decode()
def post(p,b):
    req=urllib.request.Request(B+p,data=json.dumps(b).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=15) as r: return r.status,json.loads(r.read())
s,h=get("/"); assert s==200 and "Google Bağlantısı" in h and "p-google" in h and "loadGoogle" in h, "google sekmesi yok"
s,d=get("/api/google-durum"); g=json.loads(d)
assert s==200 and set(g)>={"bagli","gmail","takvim","drive","token_dosya","kapsamlar"}
assert "access_token" not in d, "belirtec siziyor"
once=json.loads(get("/api/ayarlar")[1])
try:
    s,r=post("/api/ayarlar",{"google_gmail":False,"google_takvim":True,"google_drive":False})
    assert r["ayarlar"]["google_gmail"] is False and r["ayarlar"]["google_drive"] is False
    g=json.loads(get("/api/google-durum")[1])
    assert g["gmail"]["etkin"] is False and g["takvim"]["etkin"] is True
finally:
    post("/api/ayarlar",{"google_gmail":once.get("google_gmail",True),"google_takvim":once.get("google_takvim",True),"google_drive":once.get("google_drive",True)})
print("google panel testi gecti; bagli=",g["bagli"])
