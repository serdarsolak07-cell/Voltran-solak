import json, urllib.request, urllib.error
B = "http://127.0.0.1:3950"
def get(p):
    with urllib.request.urlopen(B + p, timeout=20) as r:
        return r.status, r.read().decode()
def post(p, b):
    req = urllib.request.Request(B + p, data=json.dumps(b).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")

s, h = get("/")
assert s == 200 and "Telefon Bağlantısı" in h and "p-telefon" in h, "telefon sekmesi yok"
assert "s-telefon_ip" in h and "s-telefon_port" in h, "IP/port alani yok"
assert "telefonBaglan('wifi')" in h and "telefonBaglan('kablo')" in h, "wifi/kablo dugmesi yok"
s, d = get("/api/telefon-durum"); t = json.loads(d)
assert s == 200 and set(t) >= {"bagli", "wifi_bagli", "kablo_bagli", "cihazlar", "kayitli", "mobil_modul"}, t
once = json.loads(get("/api/ayarlar")[1])
try:
    s, r = post("/api/ayarlar", {"telefon_baglanti_tipi": "kablo",
                                 "telefon_ip": "192.168.1.149", "telefon_port": 41235})
    assert r["ayarlar"]["telefon_baglanti_tipi"] == "kablo"
    assert r["ayarlar"]["telefon_ip"] == "192.168.1.149"
    assert r["ayarlar"]["telefon_port"] == 41235
    # kablolu kontrol: cihaz yoksa ok=False ama yapili cevap donmeli
    s, r = post("/api/telefon-baglan", {"tip": "kablo"})
    assert s == 200 and "ok" in r and "durum" in r, r
    # gecersiz IP reddedilmeli
    s, r = post("/api/telefon-baglan", {"tip": "wifi", "ip": "abc", "port": 1234})
    assert s == 400, (s, r)
    # portsuz wifi reddedilmeli
    s, r = post("/api/telefon-baglan", {"tip": "wifi", "ip": "192.168.1.250", "port": 0})
    assert s == 400, (s, r)
finally:
    post("/api/ayarlar", {"telefon_baglanti_tipi": once.get("telefon_baglanti_tipi", "wifi"),
                          "telefon_ip": once.get("telefon_ip", "192.168.1.149"),
                          "telefon_port": once.get("telefon_port", 0)})

# QR eslestirme: QR uretilmeli, durum bekliyor olmali, iptal calismali
assert "telefonQrBaslat" in h and "QR kodu ile" in h, "QR bolumu yok"
s, r = post("/api/telefon-qr-baslat", {})
assert s == 200 and r["ok"] and r["servis"].startswith("studio-"), r
assert "<svg" in r["qr_svg"], "QR svg yok"
s, d = get("/api/telefon-qr-durum"); q = json.loads(d)
assert q["durum"] == "bekliyor" and q["kalan_sn"] > 0, q
s, r = post("/api/telefon-qr-iptal", {})
assert r["ok"] and json.loads(get("/api/telefon-qr-durum")[1])["durum"] == "kapali"
print("telefon panel testi gecti; bagli=", t["bagli"], "wifi=", t["wifi_bagli"], "kablo=", t["kablo_bagli"])
