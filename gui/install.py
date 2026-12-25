#!/usr/bin/env python3
"""Voltran Solak otomatik kurulum — Windows / Linux / macOS.

Yaptıkları:
 1) gui/.venv sanal ortamı kurar, pywebview + Pillow yükler (GUI motoru).
    Yüklenemezse GUI, Chrome/Edge --app penceresine düşer (kurulum yine tamam).
 2) Logo dosyalarını üretir: logo.png / logo.ico (Windows) / logo.icns (Mac).
 3) Masaüstüne "Voltran Solak" kısayolu atar (çift tıklayınca GUI açılır):
    - Linux : ~/Desktop/Voltran Solak.desktop (+ uygulama menüsü)
    - Windows: Masaüstü\\Voltran Solak.lnk (pythonw, konsolsuz)
    - macOS : ~/Desktop/Voltran Solak.app
Kullanım:  python3 install.py [--no-venv] [--desktop-dir YOL]
"""
import argparse, base64, os, platform, shutil, stat, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
GUI = BASE / "voltran_solak_gui.py"
APP_NAME = "Voltran Solak"

def log(*a):
    print("[Voltran Solak]", *a, flush=True)

def ensure_logo():
    png = BASE / "logo.png"
    if not png.exists():
        try:
            from logo_data import LOGO_PNG_B64
            png.write_bytes(base64.b64decode(LOGO_PNG_B64))
            log("logo.png üretildi")
        except Exception as e:
            log("UYARI logo üretilemedi:", e)
    # ico / icns: Pillow varsa üret
    try:
        from PIL import Image
        im = Image.open(png).convert("RGBA")
        if not (BASE / "logo.ico").exists():
            im.resize((256, 256)).save(
                BASE / "logo.ico",
                sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        if not (BASE / "logo.icns").exists():
            try:
                im.resize((256, 256)).save(
                    BASE / "logo.icns",
                    sizes=[(16, 16), (32, 32), (64, 64), (128, 128), (256, 256)])
            except Exception:
                pass
    except Exception:
        pass
    return png

def make_venv():
    venv = BASE / ".venv"
    if sys.platform.startswith("win"):
        py = venv / "Scripts" / "python.exe"
        pyw = venv / "Scripts" / "pythonw.exe"
    else:
        py = venv / "bin" / "python"
        pyw = py
    if not py.exists():
        log("Sanal ortam kuruluyor:", venv)
        r = subprocess.run([sys.executable, "-m", "venv", str(venv)])
        if r.returncode != 0 or not py.exists():
            log("UYARI venv kurulamadı, sistem Python'u kullanılacak")
            return Path(sys.executable), Path(sys.executable)
    log("GUI bağımlılıkları yükleniyor (pywebview, Pillow)…")
    subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "pip", "-q"])
    r = subprocess.run([str(py), "-m", "pip", "install", "-q",
                        "-r", str(BASE / "requirements.txt")])
    if r.returncode != 0:
        log("UYARI pywebview yüklenemedi; GUI, Chrome/Edge app penceresini kullanacak")
    else:
        log("Bağımlılıklar hazır")
    return py, (pyw if pyw.exists() else py)

def desktop_dir(custom=None):
    if custom:
        return Path(custom).expanduser()
    home = Path.home()
    for name in ("Desktop", "Masaüstü", "Masaustu"):
        if (home / name).is_dir():
            return home / name
    d = home / "Desktop"
    d.mkdir(parents=True, exist_ok=True)
    return d

def shortcut_linux(py, desk):
    icon = BASE / "logo.png"
    content = (
        "[Desktop Entry]\nType=Application\nVersion=1.0\n"
        f"Name={APP_NAME}\nComment=Voltran Solak modüler yapay zekâ paneli (GUI)\n"
        f"Exec=\"{py}\" \"{GUI}\"\nPath={BASE.parent}\nIcon={icon}\n"
        "Terminal=false\nCategories=Utility;Development;\nStartupNotify=true\n"
    )
    targets = [desk / f"{APP_NAME}.desktop"]
    apps = Path.home() / ".local" / "share" / "applications"
    apps.mkdir(parents=True, exist_ok=True)
    targets.append(apps / "voltran-solak.desktop")
    for t in targets:
        t.write_text(content, encoding="utf-8")
        t.chmod(t.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        log("Kısayol:", t)
    # GNOME: masaüstü kısayolunu güvenilir işaretle (varsa)
    gio = shutil.which("gio")
    if gio:
        subprocess.run([gio, "set", str(targets[0]), "metadata::trusted", "true"],
                       capture_output=True)
    return targets[0]

def shortcut_windows(pyw, desk):
    lnk = desk / f"{APP_NAME}.lnk"
    icon = BASE / "logo.ico"
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:VS_LNK);"
        "$s.TargetPath=$env:VS_PY;$s.Arguments='\"'+$env:VS_GUI+'\"';"
        "$s.WorkingDirectory=$env:VS_WD;$s.Description='Voltran Solak GUI';"
        "if(Test-Path $env:VS_ICON){$s.IconLocation=$env:VS_ICON};$s.Save()"
    )
    env = dict(os.environ, VS_LNK=str(lnk), VS_PY=str(pyw), VS_GUI=str(GUI),
               VS_WD=str(BASE.parent), VS_ICON=str(icon))
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                        "-Command", ps], env=env, capture_output=True, text=True)
    if r.returncode == 0 and lnk.exists():
        log("Kısayol:", lnk)
        return lnk
    # Yedek: .bat kısayolu
    bat = desk / f"{APP_NAME}.bat"
    bat.write_text(f'@echo off\r\nstart "" "{pyw}" "{GUI}"\r\n', encoding="utf-8")
    log("Kısayol (bat yedeği):", bat)
    return bat

def shortcut_macos(py, desk):
    app = desk / f"{APP_NAME}.app"
    macos = app / "Contents" / "MacOS"
    res = app / "Contents" / "Resources"
    macos.mkdir(parents=True, exist_ok=True)
    res.mkdir(parents=True, exist_ok=True)
    launcher = macos / "VoltranSolak"
    launcher.write_text(
        "#!/bin/bash\n"
        f'exec "{py}" "{GUI}"\n', encoding="utf-8")
    launcher.chmod(0o755)
    icns = BASE / "logo.icns"
    if icns.exists():
        shutil.copyfile(icns, res / "logo.icns")
    (app / "Contents" / "Info.plist").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        '<key>CFBundleName</key><string>Voltran Solak</string>\n'
        '<key>CFBundleDisplayName</key><string>Voltran Solak</string>\n'
        '<key>CFBundleIdentifier</key><string>local.voltran.solak</string>\n'
        '<key>CFBundleVersion</key><string>1.0</string>\n'
        '<key>CFBundlePackageType</key><string>APPL</string>\n'
        '<key>CFBundleExecutable</key><string>VoltranSolak</string>\n'
        '<key>CFBundleIconFile</key><string>logo.icns</string>\n'
        '<key>NSHighResolutionCapable</key><true/>\n'
        '</dict></plist>\n', encoding="utf-8")
    log("Kısayol:", app)
    return app

def main():
    ap = argparse.ArgumentParser(description="Voltran Solak kurulum")
    ap.add_argument("--no-venv", action="store_true",
                    help="venv/pip atla, sistem Python'u ile kısayol kur")
    ap.add_argument("--desktop-dir", default=None)
    a = ap.parse_args()
    log("Sistem:", platform.system(), platform.release(),
        "| Python:", sys.version.split()[0])
    ensure_logo()
    if a.no_venv:
        py = pyw = Path(sys.executable)
        if sys.platform.startswith("win"):
            cand = py.with_name("pythonw.exe")
            pyw = cand if cand.exists() else py
    else:
        py, pyw = make_venv()
        ensure_logo()  # Pillow geldiyse ico/icns şimdi üretilir
    desk = desktop_dir(a.desktop_dir)
    try:
        if sys.platform.startswith("win"):
            target = shortcut_windows(pyw, desk)
        elif sys.platform == "darwin":
            target = shortcut_macos(py, desk)
        else:
            target = shortcut_linux(py, desk)
    except OSError as e:
        # Masaustune yazilamazsa kisayolu gui klasorune birak, kullanici tasir.
        log("UYARI masaustune yazilamadi:", e)
        if sys.platform.startswith("win"):
            target = shortcut_windows(pyw, BASE)
        elif sys.platform == "darwin":
            target = shortcut_macos(py, BASE)
        else:
            target = shortcut_linux(py, BASE)
        log("Kisayol yedegi burada, masaustune tasiyin:", target)
    log("Kurulum tamam ✓ Masaüstündeki kısayola çift tıklayın:", target)
    log("Kontrol: ", f'"{py}" "{GUI}" --check')
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
