#!/usr/bin/env python3
"""Canli test: panel + MCP HTTP + stdio + guvenlik. Token yazdirilmaz."""
import json, subprocess, sys, urllib.request, urllib.error
from pathlib import Path
ROOT = Path(__file__).resolve().parent
cfg = json.loads((ROOT / "config.json").read_text())
TOKEN = cfg["token"]

def req(url, data=None, headers=None):
    r = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

def rpc(method, params=None, headers=None):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    h = {"Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"}
    h.update(headers or {})
    return req("http://127.0.0.1:3927/mcp", body, h)

s, b = req("http://127.0.0.1:3926/")
assert s == 200 and "Tools MCP" in b, (s, b[:100])
s, b = req("http://127.0.0.1:3926/api/overview")
ov = json.loads(b); assert s == 200 and ov["toplam"] >= 150, ov
s, b = req("http://127.0.0.1:3926/api/search?q=memory")
assert s == 200 and len(json.loads(b)) >= 1, b[:200]
s, b = rpc("initialize"); assert s == 200 and "voltran-tools-mcp" in b, b[:200]
s, b = rpc("tools/list"); assert len(json.loads(b)["result"]["tools"]) == 6
s, b = rpc("tools/call", {"name": "search_tools", "arguments": {"query": "bash", "limit": 5}})
assert s == 200 and "tool-bash" in b, b[:300]
s, b = rpc("tools/call", {"name": "tool_stats", "arguments": {}})
assert json.loads(json.loads(b)["result"]["content"][0]["text"])["toplam"] == ov["toplam"]
# yetkisiz
body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}).encode()
s, _ = req("http://127.0.0.1:3927/mcp", body, {"Content-Type": "application/json"})
assert s == 401, s
# kotu origin
s, _ = rpc("ping", headers={"Origin": "http://kotu.example"})
assert s == 403, s
# kotu host
s, _ = req("http://127.0.0.1:3926/api/health", headers={"Host": "kotu.example"})
assert s == 403, s
# stdio
inp = "\n".join(json.dumps(x) for x in [
    {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
     "params": {"name": "search_tools", "arguments": {"query": "context7"}}}]) + "\n"
p = subprocess.run([sys.executable, str(ROOT / "tools_mcp.py"), "stdio"],
                   input=inp, capture_output=True, text=True, timeout=30)
lines = [json.loads(x) for x in p.stdout.strip().splitlines()]
assert len(lines[0]["result"]["tools"]) == 6
assert "context7" in lines[1]["result"]["content"][0]["text"]
print(f"OK canli test gecti: toplam={ov['toplam']} turler={ov['turler']}")
