import json,urllib.request,pathlib,sys
tok=json.loads(pathlib.Path("Voltran/beyin-mcp/config.json").read_text())["token"]
def post(p,b):
 req=urllib.request.Request("http://127.0.0.1:3936"+p,data=json.dumps(b).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+tok})
 return json.loads(urllib.request.urlopen(req,timeout=280).read())
if sys.argv[1]=="onay":
 r=post("/api/onay",{"oturum":sys.argv[2],"onay_id":sys.argv[3],"karar":True})
else:
 r=post("/api/gorev",{"message":sys.argv[1],"mod":sys.argv[2] if len(sys.argv)>2 else "onayli","provider":"openrouter"})
print(json.dumps(r,ensure_ascii=False)[:3500])
