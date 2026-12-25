#!/usr/bin/env python3
"""Modul testi: initialize + tools/list + (istenirse) example.com acma.
Kullanim: python3 test_modul.py [port]"""
import json, sys, urllib.request
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 3942
def cagri(method, params=None, sid=None):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"] = sid
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/mcp",
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode(), headers=h)
    with urllib.request.urlopen(req, timeout=90) as r:
        govde, sid = r.read().decode(), r.headers.get("Mcp-Session-Id") or sid
    satirlar = [x[5:].strip() for x in govde.splitlines() if x.startswith("data:")]
    return sid, json.loads(satirlar[-1]) if satirlar else json.loads(govde)
sid, init = cagri("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                 "clientInfo": {"name": "voltran-test", "version": "1"}})
assert sid, "oturum id yok"
_, liste = cagri("tools/list", sid=sid)
araclar = [t["name"] for t in liste["result"]["tools"]]
print(PORT, init["result"]["serverInfo"], len(araclar), "arac:", araclar)
assert araclar
print("TEST GECTI")
