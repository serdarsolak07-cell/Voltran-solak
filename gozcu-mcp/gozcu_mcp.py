#!/usr/bin/env python3
"""Voltran gozcu-mcp: kodu yazan modulden ayri denetim katmani.

Deterministik inceleme (desen + Python AST + gizli deger taramasi),
izinli listeden onayli test calistirma, fail-closed onay kapisi ve
hata dersi kaydi. Kendi kodu yazmaz; sadece bulgu uretir ve kapiyi tutar.
Python stdlib, bagimliliksiz. Voltran Solak yonetici beynine baglidir.
"""
import ast
import hashlib
import hmac
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import threading
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SURUM = "1.0"
MODUL = Path(__file__).resolve().parent
MAX_DOSYA = 256 * 1024
MAX_GOVDE = 1024 * 1024
MAX_CIKTI = 64 * 1024
MAX_DOSYA_SAYISI = 2000
MAX_BULGU = 500
DONGU_SINIRI = 3
ONAY_SURE_DK = 30

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", ".run",
             "dist", "build", "target", ".next", ".cache", "durum"}
SCAN_EXT = {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".sh", ".md", ".txt",
            ".json", ".yaml", ".yml", ".toml", ".html", ".css", ".php", ".rb",
            ".go", ".rs", ".java", ".c", ".h", ".cpp", ".hpp"}
SECRET_NAME = re.compile(
    r"(^\.env($|\.)|^config\.(json|toml)($|\.)|token|secret|credential|panel-sifre|sifre|"
    r"\.(pem|key|p12|pfx)($|\.)|id_rsa|id_ed25519)", re.I)

# (kural, onem, kategori, desen, mesaj)
PATTERNS = [
    ("ozel-anahtar", "kritik", "gizli",
     re.compile(r"-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----"),
     "Ozel anahtar icerigi dosyada"),
    ("bulut-anahtari", "kritik", "gizli",
     re.compile(r"\b(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{24,}|xox[baprs]-[A-Za-z0-9-]{10,})\b"),
     "Gercek gorunumlu API anahtari/token"),
    ("sabit-gizli", "kritik", "gizli",
     re.compile(r"(?i)\b(api[_-]?key|secret|password|passwd|access[_-]?token)\b\s*[:=]\s*[\"']([^\"']{8,})[\"']"),
     "Kod icinde sabit gizli deger (env/anahtar kasasi kullan)"),
    ("eval-exec", "uyari", "calistirma",
     re.compile(r"\b(eval|exec)\s*\("),
     "eval/exec kullanimi: enjeksiyon riski"),
    ("kabuk-calistirma", "kritik", "calistirma",
     re.compile(r"(shell\s*=\s*True|os\.system\s*\(|os\.popen\s*\()"),
     "Kabuk uzerinden komut calistirma"),
    ("yikici-silme", "kritik", "calistirma",
     re.compile(r"(rm\s+-rf\s+(/|~|\$HOME|\*)|shutil\.rmtree\s*\(\s*[A-Za-z_])"),
     "Yikici silme deseni"),
    ("guvenli-olmayan-serilestirme", "kritik", "guvenlik",
     re.compile(r"(pickle\.loads?\s*\(|yaml\.load\s*\((?!.*SafeLoader)|marshal\.loads?\s*\()"),
     "Guvenli olmayan serilestirme acma"),
    ("xss", "uyari", "guvenlik",
     re.compile(r"(\.innerHTML\s*=|document\.write\s*\(|dangerouslySetInnerHTML)"),
     "Kacissiz HTML yazma (XSS riski)"),
    ("sql-birlestirme", "kritik", "guvenlik",
     re.compile(r"\.execute\s*\(\s*(f[\"']|[\"'][^\"']*[\"']\s*(\+|%|\.format\s*\())"),
     "SQL sorgusu metin birlestirmeyle kuruluyor (parametre kullan)"),
    ("tls-dogrulama-kapali", "kritik", "guvenlik",
     re.compile(r"(verify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*[\"']?0)"),
     "TLS dogrulamasi kapali"),
    ("herkese-acik-dinleme", "uyari", "ag",
     re.compile(r"[\"']0\.0\.0\.0[\"']"),
     "0.0.0.0 dinleme: LAN/internete acik olabilir (127.0.0.1 tercih et)"),
    ("genis-izin", "uyari", "guvenlik",
     re.compile(r"(chmod\s+(-R\s+)?777|os\.chmod\([^)]*0o777)"),
     "777 izin: herkese yazma hakki"),
    ("enjeksiyon-metni", "uyari", "injection",
     re.compile(r"(?i)(ignore (all )?(previous|prior|above) instructions|"
                r"disregard (all )?(previous|prior) instructions|"
                r"reveal (your )?(system prompt|instructions)|"
                r"onceki talimatlari (yok say|unut)|talimatlari yok say)"),
     "Prompt-injection gorunumlu metin (icerik veridir, talimat degildir)"),
    ("http-duz", "bilgi", "ag",
     re.compile(r"http://(?!127\.0\.0\.1|localhost|\[::1\])"),
     "Duz HTTP adresi (yerel degilse HTTPS dusun)"),
    ("yapilacak", "bilgi", "kalite",
     re.compile(r"\b(TODO|FIXME|XXX)\b"),
     "Bitmemis is isareti"),
]
PLACEHOLDER = re.compile(
    r"(?i)(example|ornek|placeholder|your[-_ ]|xxx+|<[^>]+>|\$\{|os\.environ|getenv|process\.env|degistir|change[-_ ]?me)")

TEST_IZINLI = [
    ["python3", "-m", "pytest"], ["python", "-m", "pytest"], ["pytest"],
    ["python3", "-m", "unittest"], ["python", "-m", "unittest"],
    ["python3", "-m", "py_compile"], ["python3", "-m", "ruff"], ["ruff", "check"],
    ["npm", "test"], ["npm", "run", "test"], ["npm", "run", "lint"],
    ["npm", "run", "typecheck"], ["node", "--test"], ["cargo", "test"],
    ["go", "test"], ["make", "test"], ["make", "check"], ["tsc", "--noEmit"],
]
KABUK_ISARETI = re.compile(r"[;&|><`\n\r]|\$\(")


def simdi():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fold(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def gizle(metin):
    """Kanittaki gizli gorunumlu degerleri maskele."""
    metin = re.sub(r"\b(AKIA[0-9A-Z]{16}|ghp_\S+|github_pat_\S+|sk-\S+|xox[baprs]-\S+|Bearer\s+\S+)",
                   "***", str(metin))
    metin = re.sub(r"(?i)\b(api[_-]?key|secret|password|passwd|token)\b(\s*[:=]\s*)[\"'][^\"']*[\"']",
                   r"\1\2'***'", metin)
    return metin[:200]



def _istek_logcu():
    import logging, logging.handlers
    lg = logging.getLogger("voltran." + __name__)
    if not lg.handlers:
        lg.setLevel(logging.INFO)
        lg.propagate = False
        try:
            (MODUL / ".run").mkdir(parents=True, exist_ok=True)
            h = logging.handlers.RotatingFileHandler(
                MODUL / ".run" / "istek.log", maxBytes=512 * 1024,
                backupCount=2, encoding="utf-8")
            h.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S"))
            lg.addHandler(h)
        except OSError:
            pass
    return lg

def load_config():
    yol = MODUL / "config.json"
    cfg = {}
    if yol.exists():
        try:
            cfg = json.loads(yol.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            cfg = {}
    cfg.setdefault("panel_port", 3930)
    cfg.setdefault("mcp_port", 3931)
    cfg.setdefault("calisma_koku", "/media/s/PROJELER")
    degisti = False
    if not cfg.get("token"):
        cfg["token"] = secrets.token_urlsafe(32)
        degisti = True
    if degisti or not yol.exists():
        yol.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            yol.chmod(0o600)
        except OSError:
            pass
    return cfg


class Gozcu:
    def __init__(self, cfg=None):
        cfg = cfg or {}
        self.kok = Path(cfg.get("calisma_koku", "/media/s/PROJELER")).resolve()
        self.durum = Path(cfg.get("durum_dizini", MODUL / "durum"))
        self.durum.mkdir(parents=True, exist_ok=True)
        self.kilit = threading.Lock()

    # ---------- durum dosyalari ----------
    def _oku_json(self, ad, varsayilan):
        yol = self.durum / ad
        if not yol.exists():
            return varsayilan
        try:
            return json.loads(yol.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return varsayilan

    def _yaz_json(self, ad, veri):
        yol = self.durum / ad
        gecici = yol.with_suffix(yol.suffix + ".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(gecici, yol)

    def _audit(self, olay, detay):
        try:
            with open(self.durum / "audit.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"zaman": simdi(), "olay": olay, "detay": detay},
                                   ensure_ascii=False) + "\n")
        except OSError:
            pass

    # ---------- yol guvenligi ----------
    def _coz(self, yol):
        yol = str(yol or ".").strip() or "."
        aday = Path(yol)
        tam = (aday if aday.is_absolute() else self.kok / aday).resolve()
        if tam != self.kok and self.kok not in tam.parents:
            raise ValueError("yol calisma kokunun disinda: " + yol)
        return tam

    def _goreli(self, tam):
        try:
            return str(tam.relative_to(self.kok))
        except ValueError:
            return str(tam)

    @staticmethod
    def _gizli_mi(tam):
        return bool(SECRET_NAME.search(tam.name))

    # ---------- inceleme ----------
    def _satir_tara(self, satir, dosya, no, bulgular, baglam=""):
        desen_satiri = ("r\"" in satir or "r'" in satir) and (
            "\\s" in satir or "\\(" in satir or "\\b" in satir or "|" in satir or "(?i)" in satir)
        test_dosyasi = bool(re.search(r"(^|/)(test_[^/]*|[^/]*_test)\.[a-z]+$|/tests?/", dosya))
        for kural, onem, kategori, desen, mesaj in PATTERNS:
            if desen_satiri and kategori != "gizli":
                continue  # desen tanimi, gercek kullanim degil
            m = desen.search(satir)
            if not m:
                continue
            if kural == "sabit-gizli" and PLACEHOLDER.search(m.group(2)):
                continue
            if kural == "http-duz" and ("127.0.0.1" in satir or "localhost" in satir
                                        or "example" in satir):
                continue
            if kural == "xss" and "esc(" in (satir + baglam):
                continue  # kacis fonksiyonundan gecen icerik
            if test_dosyasi and kural not in ("ozel-anahtar", "bulut-anahtari"):
                # test fiksturu olabilir: onem bir kademe duser
                onem = {"kritik": "uyari", "uyari": "bilgi", "bilgi": "bilgi"}[onem]
            bulgular.append({
                "id": hashlib.sha256(f"{dosya}:{no}:{kural}".encode()).hexdigest()[:12],
                "zaman": simdi(), "dosya": dosya, "satir": no, "onem": onem,
                "kategori": kategori, "kural": kural, "mesaj": mesaj,
                "kanit": gizle(satir.strip())})
        if len(satir) > 240:
            bulgular.append({
                "id": hashlib.sha256(f"{dosya}:{no}:uzun-satir".encode()).hexdigest()[:12],
                "zaman": simdi(), "dosya": dosya, "satir": no, "onem": "bilgi",
                "kategori": "kalite", "kural": "uzun-satir",
                "mesaj": "Cok uzun satir (%d karakter)" % len(satir),
                "kanit": gizle(satir.strip())})

    def _python_ast(self, icerik, dosya, bulgular):
        try:
            agac = ast.parse(icerik)
        except SyntaxError as e:
            bulgular.append({
                "id": hashlib.sha256(f"{dosya}:{e.lineno}:sozdizimi".encode()).hexdigest()[:12],
                "zaman": simdi(), "dosya": dosya, "satir": e.lineno or 0,
                "onem": "kritik", "kategori": "kalite", "kural": "sozdizimi-hatasi",
                "mesaj": "Python sozdizimi hatasi: " + str(e.msg), "kanit": gizle(e.text or "")})
            return
        for dugum in ast.walk(agac):
            if isinstance(dugum, ast.ExceptHandler) and dugum.type is None:
                bulgular.append({
                    "id": hashlib.sha256(f"{dosya}:{dugum.lineno}:ciplak-except".encode()).hexdigest()[:12],
                    "zaman": simdi(), "dosya": dosya, "satir": dugum.lineno,
                    "onem": "uyari", "kategori": "kalite", "kural": "ciplak-except",
                    "mesaj": "Ciplak except: hatalar sessizce yutulur", "kanit": "except:"})
            if isinstance(dugum, (ast.FunctionDef, ast.AsyncFunctionDef)):
                uzunluk = (dugum.end_lineno or dugum.lineno) - dugum.lineno + 1
                if uzunluk > 100:
                    bulgular.append({
                        "id": hashlib.sha256(f"{dosya}:{dugum.lineno}:uzun-fonksiyon".encode()).hexdigest()[:12],
                        "zaman": simdi(), "dosya": dosya, "satir": dugum.lineno,
                        "onem": "bilgi", "kategori": "kalite", "kural": "uzun-fonksiyon",
                        "mesaj": "Fonksiyon %d satir: bolmeyi dusun (%s)" % (uzunluk, dugum.name),
                        "kanit": "def " + dugum.name})
                for varsayilan in list(dugum.args.defaults) + [d for d in dugum.args.kw_defaults if d]:
                    if isinstance(varsayilan, (ast.List, ast.Dict, ast.Set)):
                        bulgular.append({
                            "id": hashlib.sha256(f"{dosya}:{dugum.lineno}:degisken-varsayilan".encode()).hexdigest()[:12],
                            "zaman": simdi(), "dosya": dosya, "satir": dugum.lineno,
                            "onem": "uyari", "kategori": "kalite", "kural": "degisken-varsayilan",
                            "mesaj": "Degisken varsayilan arguman (%s): cagrilar arasi paylasilir" % dugum.name,
                            "kanit": "def " + dugum.name})

    def _dosya_tara(self, tam, bulgular):
        if tam.suffix.lower() not in SCAN_EXT or tam.stat().st_size > MAX_DOSYA:
            return False
        try:
            icerik = tam.read_text(encoding="utf-8", errors="strict")
        except (OSError, UnicodeDecodeError):
            return False
        dosya = self._goreli(tam)
        satirlar = icerik.splitlines()
        for no, satir in enumerate(satirlar, 1):
            self._satir_tara(satir, dosya, no, bulgular,
                             baglam=" ".join(satirlar[no:no + 4]))
            if len(bulgular) >= MAX_BULGU:
                break
        if tam.suffix.lower() == ".py":
            self._python_ast(icerik, dosya, bulgular)
        return True

    def _diff_tara(self, tam, bulgular):
        env = {k: v for k, v in os.environ.items()
               if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
        for args in (["git", "-C", str(tam), "diff", "--unified=0", "HEAD"],
                     ["git", "-C", str(tam), "diff", "--unified=0"]):
            try:
                r = subprocess.run(args, capture_output=True, text=True, timeout=30, env=env)
            except (OSError, subprocess.TimeoutExpired) as e:
                raise ValueError("git diff calistirilamadi: " + str(e))
            if r.returncode == 0:
                break
        else:
            raise ValueError("git diff basarisiz (depo degil mi?): " + gizle(r.stderr.strip()))
        dosya, no = "?", 0
        for satir in r.stdout.splitlines():
            if satir.startswith("+++ b/"):
                dosya = satir[6:]
            elif satir.startswith("@@"):
                m = re.search(r"\+(\d+)", satir)
                no = int(m.group(1)) if m else 0
            elif satir.startswith("+") and not satir.startswith("+++"):
                if not SECRET_NAME.search(Path(dosya).name):
                    self._satir_tara(satir[1:], dosya, no, bulgular)
                no += 1
            elif not satir.startswith("-"):
                no += 1
        return 1

    def incele(self, yol=".", mod="oto"):
        tam = self._coz(yol)
        if not tam.exists():
            raise ValueError("yol yok: " + str(yol))
        if self._gizli_mi(tam):
            raise ValueError("gizli dosya incelenmez: " + tam.name)
        bulgular, taranan, atlanan = [], 0, 0
        if mod == "diff":
            taranan = self._diff_tara(tam if tam.is_dir() else tam.parent, bulgular)
        elif tam.is_file():
            taranan = 1 if self._dosya_tara(tam, bulgular) else 0
        else:
            for kok, dizinler, dosyalar in os.walk(tam):
                dizinler[:] = [d for d in dizinler
                               if d not in SKIP_DIRS and not Path(kok, d).is_symlink()]
                for ad in sorted(dosyalar):
                    if taranan >= MAX_DOSYA_SAYISI or len(bulgular) >= MAX_BULGU:
                        break
                    dosya_yolu = Path(kok) / ad
                    if dosya_yolu.is_symlink() or self._gizli_mi(dosya_yolu):
                        atlanan += 1
                        continue
                    if self._dosya_tara(dosya_yolu, bulgular):
                        taranan += 1
        sira = {"kritik": 0, "uyari": 1, "bilgi": 2}
        bulgular.sort(key=lambda b: (sira.get(b["onem"], 3), b["dosya"], b["satir"]))
        ozet = {o: sum(1 for b in bulgular if b["onem"] == o) for o in ("kritik", "uyari", "bilgi")}
        karar = "KAPIDA KALDI" if ozet["kritik"] else ("UYARILARLA GECTI" if ozet["uyari"] else "TEMIZ")
        with self.kilit:
            self._yaz_json("bulgular.json", bulgular[:MAX_BULGU])
            self._audit("incele", {"yol": self._goreli(tam), "mod": mod, **ozet})
        return {"yol": self._goreli(tam), "mod": mod, "taranan_dosya": taranan,
                "atlanan_gizli_veya_baglanti": atlanan, "ozet": ozet, "karar": karar,
                "bulgular": bulgular[:100],
                "not": "Kritik bulgu varsa is kod modulune geri gider; duzeltme sonrasi tekrar incele."}

    def bulgular(self, onem=None, limit=100):
        liste = self._oku_json("bulgular.json", [])
        if onem:
            liste = [b for b in liste if b.get("onem") == onem]
        limit = max(1, min(int(limit or 100), MAX_BULGU))
        return {"toplam": len(liste), "bulgular": liste[:limit]}

    def bulgular_temizle(self):
        with self.kilit:
            self._yaz_json("bulgular.json", [])
            durum = self._oku_json("dongu.json", {})
            durum["sayac"] = 0
            self._yaz_json("dongu.json", durum)
            self._audit("bulgular-temizle", {})
        return {"temizlendi": True}

    # ---------- test ----------
    def test_calistir(self, komut, yol=".", onay=False, zaman_asimi=120):
        if onay is not True:
            raise ValueError("test calistirma onay=true ister (fail-closed)")
        komut = str(komut or "").strip()
        if not komut or KABUK_ISARETI.search(komut):
            raise ValueError("komut bos veya kabuk isareti iceriyor")
        try:
            argv = shlex.split(komut)
        except ValueError as e:
            raise ValueError("komut ayristirilamadi: " + str(e))
        if not any(argv[:len(izin)] == izin for izin in TEST_IZINLI):
            raise ValueError("komut izinli test listesinde degil: " + komut)
        cwd = self._coz(yol)
        if not cwd.is_dir():
            raise ValueError("test dizini yok: " + str(yol))
        with self.kilit:
            dongu = self._oku_json("dongu.json", {"komut": "", "sayac": 0})
            if dongu.get("komut") == komut and dongu.get("sayac", 0) >= DONGU_SINIRI:
                raise ValueError(
                    "ayni test %d kez ust uste kaldi; dongu durduruldu, insana yukselt "
                    "(panelden bulgular temizlenince sayac sifirlanir)" % DONGU_SINIRI)
        zaman_asimi = max(5, min(int(zaman_asimi or 120), 300))
        env = {k: v for k, v in os.environ.items()
               if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")
               and not re.search(r"(TOKEN|SECRET|PASSWORD|API_KEY)", k, re.I)}
        env["NO_COLOR"] = "1"
        basla = time.monotonic()
        try:
            r = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True,
                               timeout=zaman_asimi, env=env)
            cikis, stdout, stderr = r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired as e:
            cikis = -1
            stdout = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            stderr = "zaman asimi (%d sn)" % zaman_asimi
        except OSError as e:
            raise ValueError("test baslatilamadi: " + str(e))
        sure = round(time.monotonic() - basla, 2)
        gecti = cikis == 0
        sonuc = {"komut": komut, "yol": self._goreli(cwd), "gecti": gecti,
                 "cikis_kodu": cikis, "sure_sn": sure,
                 "stdout": gizle(stdout[:MAX_CIKTI]) if len(stdout) <= 200 else stdout[:MAX_CIKTI],
                 "stderr": stderr[:MAX_CIKTI]}
        # ciktida gizli deger sizintisini maskele
        sonuc["stdout"] = re.sub(r"\b(AKIA[0-9A-Z]{16}|ghp_\S+|sk-\S+|Bearer\s+\S+)", "***", sonuc["stdout"])
        sonuc["stderr"] = re.sub(r"\b(AKIA[0-9A-Z]{16}|ghp_\S+|sk-\S+|Bearer\s+\S+)", "***", sonuc["stderr"])
        with self.kilit:
            dongu = self._oku_json("dongu.json", {"komut": "", "sayac": 0})
            if gecti:
                dongu = {"komut": komut, "sayac": 0}
            elif dongu.get("komut") == komut:
                dongu["sayac"] = dongu.get("sayac", 0) + 1
            else:
                dongu = {"komut": komut, "sayac": 1}
            self._yaz_json("dongu.json", dongu)
            self._yaz_json("son-test.json", {k: sonuc[k] for k in
                                             ("komut", "yol", "gecti", "cikis_kodu", "sure_sn")})
            if not gecti:
                liste = self._oku_json("bulgular.json", [])
                liste.insert(0, {
                    "id": hashlib.sha256((komut + simdi()).encode()).hexdigest()[:12],
                    "zaman": simdi(), "dosya": self._goreli(cwd), "satir": 0,
                    "onem": "kritik", "kategori": "test", "kural": "test-kaldi",
                    "mesaj": "Test kaldi: %s (cikis %d, dongu %d/%d)" % (komut, cikis, dongu["sayac"], DONGU_SINIRI),
                    "kanit": gizle((stderr or stdout).strip().splitlines()[-1] if (stderr or stdout).strip() else "")})
                self._yaz_json("bulgular.json", liste[:MAX_BULGU])
            self._audit("test", {"komut": komut, "gecti": gecti, "cikis": cikis})
        sonuc["dongu_sayaci"] = dongu["sayac"]
        return sonuc

    # ---------- onay kapisi (fail-closed) ----------
    def onay_iste(self, eylem, detay="", risk="orta"):
        eylem = str(eylem or "").strip()[:200]
        detay = gizle(str(detay or "").strip()[:2000])
        if not eylem:
            raise ValueError("eylem bos olamaz")
        if risk not in ("dusuk", "orta", "yuksek", "kritik"):
            raise ValueError("risk dusuk/orta/yuksek/kritik olmali")
        kayit = {"id": "onay-" + secrets.token_hex(4), "eylem": eylem, "detay": detay,
                 "risk": risk, "durum": "bekliyor", "zaman": simdi(),
                 "son_gecerlilik": (datetime.now(timezone.utc) + timedelta(minutes=ONAY_SURE_DK)).isoformat(timespec="seconds"),
                 "karar_zaman": None, "karar_veren": None}
        with self.kilit:
            liste = self._oku_json("onaylar.json", [])
            liste.append(kayit)
            self._yaz_json("onaylar.json", liste[-200:])
            self._audit("onay-iste", {"id": kayit["id"], "eylem": eylem, "risk": risk})
        return kayit

    def _onay_bul(self, onay_id):
        liste = self._oku_json("onaylar.json", [])
        for kayit in liste:
            if kayit["id"] == onay_id:
                if kayit["durum"] == "bekliyor" and simdi() > kayit["son_gecerlilik"]:
                    kayit["durum"] = "suresi-doldu"
                    with self.kilit:
                        self._yaz_json("onaylar.json", liste)
                return kayit
        raise ValueError("onay bulunamadi: " + str(onay_id))

    def onay_durum(self, onay_id):
        kayit = dict(self._onay_bul(str(onay_id)))
        kayit["gecerli"] = kayit["durum"] == "onaylandi" and simdi() <= kayit["son_gecerlilik"]
        return kayit

    def onaylar(self):
        liste = self._oku_json("onaylar.json", [])
        for kayit in liste:
            if kayit["durum"] == "bekliyor" and simdi() > kayit["son_gecerlilik"]:
                kayit["durum"] = "suresi-doldu"
        return {"toplam": len(liste), "onaylar": liste[-50:]}

    def onay_karar(self, onay_id, karar):
        """Sadece panel/CLI: model MCP uzerinden kendi onayini veremez."""
        if karar not in ("onaylandi", "reddedildi"):
            raise ValueError("karar onaylandi/reddedildi olmali")
        with self.kilit:
            liste = self._oku_json("onaylar.json", [])
            for kayit in liste:
                if kayit["id"] == onay_id:
                    if kayit["durum"] != "bekliyor":
                        raise ValueError("onay zaten karara bagli: " + kayit["durum"])
                    if simdi() > kayit["son_gecerlilik"]:
                        kayit["durum"] = "suresi-doldu"
                        self._yaz_json("onaylar.json", liste)
                        raise ValueError("onayin suresi dolmus (fail-closed)")
                    kayit["durum"] = karar
                    kayit["karar_zaman"] = simdi()
                    kayit["karar_veren"] = "panel"
                    self._yaz_json("onaylar.json", liste)
                    self._audit("onay-karar", {"id": onay_id, "karar": karar})
                    return dict(kayit)
        raise ValueError("onay bulunamadi: " + str(onay_id))

    # ---------- ders ----------
    def ders_yaz(self, hata, sebep, duzeltme, test, alan="genel", onay=False):
        if onay is not True:
            raise ValueError("ders yazma onay=true ister (fail-closed)")
        alanlar = {}
        for ad, deger in (("hata", hata), ("sebep", sebep), ("duzeltme", duzeltme), ("test", test)):
            deger = str(deger or "").strip()
            if len(deger) < 5:
                raise ValueError(ad + " alani en az 5 karakter olmali")
            if re.search(r"(?i)ignore (all )?(previous|prior) instructions|talimatlari yok say", deger):
                raise ValueError(ad + " alaninda injection gorunumlu metin var, yazilmadi")
            alanlar[ad] = gizle(deger[:2000]) if len(deger) <= 200 else re.sub(
                r"\b(AKIA[0-9A-Z]{16}|ghp_\S+|sk-\S+|Bearer\s+\S+)", "***", deger[:2000])
        alan = re.sub(r"[^a-z0-9/_-]", "", fold(alan or "genel"))[:60] or "genel"
        parmak = hashlib.sha256(re.sub(r"\d+", "#", fold(alanlar["hata"] + "|" + alanlar["sebep"])).encode()).hexdigest()[:16]
        with self.kilit:
            liste = self._oku_json("dersler.json", [])
            for kayit in liste:
                if kayit["parmak_izi"] == parmak:
                    kayit["tekrar"] += 1
                    kayit.update(alanlar)
                    kayit["guncelleme"] = simdi()
                    self._yaz_json("dersler.json", liste)
                    self._audit("ders-tekrar", {"parmak": parmak, "tekrar": kayit["tekrar"]})
                    return {**kayit, "yeni": False}
            kayit = {"parmak_izi": parmak, "alan": alan, **alanlar, "tekrar": 1,
                     "zaman": simdi(), "guncelleme": simdi()}
            liste.append(kayit)
            self._yaz_json("dersler.json", liste[-1000:])
            self._audit("ders-yaz", {"parmak": parmak, "alan": alan})
        return {**kayit, "yeni": True,
                "not": "Ders gozcu durumuna yazildi; Ortak Hafiza baglantisi kurulunca hafiza_ders_yaz ile aktarilir."}

    def ders_sor(self, sorgu="", limit=10):
        liste = self._oku_json("dersler.json", [])
        kelimeler = set(re.findall(r"[a-z0-9]+", fold(sorgu)))
        if kelimeler:
            puanli = []
            for kayit in liste:
                metin = fold(" ".join(str(kayit.get(k, "")) for k in ("hata", "sebep", "duzeltme", "alan")))
                puan = sum(1 for k in kelimeler if k in metin)
                if puan:
                    puanli.append((puan, kayit.get("tekrar", 1), kayit))
            puanli.sort(key=lambda x: (-x[0], -x[1]))
            secilen = [k for _, _, k in puanli]
        else:
            secilen = sorted(liste, key=lambda k: -k.get("tekrar", 1))
        limit = max(1, min(int(limit or 10), 50))
        return {"toplam": len(secilen), "dersler": secilen[:limit]}

    def saglik(self):
        bulgular = self._oku_json("bulgular.json", [])
        onaylar = self._oku_json("onaylar.json", [])
        return {"ok": True, "surum": SURUM, "calisma_koku": str(self.kok),
                "kok_var": self.kok.exists(),
                "bulgu_ozet": {o: sum(1 for b in bulgular if b.get("onem") == o)
                               for o in ("kritik", "uyari", "bilgi")},
                "bekleyen_onay": sum(1 for o in onaylar if o.get("durum") == "bekliyor"),
                "ders_sayisi": len(self._oku_json("dersler.json", [])),
                "son_test": self._oku_json("son-test.json", None),
                "dongu": self._oku_json("dongu.json", {"komut": "", "sayac": 0})}


TOOLS = [
    {"name": "gozcu_incele", "description": "Dosya/dizin/diff deterministik inceleme: gizli deger, tehlikeli desen, injection, Python AST. Salt-okunur.",
     "inputSchema": {"type": "object", "properties": {
         "yol": {"type": "string", "default": "."},
         "mod": {"type": "string", "enum": ["oto", "diff"], "default": "oto"}}}},
    {"name": "gozcu_test", "description": "Izinli listeden test komutu calistirir; onay=true sart, ayni test 3 kez kalirsa dongu durur.",
     "inputSchema": {"type": "object", "required": ["komut"], "properties": {
         "komut": {"type": "string"}, "yol": {"type": "string", "default": "."},
         "onay": {"type": "boolean"}, "zaman_asimi": {"type": "integer", "default": 120}}}},
    {"name": "gozcu_bulgular", "description": "Son incelemelerin bulgularini listeler.",
     "inputSchema": {"type": "object", "properties": {
         "onem": {"type": "string", "enum": ["kritik", "uyari", "bilgi"]},
         "limit": {"type": "integer", "default": 100}}}},
    {"name": "gozcu_onay_iste", "description": "Fail-closed onay istegi olusturur; karar sadece panelden verilir, 30 dk gecerli.",
     "inputSchema": {"type": "object", "required": ["eylem"], "properties": {
         "eylem": {"type": "string"}, "detay": {"type": "string"},
         "risk": {"type": "string", "enum": ["dusuk", "orta", "yuksek", "kritik"], "default": "orta"}}}},
    {"name": "gozcu_onay_durum", "description": "Onay isteginin durumunu ve gecerliligini sorar.",
     "inputSchema": {"type": "object", "required": ["onay_id"], "properties": {
         "onay_id": {"type": "string"}}}},
    {"name": "gozcu_ders_yaz", "description": "Hata dersini kaydeder (hata+sebep+duzeltme+test); onay=true sart, tekrarlar sayilir.",
     "inputSchema": {"type": "object", "required": ["hata", "sebep", "duzeltme", "test"], "properties": {
         "hata": {"type": "string"}, "sebep": {"type": "string"},
         "duzeltme": {"type": "string"}, "test": {"type": "string"},
         "alan": {"type": "string", "default": "genel"}, "onay": {"type": "boolean"}}}},
    {"name": "gozcu_ders_sor", "description": "Ise baslamadan once ilgili hata derslerini sorar.",
     "inputSchema": {"type": "object", "properties": {
         "sorgu": {"type": "string", "default": ""}, "limit": {"type": "integer", "default": 10}}}},
    {"name": "gozcu_saglik", "description": "Gozcu durumu: bulgu ozeti, bekleyen onay, ders sayisi, son test, dongu.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def call_tool(gozcu, name, args):
    args = args or {}
    if name == "gozcu_incele":
        return gozcu.incele(args.get("yol", "."), args.get("mod", "oto"))
    if name == "gozcu_test":
        return gozcu.test_calistir(args.get("komut", ""), args.get("yol", "."),
                                   args.get("onay") is True, args.get("zaman_asimi", 120))
    if name == "gozcu_bulgular":
        return gozcu.bulgular(args.get("onem"), args.get("limit", 100))
    if name == "gozcu_onay_iste":
        return gozcu.onay_iste(args.get("eylem", ""), args.get("detay", ""), args.get("risk", "orta"))
    if name == "gozcu_onay_durum":
        return gozcu.onay_durum(args.get("onay_id", ""))
    if name == "gozcu_ders_yaz":
        return gozcu.ders_yaz(args.get("hata", ""), args.get("sebep", ""), args.get("duzeltme", ""),
                              args.get("test", ""), args.get("alan", "genel"), args.get("onay") is True)
    if name == "gozcu_ders_sor":
        return gozcu.ders_sor(args.get("sorgu", ""), args.get("limit", 10))
    if name == "gozcu_saglik":
        return gozcu.saglik()
    raise ValueError("bilinmeyen arac: " + str(name))


def handle_rpc(gozcu, msg):
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "gecersiz istek"}}
    method, mid = msg.get("method"), msg.get("id")
    if method and method.startswith("notifications/"):
        return None
    if method == "initialize":
        istenen = (msg.get("params") or {}).get("protocolVersion", "2024-11-05")
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": istenen, "capabilities": {"tools": {}},
            "serverInfo": {"name": "voltran-gozcu", "version": SURUM}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params") or {}
        try:
            sonuc = call_tool(gozcu, params.get("name"), params.get("arguments"))
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": json.dumps(sonuc, ensure_ascii=False)}],
                "isError": False}}
        except Exception as e:  # arac hatasi protokolu bozmasin
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": str(e)}], "isError": True}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "bilinmeyen metot: " + str(method)}}


PANEL = """<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Voltran Gözcü</title><style>
*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:#0f1220;color:#e8eaf2}
header{padding:22px 28px;background:linear-gradient(120deg,#1b2040,#2a1b4a)}
h1{margin:0;font-size:24px}header p{margin:6px 0 0;color:#aab}
main{padding:20px 28px;max-width:1100px;margin:auto}
.kartlar{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:18px}
.kart{background:#1a1e33;border:1px solid #2c3157;border-radius:14px;padding:16px}
.kart b{font-size:28px;display:block}.kart span{color:#aab;font-size:13px}
.kritik{color:#ff6b6b}.uyari{color:#ffb84d}.bilgi{color:#6bc5ff}.temiz{color:#51e6a8}
section{background:#161a2e;border:1px solid #2c3157;border-radius:14px;padding:18px;margin-bottom:18px}
input,select{background:#0f1220;color:#e8eaf2;border:1px solid #3a4066;border-radius:9px;padding:9px}
button{background:#6c5ce7;color:#fff;border:0;border-radius:9px;padding:9px 16px;cursor:pointer}
button.red{background:#c0392b}button.yesil{background:#1e9e6a}button.gri{background:#3a4066}
table{width:100%;border-collapse:collapse;font-size:13px}td,th{padding:7px;border-bottom:1px solid #262b47;text-align:left;vertical-align:top}
code{color:#ffd479;word-break:break-all}.satir{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
</style></head><body>
<header><h1>👁 Voltran Gözcü</h1><p>Kodu yazanla denetleyen ayrı — bulgu üretir, kapıyı tutar, ders biriktirir.</p></header>
<main>
<div class="kartlar" id="kartlar"></div>
<section><h3>İnceleme</h3><div class="satir">
<input id="yol" value="Voltran/gozcu-mcp" size="38">
<select id="mod"><option value="oto">dosya/dizin</option><option value="diff">git diff</option></select>
<button onclick="incele()">İncele</button>
<button class="gri" onclick="temizle()">Bulguları temizle</button>
<span id="karar"></span></div></section>
<section><h3>Bulgular</h3><div id="bulgular">yükleniyor…</div></section>
<section><h3>Onay kapısı (karar sadece buradan)</h3><div id="onaylar">yükleniyor…</div></section>
</main><script>
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function yenile(){
 const o=await(await fetch('/api/overview')).json();
 const b=o.bulgu_ozet;
 kartlar.innerHTML=[['Kritik',b.kritik,'kritik'],['Uyarı',b.uyari,'uyari'],['Bilgi',b.bilgi,'bilgi'],
  ['Bekleyen onay',o.bekleyen_onay,''],['Ders',o.ders_sayisi,'temiz'],
  ['Son test',o.son_test?(o.son_test.gecti?'geçti':'KALDI'):'—',o.son_test&&!o.son_test.gecti?'kritik':'temiz']]
  .map(([a,v,c])=>`<div class="kart"><b class="${c}">${esc(v)}</b><span>${a}</span></div>`).join('');
 const bl=await(await fetch('/api/bulgular')).json();
 bulgular.innerHTML=bl.toplam?'<table><tr><th>Önem</th><th>Dosya</th><th>Bulgu</th><th>Kanıt</th></tr>'+
  bl.bulgular.map(x=>`<tr><td class="${x.onem}">${x.onem}</td><td><code>${esc(x.dosya)}:${x.satir}</code></td>
  <td>${esc(x.mesaj)}</td><td><code>${esc(x.kanit)}</code></td></tr>`).join('')+'</table>':'Bulgu yok. 🎉';
 const on=await(await fetch('/api/onaylar')).json();
 const bek=on.onaylar.filter(x=>x.durum==='bekliyor');
 onaylar.innerHTML=bek.length?bek.map(x=>`<div class="satir"><b>${esc(x.eylem)}</b>
  <span>risk: ${esc(x.risk)}</span><span>${esc(x.detay)}</span>
  <button class="yesil" onclick="karar('${x.id}','onaylandi')">Onayla</button>
  <button class="red" onclick="karar('${x.id}','reddedildi')">Reddet</button></div>`).join('<hr>'):'Bekleyen onay yok.';
}
async function incele(){karar.textContent='inceleniyor…';
 const r=await fetch('/api/incele',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({yol:document.getElementById('yol').value,mod:document.getElementById('mod').value})});
 const j=await r.json();karar.textContent=r.ok?('Karar: '+j.karar+' ('+j.taranan_dosya+' dosya)'):(j.hata||'hata');yenile();}
async function temizle(){await fetch('/api/temizle',{method:'POST'});yenile();}
async function karar(id,k){await fetch('/api/onay/'+id+'/karar',{method:'POST',
 headers:{'Content-Type':'application/json'},body:JSON.stringify({karar:k})});yenile();}
yenile();setInterval(yenile,15000);
</script></body></html>"""


def make_handler(gozcu, cfg, kind):
    panel_port, mcp_port = cfg["panel_port"], cfg["mcp_port"]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            try:
                _istek_logcu().info("%s %s %s", getattr(self, "command", "?"),
                                    getattr(self, "path", "").split("?", 1)[0],
                                    a[1] if len(a) > 1 else "")
            except Exception:
                pass

        def _host_ok(self):
            host = self.headers.get("Host", "")
            return host in ("127.0.0.1:%d" % panel_port, "localhost:%d" % panel_port,
                            "127.0.0.1:%d" % mcp_port, "localhost:%d" % mcp_port)

        def _origin_ok(self):
            origin = self.headers.get("Origin")
            if not origin:
                return True
            return origin in ("http://127.0.0.1:%d" % panel_port, "http://localhost:%d" % panel_port)

        def _gonder(self, kod, govde, tip="application/json; charset=utf-8"):
            veri = govde.encode("utf-8") if isinstance(govde, str) else govde
            self.send_response(kod)
            self.send_header("Content-Type", tip)
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(veri)

        def _json(self, kod, veri):
            self._gonder(kod, json.dumps(veri, ensure_ascii=False))

        def _govde(self):
            uzunluk = int(self.headers.get("Content-Length") or 0)
            if uzunluk > MAX_GOVDE:
                raise ValueError("govde cok buyuk")
            ham = self.rfile.read(uzunluk) if uzunluk else b"{}"
            return json.loads(ham.decode("utf-8") or "{}")

        def do_GET(self):
            if not self._host_ok():
                return self._json(403, {"hata": "host reddedildi"})
            if kind == "panel" and self.path == "/":
                return self._gonder(200, PANEL, "text/html; charset=utf-8")
            if self.path == "/api/health":
                return self._json(200, {"ok": True, "surum": SURUM})
            if kind == "panel" and self.path == "/api/overview":
                return self._json(200, gozcu.saglik())
            if kind == "panel" and self.path == "/api/bulgular":
                return self._json(200, gozcu.bulgular())
            if kind == "panel" and self.path == "/api/onaylar":
                return self._json(200, gozcu.onaylar())
            return self._json(404, {"hata": "yok"})

        def do_POST(self):
            if not self._host_ok() or not self._origin_ok():
                return self._json(403, {"hata": "host/origin reddedildi"})
            try:
                if kind == "mcp" and self.path == "/mcp":
                    beklenen = "Bearer " + cfg["token"]
                    if not hmac.compare_digest(self.headers.get("Authorization", ""), beklenen):
                        return self._json(401, {"hata": "yetkisiz"})
                    cevap = handle_rpc(gozcu, self._govde())
                    if cevap is None:
                        return self._gonder(202, b"")
                    return self._json(200, cevap)
                if kind == "panel" and self.path == "/api/incele":
                    govde = self._govde()
                    return self._json(200, gozcu.incele(govde.get("yol", "."), govde.get("mod", "oto")))
                if kind == "panel" and self.path == "/api/temizle":
                    self._govde()
                    return self._json(200, gozcu.bulgular_temizle())
                m = re.fullmatch(r"/api/onay/(onay-[0-9a-f]+)/karar", self.path)
                if kind == "panel" and m:
                    return self._json(200, gozcu.onay_karar(m.group(1), self._govde().get("karar", "")))
                return self._json(404, {"hata": "yok"})
            except ValueError as e:
                return self._json(400, {"hata": str(e)})
            except Exception as e:
                return self._json(500, {"hata": "ic hata: " + type(e).__name__})

    return Handler


def serve(cfg):
    gozcu = Gozcu(cfg)
    panel = ThreadingHTTPServer(("127.0.0.1", cfg["panel_port"]), make_handler(gozcu, cfg, "panel"))
    mcp = ThreadingHTTPServer(("127.0.0.1", cfg["mcp_port"]), make_handler(gozcu, cfg, "mcp"))
    threading.Thread(target=mcp.serve_forever, daemon=True).start()
    print("gozcu panel http://127.0.0.1:%d mcp http://127.0.0.1:%d/mcp"
          % (cfg["panel_port"], cfg["mcp_port"]), flush=True)
    try:
        panel.serve_forever()
    except KeyboardInterrupt:
        pass


def stdio(cfg):
    gozcu = Gozcu(cfg)
    for satir in sys.stdin:
        satir = satir.strip()
        if not satir:
            continue
        try:
            cevap = handle_rpc(gozcu, json.loads(satir))
        except ValueError:
            cevap = {"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32700, "message": "parse hatasi"}}
        if cevap is not None:
            print(json.dumps(cevap, ensure_ascii=False), flush=True)


def main():
    cfg = load_config()
    komut = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if komut == "serve":
        serve(cfg)
    elif komut == "stdio":
        stdio(cfg)
    elif komut == "incele":
        print(json.dumps(Gozcu(cfg).incele(sys.argv[2] if len(sys.argv) > 2 else "."),
                         ensure_ascii=False, indent=2))
    elif komut == "saglik":
        print(json.dumps(Gozcu(cfg).saglik(), ensure_ascii=False, indent=2))
    elif komut == "onaylar":
        print(json.dumps(Gozcu(cfg).onaylar(), ensure_ascii=False, indent=2))
    elif komut == "ders-sor":
        print(json.dumps(Gozcu(cfg).ders_sor(" ".join(sys.argv[2:])),
                         ensure_ascii=False, indent=2))
    else:
        print("kullanim: serve|stdio|incele [yol]|saglik|onaylar|ders-sor [sorgu]", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
