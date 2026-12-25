import json, subprocess, sys, time, urllib.request, os
env = {k:v for k,v in os.environ.items() if k not in ("LD_LIBRARY_PATH","PYTHONHOME")}
srv = subprocess.Popen([sys.executable,"hafiza.py","sunucu"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def get(p):
    with urllib.request.urlopen("http://127.0.0.1:3925"+p, timeout=5) as r:
        return json.load(r)
try:
    time.sleep(2)
    print("saglik", get("/api/saglik"))
    m = get("/utcp"); print("utcp araclar", len(m["tools"]), [t["name"] for t in m["tools"]])
    print("manual surum", get("/manual")["manual_version"])
    print("ara anahtarlar", list(get("/api/ara?q=gece&limit=2").keys()))
    print("cekirdek", str(get("/api/cekirdek"))[:100])
    for t in m["tools"]:
        tpl = t["tool_call_template"]
        if tpl["http_method"] == "GET":
            yol = tpl["url"].split("3925",1)[1]
            if t["name"]=="hafiza_ara": yol += "?q=gece&limit=1"
            if t["name"]=="hafiza_gecmis": yol += "?limit=1"
            get(yol); print("GET ok", t["name"])
    print("TEST-OK")
finally:
    srv.terminate(); srv.wait(timeout=5)
    print("sunucu kapandi")
