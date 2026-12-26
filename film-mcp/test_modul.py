#!/usr/bin/env python3
import json, urllib.request
BASE="http://127.0.0.1:3946"
def req(path,payload=None,sid=""):
 h={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
 if sid: h["Mcp-Session-Id"]=sid
 r=urllib.request.Request(BASE+path,data=json.dumps(payload).encode() if payload else None,headers=h)
 with urllib.request.urlopen(r,timeout=15) as resp: return resp.read().decode("utf-8","replace"),resp.headers.get("Mcp-Session-Id") or sid
def parse(b):
 try: return json.loads(b)
 except Exception:
  lines=[x[5:].strip() for x in b.splitlines() if x.startswith("data:")]
  return json.loads(lines[-1]) if lines else {}
health=json.loads(req("/api/health")[0]); assert health.get("status")=="ok",health
body,sid=req("/mcp/",{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"voltran-test","version":"1"}}})
assert sid,body
req("/mcp/",{"jsonrpc":"2.0","method":"notifications/initialized"},sid)
tools=parse(req("/mcp/",{"jsonrpc":"2.0","id":1,"method":"tools/list"},sid)[0])["result"]["tools"]
names=[t["name"] for t in tools]; assert "film_ara" in names and "sistem_durumu" in names,names
out=parse(req("/mcp/",{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"sistem_durumu","arguments":{}}},sid)[0])
text=out["result"]["content"][0]["text"]; assert "film-arama" in text,text
print("OK film-mcp 3946 arac:",len(names),names); print(text)
