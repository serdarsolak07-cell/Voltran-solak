import json, urllib.request, urllib.error
B = "http://127.0.0.1:3950"
def get(p, h=None):
    req = urllib.request.Request(B+p, headers=h or {})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
def post(p, b, h=None):
    req = urllib.request.Request(B+p, data=json.dumps(b).encode(),
        headers={"Content-Type": "application/json", **(h or {})})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")
print("health", get("/health"))
s, h = get("/"); print("index", s, len(h), "Ayarlar" in h, "Mikrofon" in h, "MCP Modüller" in h)
print("modules", [(m["id"], m["up"]) for m in json.loads(get("/api/modules")[1])["modules"]])
print("ayarlar", get("/api/ayarlar")[0])
r = post("/api/ayarlar", {"tema": "mor", "temperature": 9, "max_tokens": 999999})
print("ayar-clamp", r[0], r[1]["ayarlar"]["tema"], r[1]["ayarlar"]["temperature"], r[1]["ayarlar"]["max_tokens"])
print("ayar-geri", post("/api/ayarlar", {"tema": "koyu", "temperature": 0.7, "max_tokens": 1024})[0])
print("model", [(p["id"], p["anahtar_var"]) for p in json.loads(get("/api/model")[1])["providers"]])
print("kotu-origin", post("/api/ayarlar", {}, {"Origin": "http://evil.example"})[0])
print("kotu-env", post("/api/model/anahtar", {"env": "PATH", "value": "x"})[0])
print("ses", get("/api/ses/durum"))
print("chat", post("/api/chat", {"message": "merhaba", "provider": "otomatik"}))
print("model-test", post("/api/model/test", {"saglayici": "deepseek"}))
print("modul-yeniden-web", post("/api/modul", {"id": "web-mcp", "action": "yeniden"}))
