#!/usr/bin/env python3
"""Canli test: baslat.sh sonrasi calistirilir."""
import json
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "config.json").read_text())
PANEL = f"http://127.0.0.1:{CFG['panel_port']}"
MCP = f"http://127.0.0.1:{CFG['mcp_port']}/mcp"
passed = 0


def check(name, cond):
    global passed
    assert cond, name
    passed += 1
    print("OK", name)


def req(url, data=None, headers=None):
    r = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8", "ignore"), resp.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore"), e.headers


code, body, _ = req(PANEL + "/api/health")
check("panel health", code == 200 and json.loads(body)["sablon"] > 100)
code, body, _ = req(PANEL + "/api/overview")
ov = json.loads(body)
check("overview", code == 200 and ov["sablon_sayisi"] > 100)
code, body, _ = req(PANEL + "/api/ara?q=restoran")
check("panel turkce arama", code == 200
      and json.loads(body)["sonuc_sayisi"] > 0)
first = json.loads(body)["sablonlar"][0]["ad"]
code, body, hdr = req(f"{PANEL}/onizle/{first}/")
check("onizleme index", code == 200 and "<" in body)
check("onizleme CSP sandbox", "sandbox" in (hdr.get("Content-Security-Policy")
                                            or ""))
code, _, _ = req(f"{PANEL}/onizle/{first}/../../config.json")
check("onizleme yol kacisi", code in (403, 404))
code, _, _ = req(PANEL + "/api/ara", headers={"Origin": "http://kotusite"})
check("kotu origin 403", code == 403)


def mcp(payload, token=True, origin=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + CFG["token"]
    if origin:
        h["Origin"] = origin
    return req(MCP, json.dumps(payload).encode(), h)


code, body, _ = mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                     "params": {"protocolVersion": "2024-11-05"}})
check("mcp initialize", code == 200
      and json.loads(body)["result"]["serverInfo"]["name"]
      == "voltran-web-mcp")
code, body, _ = mcp({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
check("mcp 8 arac", len(json.loads(body)["result"]["tools"]) == 8)
code, body, _ = mcp({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                     "params": {"name": "web_sablon_ara",
                                "arguments": {"sorgu": "emlak"}}})
check("mcp arama", code == 200
      and not json.loads(body)["result"]["isError"])
code, _, _ = mcp({"jsonrpc": "2.0", "id": 4, "method": "tools/list"},
                 token=False)
check("yetkisiz 401", code == 401)
code, _, _ = mcp({"jsonrpc": "2.0", "id": 5, "method": "tools/list"},
                 origin="http://kotusite")
check("mcp kotu origin 403", code == 403)
p = subprocess.run(["bash", str(ROOT / "scripts" / "mcp.sh")],
                   input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n',
                   capture_output=True, text=True, timeout=30)
check("stdio tools/list", len(json.loads(p.stdout)["result"]["tools"]) == 8)
print(f"{passed} canli test gecti")
