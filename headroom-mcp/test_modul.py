import urllib.request, json
def req(payload, sid=None):
    h={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"]=sid
    r=urllib.request.Request("http://127.0.0.1:3944/mcp",data=json.dumps(payload).encode(),headers=h)
    with urllib.request.urlopen(r,timeout=60) as resp:
        return resp.read().decode(), resp.headers.get("Mcp-Session-Id")
def parse(body):
    for line in body.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:])
    return json.loads(body)
body,sid=req({"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"1"}}})
print("oturum:",sid)
try: req({"jsonrpc":"2.0","method":"notifications/initialized"},sid)
except Exception as e: print("notif",e)
body,_=req({"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}},sid)
tools=parse(body)["result"]["tools"]
for t in tools:
    print(t["name"], list(t.get("inputSchema",{}).get("properties",{}).keys()))
content=json.dumps([{"id":i,"name":"item","status":"ok"} for i in range(200)])
body,_=req({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"headroom_compress","arguments":{"content":content}}},sid)
print(parse(body)["result"]["content"][0]["text"][:600])
