#!/usr/bin/env python3
"""Voltran Bakim MCP: sistem sagligi, etkinlik akisi, rutinler, baglayicilar.
127.0.0.1:3941 panel+MCP. Stdlib only."""
import json, os, socket, subprocess, sys, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
BASE = Path(__file__).resolve().parent; VOLTRAN = BASE.parent
sys.path.insert(0, str(VOLTRAN))
from ortak import etkinlik, rutinler, baglayicilar
from ortak.sablon_tanima import sablon_bul, sablon_listele
PORT = int(os.environ.get("VOLTRAN_BAKIM_PORT", "3941"))
MODULLER = [("skill-mcp",3921),("plugin-mcp",3923),("tools-mcp",3926),("kod-mcp",3928),
 ("gozcu-mcp",3930),("web-mcp",3932),("model-mcp",3934),("beyin-mcp",3936),
 ("arama-mcp",3938),("talimat-mcp",3939),("mobilerun",3940),("bakim-mcp",3941),("tarayici-mcp",3942),("devtools-mcp",3943),("headroom-mcp",3944),("parcalayici-mcp",3945),("film-mcp",3946),("panel",3950)]
def _port_acik(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1): return True
    except OSError: return False
def _gpu():
    try:
        out = subprocess.run(["nvidia-smi","--query-gpu=name,memory.used,memory.total,utilization.gpu",
                              "--format=csv,noheader"], capture_output=True, text=True, timeout=5)
        return out.stdout.strip() or "bilinmiyor"
    except Exception: return "bilinmiyor"
def _log_son(modul, adet=5):
    for yol in sorted((VOLTRAN/modul).rglob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)[:1]:
        try: return yol.read_text(encoding="utf-8", errors="ignore").splitlines()[-adet:]
        except OSError: return []
    return []
def saglik():
    moduller = []
    for ad, port in MODULLER:
        acik = _port_acik(port)
        moduller.append({"id": ad, "port": port, "acik": acik,
                         "son_log": _log_son(ad if ad != "panel" else "panel", 3)})
    yedekler = sorted((VOLTRAN/"ortak-hafiza").rglob("hafiza-*.db"),
                      key=lambda p: p.stat().st_mtime, reverse=True)[:1]
    gorevler = {}
    try:
        for f in (VOLTRAN/"beyin-mcp/durum/gorevler").glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            gorevler[d.get("durum","?")] = gorevler.get(d.get("durum","?"), 0) + 1
    except Exception: pass
    return {"moduller": moduller, "acik_sayisi": sum(1 for m in moduller if m["acik"]),
            "toplam": len(moduller), "gpu": _gpu(), "gorev_durumlari": gorevler,
            "son_yedek": str(yedekler[0]) if yedekler else None,
            "baglayicilar": baglayicilar.durum(), "sablonlar": sablon_listele(),
            "rutinler": rutinler.listele(), "zaman": time.time()}
TOOLS = {
 "sistem_sagligi": (lambda a: saglik(), "Tum modullerin durumu, GPU, yedek, gorev sayilari"),
 "etkinlikler": (lambda a: {"etkinlikler": etkinlik.oku(a.get("limit", 50))}, "Canli arka plan etkinlik akisi"),
 "rutin_listele": (lambda a: {"rutinler": rutinler.listele()}, "Zamanli rutinleri listele"),
 "rutin_ekle": (lambda a: rutinler.ekle(a["ad"], a["gorev"], a.get("aralik_dakika"), a.get("saat")), "Rutin ekle"),
 "rutin_sil": (lambda a: {"ok": rutinler.sil(a["id"])}, "Rutin sil"),
 "baglayici_durum": (lambda a: baglayicilar.durum(), "Gmail/Takvim/Drive/Telegram baglanti durumu"),
 "gmail_ara": (lambda a: baglayicilar.gmail_ara(a.get("sorgu",""), a.get("adet",10)), "Gmail salt-okunur arama"),
 "takvim_yaklasan": (lambda a: baglayicilar.takvim_yaklasan(a.get("adet",10)), "Yaklasan takvim etkinlikleri"),
 "drive_ara": (lambda a: baglayicilar.drive_ara(a.get("sorgu",""), a.get("adet",10)), "Drive dosya arama"),
 "taslak_hazirla": (lambda a: baglayicilar.taslak_hazirla(a.get("kime",""), a.get("konu",""), a.get("govde","")), "E-posta taslagi (gondermez)"),
 "sablon_listele": (lambda a: {"sablonlar": sablon_listele()}, "Kayitli buton sablonlari"),
 "sablon_bul": (lambda a: {"sonuc": sablon_bul(a["ekran_yolu"], a.get("ad"), float(a.get("esik",0.85)))}, "Ekranda sablon ara (hizli, yerel)"),
}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, kod, veri):
        govde = veri if isinstance(veri, bytes) else json.dumps(veri, ensure_ascii=False).encode()
        tip = "text/html; charset=utf-8" if isinstance(veri, bytes) else "application/json"
        self.send_response(kod); self.send_header("Content-Type", tip)
        self.send_header("Content-Length", str(len(govde))); self.end_headers(); self.wfile.write(govde)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/health", "/saglik"): self._send(200, {"ok": True, "modul": "bakim-mcp", "port": PORT})
        elif p == "/api/saglik": self._send(200, saglik())
        elif p == "/api/etkinlik": self._send(200, {"etkinlikler": etkinlik.oku(100)})
        elif p == "/":
            s = saglik(); satir = "".join(
                f"<li>{'🟢' if m['acik'] else '🔴'} {m['id']} :{m['port']}</li>" for m in s["moduller"])
            self._send(200, f"<html><meta charset=utf-8><title>Voltran Bakim</title><body style='font-family:sans-serif;background:#111;color:#eee'><h1>Sistem Sagligi &amp; Bakim</h1><p>{s['acik_sayisi']}/{s['toplam']} acik · GPU: {s['gpu']}</p><ul>{satir}</ul></body></html>".encode())
        else: self._send(404, {"hata": "yok"})
    def do_POST(self):
        uzunluk = int(self.headers.get("Content-Length") or 0)
        try: govde = json.loads(self.rfile.read(uzunluk) or b"{}")
        except Exception: govde = {}
        p = self.path.split("?")[0]
        if p == "/mcp":
            yontem = govde.get("method"); rid = govde.get("id")
            if yontem == "initialize":
                sonuc = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                         "serverInfo": {"name": "voltran-bakim", "version": "1.0"}}
            elif yontem == "tools/list":
                sonuc = {"tools": [{"name": n, "description": d, "inputSchema": {"type": "object"}}
                                   for n, (_, d) in TOOLS.items()]}
            elif yontem == "tools/call":
                prm = govde.get("params") or {}; ad = prm.get("name")
                if ad not in TOOLS: sonuc = {"content": [{"type": "text", "text": "bilinmeyen arac"}], "isError": True}
                else:
                    try: cikti = TOOLS[ad][0](prm.get("arguments") or {})
                    except Exception as e: cikti = {"hata": str(e)}
                    sonuc = {"content": [{"type": "text", "text": json.dumps(cikti, ensure_ascii=False)}]}
            else: sonuc = {}
            self._send(200, {"jsonrpc": "2.0", "id": rid, "result": sonuc}); return
        if p == "/api/etkinlik":
            self._send(200, etkinlik.yaz(govde.get("kaynak","?"), govde.get("olay","?"), govde.get("detay",""))); return
        self._send(404, {"hata": "yok"})
def rutin_dongusu():
    import threading
    def calis():
        while True:
            time.sleep(60)
            for r in rutinler.vadesi_gelenler():
                etkinlik.yaz("rutin", "vadesi_geldi", f"{r['ad']}: {r['gorev']}")
                rutinler.calisti_isaretle(r["id"])
    threading.Thread(target=calis, daemon=True).start()
if __name__ == "__main__":
    if "--stdio" in sys.argv:
        for satir in sys.stdin:
            try: istek = json.loads(satir)
            except Exception: continue
            yontem, rid = istek.get("method"), istek.get("id")
            if yontem == "initialize":
                sonuc = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                         "serverInfo": {"name": "voltran-bakim", "version": "1.0"}}
            elif yontem == "tools/list":
                sonuc = {"tools": [{"name": n, "description": d, "inputSchema": {"type": "object"}}
                                   for n, (_, d) in TOOLS.items()]}
            elif yontem == "tools/call":
                prm = istek.get("params") or {}; ad = prm.get("name")
                try: cikti = TOOLS[ad][0](prm.get("arguments") or {}) if ad in TOOLS else {"hata": "bilinmeyen arac"}
                except Exception as e: cikti = {"hata": str(e)}
                sonuc = {"content": [{"type": "text", "text": json.dumps(cikti, ensure_ascii=False)}]}
            else: continue
            print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": sonuc}, ensure_ascii=False), flush=True)
    else:
        rutin_dongusu()
        etkinlik.yaz("bakim-mcp", "basladi", f"port {PORT}")
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
