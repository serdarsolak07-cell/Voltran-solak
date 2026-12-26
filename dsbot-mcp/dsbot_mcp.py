#!/usr/bin/env python3
"""DS Bot <-> Voltran köprüsü: Grok Bot grup mantığı.
Serdar DS Chief ile konuşur; Chief görevi Voltran beynine verir; sonuç grupta görünür.
Yalnız 127.0.0.1:3947. DS Bot yerel gateway (17830) açıksa durumu raporlanır;
gateway tokenı kullanıcı Settings->Connect->API'den oluşturur, burada saklanmaz.
Onaylı mod: Voltran görevleri mod=onayli ile gider, yazma/komut onay kapısında kalır.
"""
import json, os, threading, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
BASE=Path(__file__).resolve().parent; VOLTRAN=BASE.parent
PORT=int(os.environ.get("DSBOT_BRIDGE_PORT","3947"))
OLLAMA=os.environ.get("OLLAMA_BASE","http://127.0.0.1:11434/v1")
MODEL=os.environ.get("DSBOT_MODEL","qwen3.8-27b-heretic:32k")
STORE=BASE/"grup.jsonl"; LOCK=threading.Lock()
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
def append(kim,metin,tip="mesaj"):
    r={"zaman":now(),"kim":kim,"metin":str(metin)[:12000],"tip":tip}
    with LOCK:
        with STORE.open("a",encoding="utf-8") as f: f.write(json.dumps(r,ensure_ascii=False)+"\n")
    return r
def read_all(n=100):
    if not STORE.exists(): return []
    rows=[]
    for line in STORE.read_text(encoding="utf-8",errors="replace").splitlines()[-n:]:
        try: rows.append(json.loads(line))
        except Exception: pass
    return rows
def http_json(url,body=None,timeout=30,headers=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json",**(headers or {})},method="POST" if data else "GET")
    with urllib.request.urlopen(req,timeout=timeout) as r: return json.loads(r.read().decode("utf-8","replace") or "{}")
def probe(url):
    try:
        req=urllib.request.Request(url,method="GET")
        with urllib.request.urlopen(req,timeout=3) as r: return r.status
    except urllib.error.HTTPError as e: return e.code
    except Exception: return 0
def durum():
    ollama=False; model=False
    try:
        d=http_json("http://127.0.0.1:11434/api/tags",timeout=5); ollama=True
        model=any(m.get("name")==MODEL for m in d.get("models",[]))
    except Exception: pass
    return {"ok":True,"servis":"dsbot-kopru","port":PORT,"model":MODEL,"ollama":ollama,"model_var":model,
            "ds_gateway_17830":probe("http://127.0.0.1:17830/"),
            "voltran_panel":probe("http://127.0.0.1:3950/health"),
            "voltran_beyin":probe("http://127.0.0.1:3936/health"),
            "ds_klasor":str(VOLTRAN/"ds-bot"),"ds_kurulu":(VOLTRAN/"ds-bot"/"baslat.sh").exists()}
def chief_plan(mesaj):
    try:
        d=http_json(OLLAMA+"/chat/completions",{"model":MODEL,"messages":[
            {"role":"system","content":"Sen DS Bot Chief'sin. Kullanıcının isteğini Voltran'a verilecek net, tek görev cümlesine çevir. Türkçe, kısa, sadece görev metni yaz."},
            {"role":"user","content":mesaj}],"temperature":0.2,"max_tokens":300},timeout=180)
        return d["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return mesaj  # model yoksa isteği aynen ilet
def isle(mesaj):
    append("Serdar",mesaj)
    gorev=chief_plan(mesaj)
    append("DS Chief","Voltran'a görev veriyorum: "+gorev,"gorev")
    try:
        r=http_json("http://127.0.0.1:3950/api/chat",{"message":"[DS Chief görevi] "+gorev,"mod":"onayli"},timeout=900)
        cevap=r.get("reply") or r.get("sonuc") or json.dumps(r,ensure_ascii=False)[:4000]
        if r.get("onay"): cevap+="\n(Onay bekleyen adım var; Voltran panelinden onaylanmalı.)"
        append("Voltran",cevap,"sonuc")
    except Exception as e:
        append("Voltran",f"Görev iletilemedi: {e}","hata")
TOOLS=[{"name":"ds_durum","description":"DS Bot köprü/model/gateway durumu","inputSchema":{"type":"object","properties":{}}},
{"name":"ds_grup_oku","description":"Grup mesajlarını oku","inputSchema":{"type":"object","properties":{"adet":{"type":"integer"}}}},
{"name":"ds_grup_gonder","description":"Chief'e mesaj gönder, Voltran'a görev verilir (onaylı mod)","inputSchema":{"type":"object","properties":{"mesaj":{"type":"string"}},"required":["mesaj"]}}]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send_json(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p=self.path.split("?")[0]
        if p in ("/health","/api/health","/api/durum"): self.send_json(durum())
        elif p=="/api/grup": self.send_json({"mesajlar":read_all()})
        else: self.send_json({"error":"not found"},404)
    def do_POST(self):
        try: body=json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except Exception: body={}
        p=self.path.split("?")[0]
        if p=="/api/grup/gonder":
            m=str(body.get("message") or body.get("mesaj") or "").strip()
            if not m: return self.send_json({"error":"mesaj boş"},400)
            threading.Thread(target=isle,args=(m,),daemon=True).start()
            return self.send_json({"ok":True,"durum":"Chief görevi aldı, gruptan takip et"})
        if p=="/mcp":
            method=body.get("method"); mid=body.get("id")
            if method=="initialize": res={"protocolVersion":"2025-03-26","capabilities":{"tools":{}},"serverInfo":{"name":"dsbot-kopru","version":"1"}}
            elif method=="tools/list": res={"tools":TOOLS}
            elif method=="tools/call":
                name=(body.get("params") or {}).get("name"); args=(body.get("params") or {}).get("arguments") or {}
                if name=="ds_durum": out=durum()
                elif name=="ds_grup_oku": out={"mesajlar":read_all(int(args.get("adet") or 50))}
                elif name=="ds_grup_gonder":
                    threading.Thread(target=isle,args=(str(args.get("mesaj") or ""),),daemon=True).start(); out={"ok":True}
                else: out={"error":"bilinmeyen araç"}
                res={"content":[{"type":"text","text":json.dumps(out,ensure_ascii=False)}]}
            else: res={}
            return self.send_json({"jsonrpc":"2.0","id":mid,"result":res})
        self.send_json({"error":"not found"},404)
if __name__=="__main__":
    print(f"DS Bot köprüsü http://127.0.0.1:{PORT}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),H).serve_forever()
