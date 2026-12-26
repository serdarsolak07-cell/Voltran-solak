import subprocess, json, sys
cap="/media/s/PROJELER/Voltran/parcalayici-mcp/ciktilar/usb-demo-test/usb-rea-demo/fan.pcap"
def run(*a):
    r=subprocess.run(["python3","parcalayici.py",*a],capture_output=True,text=True,timeout=120)
    return r.returncode, (r.stdout+r.stderr)
rc,out=run("usb","scaffold_driver",json.dumps({"capture":cap}))
print("scaffold rc",rc,"driver?", "class" in out or "def set_" in out, out[:200].replace("\n"," "))
rc,out=run("usb","lookup_device",json.dumps({"device":"1e71:170e"}))
print("lookup rc",rc,out[:300].replace("\n"," "))
rc,out=run("usb","replay_packet",json.dumps({"vid":1,"pid":2,"endpoint":1,"hex_data":"00"}))
print("replay rc",rc,"blocked?", "allowlist" in out)
rc,out=run("usb","capture_start",json.dumps({"out":"/tmp/x.pcapng"}))
print("capture rc",rc,"blocked?", "allowlist" in out)
# MCP stdio tools/list + call
msgs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"t","version":"1"}}},
{"jsonrpc":"2.0","method":"notifications/initialized"},
{"jsonrpc":"2.0","id":2,"method":"tools/list"},
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"parcalayici_usb_durum","arguments":{"arac_sayisi":True}}},
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"parcalayici_saglik","arguments":{}}}]
p=subprocess.run(["python3","parcalayici.py","mcp"],input="\n".join(map(json.dumps,msgs)),capture_output=True,text=True,timeout=60)
for line in p.stdout.splitlines():
    d=json.loads(line)
    if d.get("id")==2: print("mcp tools",[t["name"] for t in d["result"]["tools"]])
    if d.get("id") in (3,4): print("mcp call",d["id"],str(d["result"])[:220])
print("mcp stderr",p.stderr[:200])
