#!/usr/bin/env python3
"""kod-mcp birim testleri (izole gecici kok, gercek dosyalara dokunmaz)."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kod_mcp import Kod, call_tool, handle_rpc

def main():
    with tempfile.TemporaryDirectory() as td:
        kok = Path(td) / "kok"; depo = Path(td) / "depo"
        (kok / "proje").mkdir(parents=True)
        (kok / "proje" / "a.py").write_text(
            "import os\n\nclass Foo:\n    def bar(self):\n        return 1\n\ndef baz():\n    pass\n")
        (kok / ".env").write_text("GIZLI=1\n")
        (depo / "sistem" / "code-review").mkdir(parents=True)
        (depo / "sistem" / "code-review" / "README.md").write_text("# Code review parcasi aciklama satiri\n")
        kod = Kod({"calisma_koku": str(kok), "depo": str(depo)})

        assert kod.parca_ara("review")[0]["name"] == "code-review"
        assert kod.listele("proje")["ogeler"][0]["ad"] == "a.py"
        assert "class Foo" in kod.oku("proje/a.py")["icerik"]
        assert kod.ara("def baz", "proje")["sonuclar"][0]["satir"] == 7
        an = kod.analiz("proje/a.py")
        assert {f["ad"] for f in an["fonksiyonlar"]} == {"bar", "baz"}
        assert an["siniflar"][0]["ad"] == "Foo" and "os" in an["ice_aktarimlar"]

        for fn in (lambda: kod.oku("../disari.txt"),
                   lambda: kod.oku(".env"),
                   lambda: kod.yaz("proje/b.py", "x=1\n"),          # onaysiz
                   lambda: kod.calistir("echo hi"),                   # onaysiz
                   lambda: kod.git("push")):                          # yazan git
            try:
                fn(); raise AssertionError("engellenmeliydi")
            except ValueError:
                pass

        r = kod.yaz("proje/a.py", "x = 2\n", onay=True)
        assert r["yedek"] and (kok / r["yedek"]).exists()
        assert kod.calistir("echo merhaba", onay=True)["stdout"].strip() == "merhaba"
        assert kod.calistir("exit 3", onay=True)["cikis_kodu"] == 3

        rpc = handle_rpc(kod, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert len(rpc["result"]["tools"]) == 9
        rpc = handle_rpc(kod, {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                               "params": {"name": "kod_istatistik", "arguments": {}}})
        assert json.loads(rpc["result"]["content"][0]["text"])["parca_toplam"] == 1
        rpc = handle_rpc(kod, {"jsonrpc": "2.0", "id": 3, "method": "bilinmeyen"})
        assert rpc["error"]["code"] == -32601
    print("test_kod_mcp: 8 test grubu gecti")

if __name__ == "__main__":
    main()
