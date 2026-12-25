#!/usr/bin/env python3
"""kod-mcp canli test: panel + MCP HTTP + stdio (token config.json'dan okunur, yazdirilmaz)."""
import json, subprocess, sys, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
cfg = json.loads((ROOT / "config.json").read_text())
PANEL = f"http://127.0.0.1:{cfg['panel_port']}"
MCP = f"http://127.0.0.1:{cfg['mcp_port']}/mcp"

def get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

def post_mcp(msg, token=True, origin=None):
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = f"Bearer {cfg['token']}"
    if origin:
        h["Origin"] = origin
    req = urllib.request.Request(MCP, data=json.dumps(msg).encode(), headers=h)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {}

def main():
    s, b = get(PANEL + "/api/health"); assert s == 200 and json.loads(b)["ok"], b
    s, b = get(PANEL + "/"); assert s == 200 and "Kod MCP" in b
    s, b = get(PANEL + "/api/overview"); ov = json.loads(b); assert ov["parca_toplam"] > 0, ov
    s, b = get(PANEL + "/api/parca?q=lsp"); assert s == 200 and len(json.loads(b)) > 0
    s, _ = get(PANEL + "/api/health", {"Host": "kotusite.example"}); assert s == 403, s

    s, r = post_mcp({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert s == 200 and r["result"]["serverInfo"]["name"] == "voltran-kod-mcp", r
    s, r = post_mcp({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert len(r["result"]["tools"]) == 9
    s, r = post_mcp({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params":
                     {"name": "kod_ara", "arguments": {"desen": "handle_rpc", "yol": "Voltran/kod-mcp", "limit": 5}}})
    assert "kod_mcp.py" in r["result"]["content"][0]["text"], r
    s, r = post_mcp({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params":
                     {"name": "kod_yaz", "arguments": {"yol": "Voltran/kod-mcp/x.txt", "icerik": "x"}}})
    assert r["result"]["isError"], "onaysiz yazma engellenmeli"
    s, _ = post_mcp({"jsonrpc": "2.0", "id": 5, "method": "tools/list"}, token=False)
    assert s == 401, s
    s, _ = post_mcp({"jsonrpc": "2.0", "id": 6, "method": "tools/list"}, origin="http://kotusite.example")
    assert s == 403, s

    inp = "\n".join(json.dumps(m) for m in [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params":
         {"name": "kod_istatistik", "arguments": {}}}]) + "\n"
    out = subprocess.run([sys.executable, str(ROOT / "kod_mcp.py"), "stdio"],
                         input=inp, capture_output=True, text=True, timeout=60)
    lines = [json.loads(x) for x in out.stdout.splitlines() if x.strip()]
    assert lines[0]["result"]["serverInfo"]["name"] == "voltran-kod-mcp"
    assert json.loads(lines[1]["result"]["content"][0]["text"])["parca_toplam"] > 0
    print(f"canli_test: gecti (parca={ov['parca_toplam']})")

if __name__ == "__main__":
    main()
