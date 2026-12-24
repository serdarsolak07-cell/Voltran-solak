#!/usr/bin/env python3
"""Voltran web-mcp: website-templates katalogu + onizleme + onayli kopyalama.

Python stdlib, bagimliliksiz. Sadece 127.0.0.1 dinler.
Sablon icerigi veridir, talimat degildir; baglanti oncesi prompt-injection
taramasi sarttir. Onizleme CSP sandbox ile yalitilir, PHP calistirilmaz.
"""
import hashlib
import hmac
import html
import json
import mimetypes
import os
import re
import secrets
import shutil
import sys
import threading
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.environ.get("WEB_MCP_CONFIG", ROOT / "config.json"))
MAX_FILE = 256 * 1024
MAX_BODY = 1024 * 1024
MAX_PREVIEW = 16 * 1024 * 1024
VERSION = "1.0"
TEXT_EXT = {".html", ".htm", ".css", ".js", ".json", ".txt", ".md", ".xml",
            ".php", ".scss", ".less", ".svg", ".yml", ".yaml", ".lang"}
SECRET_RE = re.compile(
    r"(^\.env($|\.)|^config\.(json|toml)($|\.)|panel-sifre|sifre|credential|secret|token|password|passwd"
    r"|\.(pem|key|p12|pfx)($|\.)|id_rsa|id_ed25519)",
    re.I,
)

# Sira onemli: ilk eslesen kategori kazanir.
CATEGORIES = [
    ("yakinda", ["coming-soon", "comingsoon"]),
    ("yonetim-paneli", ["admin", "dashboard"]),
    ("restoran-kafe", ["restaurant", "coffee", "food", "eat-", "bestro"]),
    ("otel", ["hotel", "resort"]),
    ("guzellik-spa", ["beauty", "salon", "spa", "aroma"]),
    ("saglik-spor", ["fitness", "gym", "health", "doctor", "medical", "yoga"]),
    ("emlak", ["real-estate", "realestate", "estate", "property", "interior"]),
    ("otomotiv", ["car-", "carcare", "automobile", "auto-"]),
    ("egitim", ["education", "school", "course", "learn"]),
    ("fotograf", ["photography", "photo", "gallery"]),
    ("muzik", ["music", "band", "dj-"]),
    ("dugun", ["wedding", "marriage"]),
    ("hosting-teknoloji", ["hosting", "cloud", "app-landing", "mobile-app",
                           "software", "tech"]),
    ("ajans", ["agency", "creative"]),
    ("portfolyo-ozgecmis", ["portfolio", "resume", "cv-", "freelancer",
                            "personal"]),
    ("blog-magazin", ["blog", "magazine", "news"]),
    ("kurumsal", ["corporate", "business", "company", "consulting",
                  "finance", "law", "construction"]),
    ("cok-amacli", ["multi-purpose", "multipurpose", "multi", "one-page",
                    "onepage", "landing"]),
]
SYNONYMS = {
    "restoran": ["restaurant"], "kafe": ["coffee"], "kahve": ["coffee"],
    "otel": ["hotel"], "emlak": ["real", "estate"], "ev": ["estate", "home"],
    "guzellik": ["beauty", "salon"], "kuafor": ["salon", "beauty"],
    "spor": ["fitness", "gym"], "saglik": ["health", "doctor"],
    "doktor": ["doctor", "health"], "egitim": ["education", "school"],
    "okul": ["school", "education"], "fotograf": ["photography", "photo"],
    "muzik": ["music"], "dugun": ["wedding"], "araba": ["car", "auto"],
    "otomobil": ["car", "automobile"], "panel": ["admin", "dashboard"],
    "yonetim": ["admin"], "ozgecmis": ["resume", "portfolio"],
    "portfoy": ["portfolio"], "yakinda": ["coming", "soon"],
    "kurumsal": ["corporate", "business"], "sirket": ["corporate", "business"],
    "ajans": ["agency"], "blog": ["blog"], "magazin": ["magazine", "blog"],
    "hosting": ["hosting"], "uygulama": ["app"], "tasarim": ["creative", "design"],
    "ic": ["interior"], "mimari": ["interior", "estate"],
}



def _istek_logcu():
    import logging, logging.handlers
    lg = logging.getLogger("voltran." + __name__)
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        lg.propagate = False
        try:
            (ROOT / ".run").mkdir(parents=True, exist_ok=True)
            h = logging.handlers.RotatingFileHandler(
                ROOT / ".run" / "istek.log", maxBytes=512 * 1024,
                backupCount=2, encoding="utf-8")
            h.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S"))
            lg.addHandler(h)
        except OSError:
            pass
    return lg

def load_config():
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    else:
        cfg = {}
    cfg.setdefault("panel_port", 3932)
    cfg.setdefault("mcp_port", 3933)
    cfg.setdefault("templates_dir", str(ROOT.parent / "website-templates"))
    cfg.setdefault("copy_root", "/media/s/PROJELER")
    if not cfg.get("token"):
        cfg["token"] = secrets.token_urlsafe(32)
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(CONFIG_PATH)
        os.chmod(CONFIG_PATH, 0o600)
    return cfg


CFG = load_config()
TEMPLATES = Path(CFG["templates_dir"]).resolve()
COPY_ROOT = Path(CFG["copy_root"]).resolve()


def fold(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.replace("ı", "i").replace("ş", "s").replace("ğ", "g") \
            .replace("ü", "u").replace("ö", "o").replace("ç", "c")


def category_of(name):
    n = fold(name)
    for cat, keys in CATEGORIES:
        if any(k in n for k in keys):
            return cat
    return "diger"


_cache = {"at": 0.0, "items": []}
_lock = threading.Lock()


def _scan_one(d):
    index = d / "index.html"
    title, tech = "", []
    try:
        head = index.read_bytes()[:65536].decode("utf-8", "ignore")
    except OSError:
        head = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", head, re.I | re.S)
    if m:
        title = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()[:160]
    low = head.lower()
    for label, needle in [("bootstrap", "bootstrap"), ("jquery", "jquery"),
                          ("font-awesome", "font-awesome"),
                          ("google-fonts", "fonts.googleapis")]:
        if needle in low or label in fold(d.name):
            tech.append(label)
    pages, count, size, php = [], 0, 0, 0
    for p in d.rglob("*"):
        if p.is_file() and not p.is_symlink():
            count += 1
            try:
                size += p.stat().st_size
            except OSError:
                pass
            if p.suffix.lower() == ".php":
                php += 1
            if p.parent == d and p.suffix.lower() in (".html", ".htm"):
                pages.append(p.name)
    if php:
        tech.append("php-form")
    shot = TEMPLATES / "assets" / (d.name + ".png")
    return {
        "ad": d.name, "baslik": title, "kategori": category_of(d.name),
        "sayfalar": sorted(pages), "dosya_sayisi": count,
        "boyut_mb": round(size / 1048576, 2), "teknoloji": tech,
        "php_dosya": php,
        "ekran_goruntusu": shot.name if shot.exists() else None,
        "onizleme": f"http://127.0.0.1:{CFG['panel_port']}/onizle/{d.name}/",
    }


def catalog(force=False):
    with _lock:
        if not force and _cache["items"] and time.time() - _cache["at"] < 60:
            return _cache["items"]
        items = []
        if TEMPLATES.is_dir():
            for d in sorted(TEMPLATES.iterdir(), key=lambda p: p.name.lower()):
                if d.is_dir() and (d / "index.html").is_file():
                    items.append(_scan_one(d))
        _cache.update(at=time.time(), items=items)
        return items


def find_template(name):
    name = (name or "").strip()
    for it in catalog():
        if it["ad"] == name:
            return it
    for it in catalog():
        if fold(it["ad"]) == fold(name):
            return it
    return None


def search(query="", kategori="", limit=20):
    limit = max(1, min(int(limit or 20), 100))
    terms = []
    for t in re.split(r"[^a-z0-9]+", fold(query)):
        if t:
            terms.append(t)
            terms.extend(SYNONYMS.get(t, []))
    scored = []
    for it in catalog():
        if kategori and it["kategori"] != kategori:
            continue
        if not terms:
            scored.append((0, it))
            continue
        hay_name = fold(it["ad"]).replace("-", " ")
        hay = f"{hay_name} {fold(it['baslik'])} {it['kategori']}"
        score = 0
        for t in terms:
            if t in hay_name.split():
                score += 3
            elif t in hay:
                score += 1
        if score:
            scored.append((score, it))
    scored.sort(key=lambda x: (-x[0], x[1]["ad"].lower()))
    return [it for _, it in scored[:limit]]


def safe_join(base, rel):
    rel = unquote(rel or "").replace("\\", "/").lstrip("/")
    target = (base / rel).resolve()
    if target != base.resolve() and base.resolve() not in target.parents:
        raise ValueError("yol kacisi engellendi")
    return target


def tool_ara(a):
    items = search(a.get("sorgu", ""), a.get("kategori", ""),
                   a.get("limit", 20))
    return {"sonuc_sayisi": len(items), "sablonlar": items}


def tool_listele(a):
    return tool_ara({"kategori": a.get("kategori", ""),
                     "limit": a.get("limit", 50)})


def tool_detay(a):
    it = find_template(a.get("sablon", ""))
    if not it:
        raise ValueError("sablon bulunamadi")
    d = TEMPLATES / it["ad"]
    files = []
    for p in sorted(d.rglob("*")):
        if p.is_file() and not p.is_symlink():
            files.append(str(p.relative_to(d)))
            if len(files) >= 300:
                break
    return {**it, "dosyalar": files, "dosya_listesi_kesildi": len(files) >= 300}


def tool_dosya_oku(a):
    it = find_template(a.get("sablon", ""))
    if not it:
        raise ValueError("sablon bulunamadi")
    rel = a.get("dosya", "index.html")
    if SECRET_RE.search(Path(rel).name):
        raise ValueError("gizli dosya engellendi")
    p = safe_join(TEMPLATES / it["ad"], rel)
    if p.suffix.lower() not in TEXT_EXT:
        raise ValueError("sadece metin dosyalari okunur")
    if not p.is_file():
        raise ValueError("dosya bulunamadi")
    data = p.read_bytes()
    if len(data) > MAX_FILE:
        raise ValueError("dosya 256KB sinirini asiyor")
    return {"sablon": it["ad"], "dosya": rel,
            "icerik": data.decode("utf-8", "replace")}


def tool_dogrula(a):
    it = find_template(a.get("sablon", ""))
    if not it:
        raise ValueError("sablon bulunamadi")
    d = TEMPLATES / it["ad"]
    head = (d / "index.html").read_text(encoding="utf-8", errors="ignore")
    refs = re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', head, re.I)
    broken, external_http = [], 0
    for r in refs:
        if r.startswith(("http://",)):
            external_http += 1
            continue
        if r.startswith(("https://", "//", "#", "mailto:", "tel:", "data:",
                         "javascript:")):
            continue
        clean = r.split("#")[0].split("?")[0]
        if clean and not (d / unquote(clean)).exists():
            broken.append(r)
    return {"sablon": it["ad"], "index_var": True,
            "baslik_var": bool(it["baslik"]), "sayfa_sayisi": len(it["sayfalar"]),
            "kirik_yerel_referans": broken[:30],
            "kirik_sayisi": len(broken), "http_dis_referans": external_http,
            "php_dosya": it["php_dosya"],
            "not": "PHP calistirilmaz; formlar statik onizlemede calismaz."}


def tool_onizle(a):
    it = find_template(a.get("sablon", ""))
    if not it:
        raise ValueError("sablon bulunamadi")
    return {"sablon": it["ad"], "onizleme_url": it["onizleme"],
            "not": "Panel calisiyorsa acilir; CSP sandbox ile yalitilir."}


def tool_kopyala(a):
    if a.get("onay") is not True:
        raise ValueError("kopyalama onay=true olmadan reddedilir")
    it = find_template(a.get("sablon", ""))
    if not it:
        raise ValueError("sablon bulunamadi")
    hedef_rel = (a.get("hedef") or "").strip()
    if not hedef_rel:
        raise ValueError("hedef gerekli (PROJELER altinda goreceli yol)")
    hedef = safe_join(COPY_ROOT, hedef_rel)
    if hedef == COPY_ROOT or TEMPLATES == hedef or TEMPLATES in hedef.parents \
            or (ROOT.parent.resolve() == hedef):
        raise ValueError("hedef guvenli degil")
    if hedef.exists():
        raise ValueError("hedef zaten var, uzerine yazilmaz")
    src = TEMPLATES / it["ad"]
    shutil.copytree(src, hedef, symlinks=False,
                    ignore=shutil.ignore_patterns(".git"))
    count = sum(1 for p in hedef.rglob("*") if p.is_file())
    return {"sablon": it["ad"], "hedef": str(hedef), "dosya_sayisi": count,
            "calistirma": f"cd {hedef} && python3 -m http.server 8000"}


def tool_istatistik(a):
    items = catalog(force=bool(a.get("yenile")))
    cats = {}
    for it in items:
        cats[it["kategori"]] = cats.get(it["kategori"], 0) + 1
    return {"sablon_sayisi": len(items),
            "toplam_boyut_mb": round(sum(i["boyut_mb"] for i in items), 1),
            "toplam_dosya": sum(i["dosya_sayisi"] for i in items),
            "kategoriler": dict(sorted(cats.items(), key=lambda x: -x[1])),
            "bootstrap_iceren": sum(1 for i in items
                                    if "bootstrap" in i["teknoloji"]),
            "php_iceren": sum(1 for i in items if i["php_dosya"]),
            "sablon_klasoru": str(TEMPLATES)}


TOOLS = {
    "web_sablon_ara": ("Sablon ara (Turkce esanlamli: restoran, emlak, "
                       "guzellik, spor, panel...).", tool_ara,
                       {"sorgu": {"type": "string"},
                        "kategori": {"type": "string"},
                        "limit": {"type": "integer"}}),
    "web_sablon_listele": ("Kategoriye gore sablon listele.", tool_listele,
                           {"kategori": {"type": "string"},
                            "limit": {"type": "integer"}}),
    "web_sablon_detay": ("Sablon detayi ve dosya listesi.", tool_detay,
                         {"sablon": {"type": "string"}}),
    "web_sablon_dosya_oku": ("Sablondan metin dosyasi oku (256KB sinir).",
                             tool_dosya_oku,
                             {"sablon": {"type": "string"},
                              "dosya": {"type": "string"}}),
    "web_sablon_dogrula": ("Kirik referans / baslik / php kontrolu.",
                           tool_dogrula, {"sablon": {"type": "string"}}),
    "web_sablon_onizle": ("Yerel onizleme adresini ver.", tool_onizle,
                          {"sablon": {"type": "string"}}),
    "web_sablon_kopyala": ("Sablonu PROJELER altina kopyala (onay=true "
                           "zorunlu, uzerine yazmaz).", tool_kopyala,
                           {"sablon": {"type": "string"},
                            "hedef": {"type": "string"},
                            "onay": {"type": "boolean"}}),
    "web_istatistik": ("Katalog istatistigi ve kategoriler.",
                       tool_istatistik, {"yenile": {"type": "boolean"}}),
}


def mcp_dispatch(msg):
    method, mid = msg.get("method"), msg.get("id")
    if method and method.startswith("notifications/"):
        return None
    try:
        if method == "initialize":
            proto = (msg.get("params") or {}).get("protocolVersion",
                                                  "2024-11-05")
            result = {"protocolVersion": proto,
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "voltran-web-mcp",
                                     "version": VERSION}}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": [
                {"name": n, "description": d,
                 "inputSchema": {"type": "object", "properties": props}}
                for n, (d, _, props) in TOOLS.items()]}
        elif method == "tools/call":
            params = msg.get("params") or {}
            name, args = params.get("name"), params.get("arguments") or {}
            if name not in TOOLS:
                raise ValueError(f"bilinmeyen arac: {name}")
            out = TOOLS[name][1](args)
            result = {"content": [{"type": "text", "text": json.dumps(
                out, ensure_ascii=False, indent=2)}], "isError": False}
        else:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32601,
                              "message": f"method not found: {method}"}}
    except Exception as e:  # arac hatasi isError ile doner
        if method == "tools/call":
            result = {"content": [{"type": "text", "text": str(e)}],
                      "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": mid,
                    "error": {"code": -32603, "message": str(e)}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def host_origin_ok(handler, port):
    host = handler.headers.get("Host", "")
    if host not in (f"127.0.0.1:{port}", f"localhost:{port}"):
        return False
    origin = handler.headers.get("Origin")
    if origin and origin not in (f"http://127.0.0.1:{port}",
                                  f"http://localhost:{port}"):
        return False
    return True


SECURITY_HEADERS = [
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
    ("Cache-Control", "no-store"),
]


class PanelHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        try:
            _istek_logcu().info("%s %s %s", getattr(self, "command", "?"),
                                getattr(self, "path", "").split("?", 1)[0],
                                a[1] if len(a) > 1 else "")
        except Exception:
            pass

    def _send(self, code, body, ctype="application/json; charset=utf-8",
              extra=()):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in SECURITY_HEADERS:
            self.send_header(k, v)
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        self._handle()

    def do_HEAD(self):
        self._handle()

    def do_POST(self):
        self._send(405, json.dumps({"hata": "panel salt-okunur"}))

    def _handle(self):
        if not host_origin_ok(self, CFG["panel_port"]):
            return self._send(403, json.dumps({"hata": "host/origin reddi"}))
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/api/health":
                return self._send(200, json.dumps(
                    {"ok": True, "surum": VERSION,
                     "sablon": len(catalog())}))
            if u.path == "/api/overview":
                return self._send(200, json.dumps(tool_istatistik({}),
                                                  ensure_ascii=False))
            if u.path == "/api/ara":
                return self._send(200, json.dumps(tool_ara({
                    "sorgu": q.get("q", [""])[0],
                    "kategori": q.get("kategori", [""])[0],
                    "limit": int(q.get("limit", ["60"])[0])}),
                    ensure_ascii=False))
            if u.path.startswith("/onizle/"):
                return self._preview(u.path[len("/onizle/"):])
            if u.path == "/":
                return self._send(200, PANEL_HTML,
                                  "text/html; charset=utf-8",
                                  [("Content-Security-Policy",
                                    "default-src 'self'; style-src "
                                    "'unsafe-inline'; script-src "
                                    "'unsafe-inline'")])
            return self._send(404, json.dumps({"hata": "bulunamadi"}))
        except Exception as e:
            return self._send(500, json.dumps({"hata": str(e)}))

    def _preview(self, rest):
        parts = rest.split("/", 1)
        it = find_template(unquote(parts[0]))
        if not it:
            return self._send(404, json.dumps({"hata": "sablon yok"}))
        rel = parts[1] if len(parts) > 1 and parts[1] else "index.html"
        if SECRET_RE.search(Path(rel).name):
            return self._send(403, json.dumps({"hata": "gizli dosya"}))
        try:
            p = safe_join(TEMPLATES / it["ad"], rel)
        except ValueError:
            return self._send(403, json.dumps({"hata": "yol kacisi"}))
        if p.is_dir():
            p = p / "index.html"
        if not p.is_file():
            return self._send(404, json.dumps({"hata": "dosya yok"}))
        if p.stat().st_size > MAX_PREVIEW:
            return self._send(413, json.dumps({"hata": "dosya cok buyuk"}))
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if p.suffix.lower() == ".php":
            ctype = "text/plain; charset=utf-8"  # calistirilmaz
        return self._send(200, p.read_bytes(), ctype,
                          [("Content-Security-Policy",
                            "sandbox allow-scripts allow-forms")])


class McpHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *a):
        try:
            _istek_logcu().info("%s %s %s", getattr(self, "command", "?"),
                                getattr(self, "path", "").split("?", 1)[0],
                                a[1] if len(a) > 1 else "")
        except Exception:
            pass

    def do_POST(self):
        if not host_origin_ok(self, CFG["mcp_port"]):
            return self._reply(403, {"hata": "host/origin reddi"})
        auth = self.headers.get("Authorization", "")
        expected = "Bearer " + CFG["token"]
        if not hmac.compare_digest(auth, expected):
            return self._reply(401, {"hata": "yetkisiz"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._reply(413, {"hata": "govde cok buyuk"})
        try:
            msg = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._reply(400, {"jsonrpc": "2.0", "id": None,
                                     "error": {"code": -32700,
                                               "message": "parse error"}})
        out = mcp_dispatch(msg)
        if out is None:
            return self._reply(202, None)
        return self._reply(200, out)

    def do_GET(self):
        self._reply(405, {"hata": "sadece POST"})

    def _reply(self, code, obj):
        data = b"" if obj is None else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in SECURITY_HEADERS:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)


PANEL_HTML = """<!doctype html><html lang="tr"><head><meta charset="utf-8">
<title>Voltran web-mcp</title><style>
body{font-family:system-ui;background:#0f1220;color:#e8eaf2;margin:0;padding:24px}
h1{font-size:22px} input,select{background:#1a1f36;color:#e8eaf2;border:1px solid
#333a5e;border-radius:8px;padding:10px 14px;font-size:15px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));
gap:14px;margin-top:18px}.card{background:#171c31;border:1px solid #262e52;
border-radius:12px;padding:14px}.card b{display:block;margin-bottom:6px;
word-break:break-all}.tag{background:#26305c;border-radius:99px;padding:2px 9px;
font-size:12px;margin-right:5px}a{color:#8ab4ff}.muted{color:#9aa3c0;font-size:13px}
</style></head><body><h1>Voltran web-mcp &middot; sablon katalogu</h1>
<input id="q" placeholder="Ara: restoran, emlak, guzellik, panel..." size="42">
<select id="k"><option value="">tum kategoriler</option></select>
<span id="n" class="muted"></span><div class="grid" id="g"></div>
<script>
const g=document.getElementById('g'),q=document.getElementById('q'),
k=document.getElementById('k'),n=document.getElementById('n');
fetch('/api/overview').then(r=>r.json()).then(o=>{
 n.textContent=o.sablon_sayisi+' sablon, '+o.toplam_boyut_mb+' MB';
 for(const c in o.kategoriler){const e=document.createElement('option');
  e.value=c;e.textContent=c+' ('+o.kategoriler[c]+')';k.appendChild(e)}});
function esc(s){const d=document.createElement('div');d.textContent=s;return d.innerHTML}
function ara(){fetch('/api/ara?limit=60&q='+encodeURIComponent(q.value)+
 '&kategori='+encodeURIComponent(k.value)).then(r=>r.json()).then(o=>{
 g.innerHTML=o.sablonlar.map(s=>'<div class="card"><b>'+esc(s.ad)+'</b>'+
 '<span class="tag">'+esc(s.kategori)+'</span><span class="tag">'+
 s.sayfalar.length+' sayfa</span><span class="tag">'+s.boyut_mb+' MB</span>'+
 '<p class="muted">'+esc(s.baslik||'')+'</p><a target="_blank" href="/onizle/'+
 encodeURIComponent(s.ad)+'/">onizle</a></div>').join('')})}
q.oninput=ara;k.onchange=ara;ara();
</script></body></html>"""


def serve():
    catalog()
    panel = ThreadingHTTPServer(("127.0.0.1", CFG["panel_port"]),
                                PanelHandler)
    mcp = ThreadingHTTPServer(("127.0.0.1", CFG["mcp_port"]), McpHandler)
    threading.Thread(target=mcp.serve_forever, daemon=True).start()
    print(f"panel http://127.0.0.1:{CFG['panel_port']} "
          f"mcp http://127.0.0.1:{CFG['mcp_port']}/mcp", flush=True)
    panel.serve_forever()


def stdio():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32700,
                                        "message": "parse error"}}),
                  flush=True)
            continue
        out = mcp_dispatch(msg)
        if out is not None:
            print(json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "stdio":
        stdio()
    elif cmd == "istatistik":
        print(json.dumps(tool_istatistik({"yenile": True}),
                         ensure_ascii=False, indent=2))
    else:
        serve()
