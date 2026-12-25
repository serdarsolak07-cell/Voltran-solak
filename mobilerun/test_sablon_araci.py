import json, subprocess, sys
from pathlib import Path
KOK = Path(__file__).resolve().parent.parent
def calistir(*a):
    return subprocess.run([sys.executable, str(KOK/"mobilerun/sablon_araci.py"), *a],
                          capture_output=True, text=True, timeout=30)
r = calistir("ornek-test"); assert r.returncode == 0, r.stdout + r.stderr
d = json.loads(r.stdout); assert d["sonuc"]["ad"] == "ornek-onar" and d["sonuc"]["skor"] >= 0.99, d
r = calistir("listele"); assert r.returncode == 0 and isinstance(json.loads(r.stdout), list)
r = calistir("kaydet", "yok.png", "x", "0", "0", "0", "10"); assert r.returncode == 2
print("OK sablon araci testleri")
