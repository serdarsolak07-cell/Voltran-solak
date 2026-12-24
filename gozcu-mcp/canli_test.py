#!/usr/bin/env python3
"""gozcu-mcp canli test: panel + MCP HTTP + guvenlik kapilari."""
import json
import urllib.error
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent
CFG = json.loads((KOK / "config.json").read_text(encoding="utf-8"))
PANEL = "http://127.0.0.1:%d" % CFG["panel_port"]
MCP = "http://127.0.0.1:%d/mcp" % CFG["mcp_port"]


def istek(url, govde=None, baslik=None):
    veri = json.dumps(govde).encode() if govde is not None else None
    r = urllib.request.Request(url, data=veri, headers=baslik or {})
    try:
        with urllib.request.urlopen(r, timeout=10) as cevap:
            return cevap.status, cevap.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def rpc(metot, params=None, token=True):
    baslik = {"Content-Type": "application/json"}
    if token:
        baslik["Authorization"] = "Bearer " + CFG["token"]
    kod, metin = istek(MCP, {"jsonrpc": "2.0", "id": 1, "method": metot,
                              "params": params or {}}, baslik)
    return kod, json.loads(metin) if metin else {}


def main():
    kod, _ = istek(PANEL + "/api/health")
    assert kod == 200, kod
    kod, metin = istek(PANEL + "/")
    assert kod == 200 and "Gözcü" in metin
    kod, metin = istek(PANEL + "/api/overview")
    assert kod == 200 and json.loads(metin)["ok"]

    kod, cevap = rpc("initialize", {"protocolVersion": "2024-11-05"})
    assert kod == 200 and cevap["result"]["serverInfo"]["name"] == "voltran-gozcu"
    kod, cevap = rpc("tools/list")
    assert len(cevap["result"]["tools"]) == 8
    kod, cevap = rpc("tools/call", {"name": "gozcu_incele",
                                    "arguments": {"yol": "Voltran/gozcu-mcp/README.md"}})
    sonuc = json.loads(cevap["result"]["content"][0]["text"])
    assert sonuc["taranan_dosya"] == 1, sonuc
    kod, cevap = rpc("tools/call", {"name": "gozcu_test",
                                    "arguments": {"komut": "pytest"}})
    assert cevap["result"]["isError"] is True  # onaysiz test reddi

    # onay akisi: iste (MCP) -> reddet (panel) -> gecerli degil
    kod, cevap = rpc("tools/call", {"name": "gozcu_onay_iste", "arguments": {
        "eylem": "canli test onayi", "detay": "test kaydi", "risk": "dusuk"}})
    onay = json.loads(cevap["result"]["content"][0]["text"])
    kod, _ = istek(PANEL + "/api/onay/%s/karar" % onay["id"], {"karar": "reddedildi"},
                   {"Content-Type": "application/json", "Origin": PANEL})
    assert kod == 200, kod
    kod, cevap = rpc("tools/call", {"name": "gozcu_onay_durum",
                                    "arguments": {"onay_id": onay["id"]}})
    assert json.loads(cevap["result"]["content"][0]["text"])["gecerli"] is False

    kod, _ = rpc("tools/list", token=False)
    assert kod == 401, kod
    kod, _ = istek(PANEL + "/api/temizle", {}, {"Origin": "http://kotu.example"})
    assert kod == 403, kod
    kod, _ = istek(PANEL + "/api/health", baslik={"Host": "kotu.example"})
    assert kod == 403, kod
    print("canli_test: panel/MCP/onay/guvenlik gecti")


if __name__ == "__main__":
    main()
