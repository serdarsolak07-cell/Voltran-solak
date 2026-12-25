#!/usr/bin/env python3
"""Voltran Solak otomatik kurulum / automatic installer.

Linux, macOS, Windows. Kullanim / Usage:
    python3 kurulum.py          (Linux/macOS)
    py kurulum.py               (Windows)
    bash kurulum.sh             (Linux/macOS)
    kurulum.bat                 (Windows, cift tik)

Yaptiklari: python/node kontrolu, gereken moduller icin .venv +
requirements, Node modullerinde npm install, skill-mcp derleme.
Servis baslatmaz, anahtar istemez, hicbir sey yuklemez.
"""
import os, platform, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIN = os.name == "nt"

def log(m): print(f"-> {m}", flush=True)
def ok(m): print(f"OK {m}", flush=True)
def warn(m): print(f"!  {m}", flush=True)

def run(cmd, cwd=ROOT, check=True):
    log(" ".join(str(c) for c in cmd))
    r = subprocess.run([str(c) for c in cmd], cwd=str(cwd))
    if check and r.returncode != 0:
        warn(f"komut basarisiz ({r.returncode}): {cmd[0]}")
        return False
    return r.returncode == 0

def venv_python(d):
    return d / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")

def make_venv(rel, requirements=None, extra_pip=None):
    d = ROOT / rel
    py = venv_python(d)
    if not py.exists():
        if not run([sys.executable, "-m", "venv", str(d / ".venv")]):
            return False
    run([py, "-m", "pip", "install", "--upgrade", "pip"], check=False)
    if requirements and (d / requirements).exists():
        # yorum satirlarindan ibaret requirements sorun cikarmaz
        run([py, "-m", "pip", "install", "-r", str(d / requirements)], check=False)
    if extra_pip:
        run([py, "-m", "pip", "install", *extra_pip], check=False)
    ok(f"{rel}/.venv hazir")
    return True

def logo_uret():
    png = ROOT / "gui" / "logo.png"
    if png.exists():
        return
    try:
        import base64
        sys.path.insert(0, str(ROOT / "gui"))
        from logo_data import LOGO_PNG_B64
        png.write_bytes(base64.b64decode(LOGO_PNG_B64))
        ok("gui/logo.png uretildi")
    except Exception as e:
        warn(f"logo uretilemedi: {e}")

def main():
    logo_uret()
    print("=" * 56)
    print("  Voltran Solak - otomatik kurulum / automatic install")
    print(f"  Sistem: {platform.system()} {platform.machine()}  Python {platform.python_version()}")
    print(f"  Dizin : {ROOT}")
    print("=" * 56)
    if sys.version_info < (3, 10):
        warn("Python 3.10+ gerekli (3.12 onerilir): https://www.python.org/downloads/")
        return 1
    ok(f"Python {platform.python_version()}")

    node = shutil.which("node"); npm = shutil.which("npm")
    if node:
        v = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
        ok(f"Node {v}")
    else:
        warn("Node.js bulunamadi (22+ onerilir): https://nodejs.org/ "
             "Node modulleri (skill/tarayici/devtools) atlanacak, cekirdek yine calisir.")

    # Python sanal ortamlari
    make_venv("arama-mcp", "requirements.txt")
    make_venv("ortak", "requirements.txt")          # OpenCV + numpy + Pillow
    make_venv("mobilerun", None, ["opencv-python-headless>=5.0", "numpy>=2.0", "Pillow>=10.0"])
    # mobilerun cekirdegi (telefon kontrolu) - basarisiz olursa cekirdek etkilenmez
    py = venv_python(ROOT / "mobilerun")
    if py.exists():
        run([py, "-m", "pip", "install", "mobilerun"], check=False)

    # Node modulleri
    if npm:
        for rel in ("skill-mcp", "tarayici-mcp", "devtools-mcp"):
            d = ROOT / rel
            if (d / "package.json").exists():
                if run([npm, "install", "--no-audit", "--no-fund"], cwd=d, check=False):
                    ok(f"{rel}: npm install tamam")
        skill = ROOT / "skill-mcp"
        if (skill / "package.json").exists():
            run([npm, "run", "build"], cwd=skill, check=False)

    print()
    ok("Kurulum bitti / Install finished.")
    print("Baslatmak icin / To start:")
    if WIN:
        print("    voltran-baslat.bat        (veya: py voltran_baslat.py)")
    else:
        print("    bash voltran-calistir.sh  (veya: python3 voltran_baslat.py)")
    print("Panel: http://127.0.0.1:3950   (dil: sag ustte TR | EN)")
    print("Model: Panel -> Ayarlar -> Model (API anahtari veya yerel Ollama)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
