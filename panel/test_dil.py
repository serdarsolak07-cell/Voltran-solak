import urllib.request, urllib.error, json
def req(p,b=None):
    r=urllib.request.Request("http://127.0.0.1:3950"+p,
        data=json.dumps(b).encode() if b is not None else None,
        headers={"Content-Type":"application/json"})
    try:
        return urllib.request.urlopen(r,timeout=60).read().decode()
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code} "+e.read().decode()
print("health",req("/health"))
a=json.loads(req("/api/ayarlar")); print("dil once",a["dil"])
idx=req("/"); print("i18n", "I18N_EN" in idx, "Interface language" in idx, "applyLang" in idx)
print("en",req("/api/ayarlar",{"dil":"en"})[:120])
print("chat-en",req("/api/chat",{"message":"hello"})[:340])
print("geri",req("/api/ayarlar",{"dil":a["dil"]})[:120])
print("dil son",json.loads(req("/api/ayarlar"))["dil"])
