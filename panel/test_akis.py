#!/usr/bin/env python3
"""Panel akis testi: arayuzde SSE izleme kodu var mi, JS sozdizimi gecerli mi,
/api/chat-akis beyinden olay aktariyor mu (canli panel 3950, kucuk soru)."""
import json, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

s = Path(__file__).with_name("panel.py").read_text(encoding="utf-8")
for gerekli in ("/api/chat-akis", "gorevIzle", "EventSource", "akisCiz", "stopbtn", "chat-durdur"):
    assert gerekli in s, gerekli
js = "\n;\n".join(re.findall(r"<script>(.*?)</script>", s, flags=re.S))
if shutil.which("node"):
    p = subprocess.run(["node", "--check", "-"], input=js, text=True, capture_output=True)
    assert p.returncode == 0, p.stderr
    print("JS sozdizimi OK")

if "--canli" in sys.argv:
    P = "http://127.0.0.1:3950"
    req = urllib.request.Request(P + "/api/chat-baslat", method="POST",
        data=json.dumps({"message": "Gökyüzü neden mavi? 3 cümleyle, araç kullanmadan anlat.",
                         "provider": "nvidia", "mod": "onayli"}).encode(),
        headers={"Content-Type": "application/json"})
    oid = json.loads(urllib.request.urlopen(req, timeout=20).read())["oturum"]
    boylar, son = [], None
    with urllib.request.urlopen(P + "/api/chat-akis?oturum=" + oid, timeout=300) as r:
        assert r.headers.get("Content-Type", "").startswith("text/event-stream")
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data:"):
                continue
            d = json.loads(line[5:])
            a = d.get("akis") or ""
            if a and len(a) != son:
                boylar.append(len(a)); son = len(a)
            if d.get("bitti"):
                reply = (d.get("sonuc") or {}).get("reply", "")
                break
    assert len(boylar) >= 5, boylar
    assert boylar == sorted(boylar), "akan metin geriye gitti"
    assert reply.strip(), "bos cevap"
    print(f"canli panel akisi OK: {len(boylar)} artan parca, oturum {oid}")
print("OK panel akis testleri")
