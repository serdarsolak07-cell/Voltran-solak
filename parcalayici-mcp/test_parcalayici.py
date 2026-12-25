import subprocess,json,os,sys,time,urllib.request
env={k:v for k,v in os.environ.items() if k not in ("PYTHONHOME","PYTHONPATH","LD_LIBRARY_PATH")}
msgs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"t","version":"1"}}},
{"jsonrpc":"2.0","id":2,"method":"tools/list"},
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"parcalayici_rea_durum","arguments":{"arac_sayisi":True}}}]
p=subprocess.run([sys.executable,"parcalayici.py","mcp"],input="\n".join(json.dumps(m) for m in msgs)+"\n",capture_output=True,text=True,timeout=120,env=env)
for line in p.stdout.splitlines():
    d=json.loads(line)
    if d.get("id")==2: print("mcp tools:",[t["name"] for t in d["result"]["tools"]])
    if d.get("id")==3: print("rea durum:",d["result"]["content"][0]["text"][:300])
# panel
proc=subprocess.Popen([sys.executable,"parcalayici.py","panel","--port","18799"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
try:
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:18799/saglik",timeout=2) as r:
                print("panel saglik:",r.status,r.read().decode()[:400]); break
        except Exception: time.sleep(0.5)
    body=json.dumps({"yol":"/bin/true","model":False,"rea":False}).encode()
    req=urllib.request.Request("http://127.0.0.1:18799/api/analiz",data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=60) as r:
        d=json.loads(r.read()); print("panel analiz:",d["tur"],len(d["parcalar"]))
finally:
    proc.terminate()
