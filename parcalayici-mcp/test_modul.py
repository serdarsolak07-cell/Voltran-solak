import json, urllib.request
def post(payload):
    r=urllib.request.Request("http://127.0.0.1:3945/mcp",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=120) as resp: return json.loads(resp.read())
print(urllib.request.urlopen("http://127.0.0.1:3945/saglik",timeout=5).read().decode()[:300])
tools=post({"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}})["result"]["tools"]
print("araclar:", [t["name"] for t in tools])
r=post({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"parcalayici_raporlar","arguments":{"adet":3}}})
print(r["result"]["content"][0]["text"][:500])
