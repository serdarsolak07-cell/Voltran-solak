#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SpecKit Talimat Üretici — MCP sunucusu (saf Python, bağımlılıksız).
Proje fikrini şartname (spec), netleştirme soruları, plan, görev listesi ve
ajana verilecek tek parça talimata çevirir. Dosyalar specs/<slug>/ altına yazılır.
Çalıştırma: python3 mcp_sunucu.py [--port 3939] [--stdio]
Panel: http://127.0.0.1:3939/   MCP: http://127.0.0.1:3939/mcp
"""
import json, os, re, sys, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KOK = Path(__file__).resolve().parent
SPECS = KOK / "specs"
PORT = 3939

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
def slugla(s):
    s = (s or "proje").translate(TR).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return (s[:60] or "proje")

def simdi():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def anayasa():
    p = KOK / ".specify" / "memory" / "constitution.md"
    try:
        return p.read_text(encoding="utf-8").strip()
    except Exception:
        return "Kişisel kullanım; Türkçe arayüz; test geçmeden iş bitmiş sayılmaz."

def bos_port_oner():
    """Port envanterine + canlı duruma bakıp boş port önerir (3939 hariç aralık)."""
    dolu = set()
    try:
        import subprocess
        out = subprocess.run(["ss", "-tln"], capture_output=True, text=True, timeout=5).stdout
        dolu = {int(x) for x in re.findall(r":(\d+)\s", out)}
    except Exception:
        pass
    for p in range(8800, 8999):
        if p not in dolu and p != PORT:
            return p
    return None

def spec_uret(baslik, fikir, kisitlar=""):
    return f"""# Şartname: {baslik}

- Tarih: {simdi()}
- Durum: Taslak (netleştirme sonrası kesinleşir)

## 1. Amaç
{fikir.strip()}

## 2. Kullanıcı ve kullanım
- Kişisel kullanım (anayasa ilkesi I). Tek kullanıcı: sahibi.
- Arayüz dili Türkçe (anayasa ilkesi II); kod adları/günlükler İngilizce olabilir.

## 3. Kapsam içi
- Yukarıdaki amacın çalışan en küçük hâli (MVP) önce yapılır, test edilir.
- Panel/servis localhost'a bağlanır; dışa açılacaksa ayrıca karar verilir.
- Port seçilmeden önce masaüstü `port-envanteri` klasöründeki güncel envantere bakılır,
  boş port seçilir, servis cevap verince adres verilir.

## 4. Kapsam dışı
- Satış / çok kullanıcılı barındırma yok.
- İstenmeyen özellik eklenmez; fikirde yoksa sorulur.

## 5. Kısıtlar
{kisitlar.strip() or '- Belirtilmedi; netleştirme sorularıyla kesinleşecek.'}
- Anahtar/şifre koda ve sohbete yazılmaz; `.env` içinde, izinleri kilitli tutulur.
- Model/API seçimi sahibinindir; talimat tek modele zorlamaz.

## 6. Başarı ölçütü
- [ ] Servis/panel açılıyor ve cevap veriyor (HTTP 200).
- [ ] Ana akış uçtan uca test edildi, sonucu raporlandı.
- [ ] Test geçmeden "bitti" denmez (anayasa ilkesi III).
- [ ] notlar.md içinde adres, port, başlatma komutu yazılı.
"""

def clarify_uret(baslik, fikir):
    sorular = [
        "Bu sistem tam olarak kimin için: sadece sen mi, başkası da kullanacak mı?",
        "Telefonundan da erişecek misin, yoksa sadece bu bilgisayarda mı çalışsın?",
        "Veri nerede saklansın: dosyada mı, SQLite mı, hiç saklanmasın mı?",
        "Model gerekiyorsa yerel mi (Unsloth/Ollama) bulut mu; hangisini sen seçeceksin?",
        "İlk sürümde olmazsa olmaz tek özellik hangisi; gerisi sonra olabilir mi?",
        "Panel mi olsun, komut satırı mı, ikisi de mi?",
        "Otomatik başlasın mı (bilgisayar açılınca), elle mi açılsın?",
        "Başarı ne demek: hangi ekran/çıktıyı görünce 'olmuş' diyeceksin?",
    ]
    govde = "\n".join(f"{i+1}. {s}" for i, s in enumerate(sorular))
    return f"""# Netleştirme Soruları: {baslik}

Fikir: {fikir.strip()}

Kod yazılmadan önce şu sorular cevaplanır; cevaplar spec.md'ye işlenir:

{govde}

Not: Cevapsız soru kalırsa ajan tahmin yürütmez, sorar.
"""

def plan_uret(baslik, fikir):
    port = bos_port_oner()
    port_satir = f"Önerilen boş port (canlı kontrol): {port}" if port else "Port: envantere bakıp boş port seç."
    return f"""# Plan: {baslik}

## Yaklaşım
1. Önce şartname (spec.md) + netleştirme cevapları kesinleşir.
2. En küçük çalışan çekirdek yapılır, test edilir; sonra genişletilir.
3. Mevcut sistemlere dokunulmaz; yeni proje kendi klasöründe yaşar.

## Teknik kararlar
- Klasör: /media/s/PROJELER/<proje-adi> (masaüstü şişirilmez)
- {port_satir}; servis 127.0.0.1'e bağlanır, test edilmeden adres verilmez.
- Bağımlılık az tutulur; sanal ortam gerekirse requirements.txt + otomatik kurulum yazılır.
- Anahtarlar .env içinde (600), koda gömülmez.

## Riskler
- Bağlam taşması: büyük sistem istemi + küçük model = kilitlenme. Görevler küçük parçalara bölünür.
- Port çakışması: envanter kontrolü zorunlu.
- Yarım bırakma: her aşama test + notlar.md ile kapatılır.
"""

def tasks_uret(baslik):
    return f"""# Görevler: {baslik}

- [ ] T1 Netleştirme sorularını cevapla, spec.md'yi kesinleştir
- [ ] T2 Klasörü aç, port envanterinden boş port seç, notlar.md'ye yaz
- [ ] T3 En küçük çalışan çekirdeği yaz (panel/servis ayağa kalksın)
- [ ] T4 Ana akışı uçtan uca test et, sonucu notlar.md'ye işle
- [ ] T5 Türkçe arayüz/metin kontrolü yap
- [ ] T6 Başlatma scripti (.sh) + gerekiyorsa otomatik başlatma ekle
- [ ] T7 Son kontrol: adres cevap veriyor mu, testler geçiyor mu, rapor ver
"""

def talimat_uret(baslik, fikir, kisitlar=""):
    port = bos_port_oner()
    return f"""# Talimat: {baslik}

Sen bu bilgisayarda çalışan ajansın. Aşağıdaki işi aynen yap; esneklik bırakma,
belirsizlikte tahmin yürütme, sor.

## Yapılacak iş
{fikir.strip()}

## Kurallar (anayasa)
- Kişisel kullanım; Türkçe arayüz; test geçmeden iş bitmiş sayılmaz.
- Klasör: /media/s/PROJELER altında yeni klasör aç; masaüstüne proje koyma.
- Port: önce masaüstü port-envanteri güncel dosyasına bak, boş port seç
  (şu an önerilen boş port: {port if port else 'envanterden seç'}).
  Servis cevap vermeden adres verme; seçtiğin portu notlar.md'ye yaz.
- Anahtar/şifre koda, sohbete, pakete yazma; .env içinde kilitli tut.
- Model/API seçimini sahibe bırak; tek modele zorlama.
- İstenmeyen şeyi silme/değiştirme; mevcut sistemleri bozma.
{('- Ek kısıt: ' + kisitlar.strip()) if kisitlar.strip() else ''}

## Sıra
1. Netleştirme sorularını (clarify.md) sor, cevapları spec.md'ye işle.
2. Planı (plan.md) uygula; görevleri (tasks.md) sırayla, tek tek kapat.
3. Her görevde test et; sonucu notlar.md'ye yaz.

## Başarı kontrolü
- Servis/panel açılıyor, HTTP 200 veriyor.
- Ana akış test edildi, sonucu raporda.
- notlar.md: adres, port, başlatma komutu, test sonucu yazılı.
"""

def kaydet(baslik, dosyalar):
    d = SPECS / slugla(baslik)
    d.mkdir(parents=True, exist_ok=True)
    for ad, icerik in dosyalar.items():
        (d / ad).write_text(icerik, encoding="utf-8")
    return d

# --- MCP araçları ---
ARACLAR = [
    {"name": "specify", "description": "Proje fikrinden şartname (spec.md) üretir ve specs/ altına kaydeder.",
     "inputSchema": {"type": "object", "properties": {
        "baslik": {"type": "string"}, "fikir": {"type": "string"}, "kisitlar": {"type": "string"}},
        "required": ["baslik", "fikir"]}},
    {"name": "clarify", "description": "Kod öncesi sorulacak netleştirme sorularını üretir (clarify.md).",
     "inputSchema": {"type": "object", "properties": {
        "baslik": {"type": "string"}, "fikir": {"type": "string"}}, "required": ["baslik", "fikir"]}},
    {"name": "plan", "description": "Teknik plan üretir (plan.md); boş port önerisi içerir.",
     "inputSchema": {"type": "object", "properties": {
        "baslik": {"type": "string"}, "fikir": {"type": "string"}}, "required": ["baslik", "fikir"]}},
    {"name": "tasks", "description": "Görev listesi üretir (tasks.md).",
     "inputSchema": {"type": "object", "properties": {
        "baslik": {"type": "string"}}, "required": ["baslik"]}},
    {"name": "talimat_uret", "description": "Hepsini birden üretir: spec+clarify+plan+tasks+ajana verilecek tek parça talimat.md.",
     "inputSchema": {"type": "object", "properties": {
        "baslik": {"type": "string"}, "fikir": {"type": "string"}, "kisitlar": {"type": "string"}},
        "required": ["baslik", "fikir"]}},
    {"name": "proje_listele", "description": "Üretilmiş şartname projelerini listeler.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "bos_port", "description": "Canlı duruma bakıp boş bir port önerir.",
     "inputSchema": {"type": "object", "properties": {}}},
]

def arac_calistir(ad, a):
    a = a or {}
    baslik = a.get("baslik", "proje"); fikir = a.get("fikir", ""); kisitlar = a.get("kisitlar", "")
    if ad == "specify":
        d = kaydet(baslik, {"spec.md": spec_uret(baslik, fikir, kisitlar)})
        return f"Şartname yazıldı: {d}/spec.md\n\n" + spec_uret(baslik, fikir, kisitlar)
    if ad == "clarify":
        d = kaydet(baslik, {"clarify.md": clarify_uret(baslik, fikir)})
        return f"Sorular yazıldı: {d}/clarify.md\n\n" + clarify_uret(baslik, fikir)
    if ad == "plan":
        d = kaydet(baslik, {"plan.md": plan_uret(baslik, fikir)})
        return f"Plan yazıldı: {d}/plan.md\n\n" + plan_uret(baslik, fikir)
    if ad == "tasks":
        d = kaydet(baslik, {"tasks.md": tasks_uret(baslik)})
        return f"Görevler yazıldı: {d}/tasks.md\n\n" + tasks_uret(baslik)
    if ad == "talimat_uret":
        dosyalar = {"spec.md": spec_uret(baslik, fikir, kisitlar),
                    "clarify.md": clarify_uret(baslik, fikir),
                    "plan.md": plan_uret(baslik, fikir),
                    "tasks.md": tasks_uret(baslik),
                    "talimat.md": talimat_uret(baslik, fikir, kisitlar)}
        d = kaydet(baslik, dosyalar)
        return (f"Üretildi: {d} (spec.md, clarify.md, plan.md, tasks.md, talimat.md)\n\n"
                + dosyalar["talimat.md"])
    if ad == "proje_listele":
        if not SPECS.exists(): return "Henüz üretilmiş proje yok."
        satirlar = [f"- {p.name}: {', '.join(sorted(f.name for f in p.iterdir()))}"
                    for p in sorted(SPECS.iterdir()) if p.is_dir()]
        return "\n".join(satirlar) or "Henüz üretilmiş proje yok."
    if ad == "bos_port":
        p = bos_port_oner()
        return f"Önerilen boş port: {p}" if p else "Uygun boş port bulunamadı."
    raise ValueError(f"Bilinmeyen araç: {ad}")

def rpc_iste(req):
    yontem = req.get("method", ""); rid = req.get("id")
    if yontem == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "speckit-talimat", "version": "1.0.0"}}}
    if yontem in ("notifications/initialized", "ping"):
        return {"jsonrpc": "2.0", "id": rid, "result": {}} if rid is not None else None
    if yontem == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": ARACLAR}}
    if yontem == "tools/call":
        p = req.get("params", {})
        try:
            metin = arac_calistir(p.get("name", ""), p.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": metin}], "isError": False}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": f"Hata: {e}"}], "isError": True}}
    return {"jsonrpc": "2.0", "id": rid,
            "error": {"code": -32601, "message": f"Bilinmeyen yöntem: {yontem}"}}

PANEL = """<!doctype html><html lang="tr"><head><meta charset="utf-8">
<title>SpecKit Talimat Üretici</title>
<style>body{font-family:sans-serif;max-width:820px;margin:2em auto;padding:0 1em;background:#111;color:#eee}
input,textarea{width:100%;padding:.6em;margin:.3em 0 1em;background:#222;color:#eee;border:1px solid #444;border-radius:6px}
button{padding:.7em 1.4em;background:#2563eb;color:#fff;border:0;border-radius:6px;cursor:pointer}
pre{white-space:pre-wrap;background:#1a1a1a;padding:1em;border-radius:6px}</style></head><body>
<h1>SpecKit Talimat Üretici</h1>
<p>Proje fikrini yaz; şartname, sorular, plan, görevler ve ajana verilecek talimat üretilsin.</p>
<label>Başlık</label><input id="b" placeholder="örn. Ev kamera paneli">
<label>Fikir</label><textarea id="f" rows="5" placeholder="Ne yapmak istiyorsun?"></textarea>
<label>Kısıtlar (isteğe bağlı)</label><textarea id="k" rows="2"></textarea>
<button onclick="uret()">Talimat Üret</button>
<pre id="s"></pre>
<script>
async function uret(){
 const r=await fetch('/mcp',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'talimat_uret',
  arguments:{baslik:document.getElementById('b').value,fikir:document.getElementById('f').value,
  kisitlar:document.getElementById('k').value}}})});
 const j=await r.json();
 document.getElementById('s').textContent=j.result.content[0].text;
}
</script></body></html>"""

class Isleyici(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _gonder(self, kod, govde, tip="application/json; charset=utf-8"):
        b = govde.encode("utf-8") if isinstance(govde, str) else govde
        self.send_response(kod); self.send_header("Content-Type", tip)
        self.send_header("Content-Length", str(len(b))); self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path in ("/", "/panel"):
            self._gonder(200, PANEL, "text/html; charset=utf-8")
        elif self.path in ("/saglik", "/health", "/api/health"):
            self._gonder(200, json.dumps({"ok": True, "servis": "speckit-talimat", "port": PORT}, ensure_ascii=False))
        else:
            self._gonder(404, json.dumps({"hata": "bulunamadı"}, ensure_ascii=False))
    def do_POST(self):
        if self.path != "/mcp":
            self._gonder(404, json.dumps({"hata": "bulunamadı"}, ensure_ascii=False)); return
        try:
            uzunluk = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(uzunluk) or b"{}")
            cevap = rpc_iste(req)
            if cevap is None:
                self._gonder(202, ""); return
            self._gonder(200, json.dumps(cevap, ensure_ascii=False))
        except Exception as e:
            self._gonder(400, json.dumps({"hata": str(e)}, ensure_ascii=False))

def stdio():
    for satir in sys.stdin:
        satir = satir.strip()
        if not satir: continue
        cevap = rpc_iste(json.loads(satir))
        if cevap is not None:
            print(json.dumps(cevap, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    if "--stdio" in sys.argv:
        stdio()
    else:
        if "--port" in sys.argv:
            PORT = int(sys.argv[sys.argv.index("--port") + 1])
        print(f"SpecKit Talimat Üretici: http://127.0.0.1:{PORT}/  MCP: http://127.0.0.1:{PORT}/mcp", flush=True)
        ThreadingHTTPServer(("127.0.0.1", PORT), Isleyici).serve_forever()
