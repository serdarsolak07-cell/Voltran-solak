import subprocess, json, urllib.request, time, os, signal
env={k:v for k,v in os.environ.items() if k not in ("PYTHONHOME","PYTHONPATH")}
p=subprocess.Popen(["python3","hafiza.py","sunucu"],cwd="/media/s/PROJELER/Voltran/ortak-hafiza",env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
try:
    time.sleep(2)
    print("saglik",urllib.request.urlopen("http://127.0.0.1:3925/api/saglik",timeout=5).read())
    d=json.loads(urllib.request.urlopen("http://127.0.0.1:3925/api/ara?q=gece%20uyku",timeout=10).read())
    print("api ara fts",len(d["sonuclar"]),"anlam",len(d["anlam_yoluyla"]))
finally:
    p.terminate(); p.wait(timeout=5)
print("sunucu kapandi")
# MCP
m=subprocess.Popen(["python3","mcp_hafiza.py"],cwd="/media/s/PROJELER/Voltran/ortak-hafiza",env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
istekler=[
 {"jsonrpc":"2.0","id":1,"method":"initialize","params":{}},
 {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},
 {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"hafiza_sor","arguments":{"sorgu":"gece uyku"}}}]
out,_=m.communicate("\n".join(json.dumps(i) for i in istekler),timeout=30)
for satir in out.strip().splitlines():
    d=json.loads(satir)
    if d.get("id")==2: print("mcp aletler",[t["name"] for t in d["result"]["tools"]])
    if d.get("id")==3: print("mcp sor ok", "gece" in json.dumps(d,ensure_ascii=False).lower())
