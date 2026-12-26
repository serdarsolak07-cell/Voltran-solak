import json,urllib.request
def get(p):
    with urllib.request.urlopen("http://127.0.0.1:3947"+p,timeout=10) as r: return json.loads(r.read())
d=get("/health"); assert d["ok"] and d["port"]==3947, d
g=get("/api/grup"); assert "mesajlar" in g
print("dsbot-mcp test OK", d["model"], "ollama", d["ollama"])
