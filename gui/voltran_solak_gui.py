#!/usr/bin/env python3
"""Voltran Solak GUI — masaüstünden çift tıklayınca kendi penceresinde açılır.

Web tarayıcısı sekmesi değildir: önce pywebview (gerçek GUI penceresi),
yoksa Chrome/Edge/Chromium --app penceresi, en son çare varsayılan tarayıcı.
Panel (127.0.0.1:3950) çalışmıyorsa otomatik başlatır.
Windows / Linux / macOS uyumlu. Python 3.9+ stdlib + opsiyonel pywebview.
"""
import os, shutil, socket, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent          # Voltran/gui
VOLTRAN = BASE.parent                            # Voltran/
PANEL_DIR = VOLTRAN / "panel"
URL = os.environ.get("VOLTRAN_PANEL_URL", "http://127.0.0.1:3950")
TITLE = "Voltran Solak"

def panel_up():
    try:
        with urllib.request.urlopen(URL + "/health", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False

def ensure_panel():
    if panel_up():
        return True
    panel_py = PANEL_DIR / "panel.py"
    if not panel_py.exists():
        print(f"Panel bulunamadı: {panel_py}", file=sys.stderr)
        return False
    py = sys.executable
    if sys.platform.startswith("win"):
        pyw = Path(py).with_name("pythonw.exe")
        if pyw.exists():
            py = str(pyw)
    env = {k: v for k, v in os.environ.items()
           if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    kw = dict(cwd=str(PANEL_DIR), env=env,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
              stdin=subprocess.DEVNULL)
    if sys.platform.startswith("win"):
        kw["creationflags"] = 0x00000008 | 0x08000000  # DETACHED | NO_WINDOW
    else:
        kw["start_new_session"] = True
    subprocess.Popen([py, str(panel_py)], **kw)
    for _ in range(40):
        if panel_up():
            return True
        time.sleep(0.25)
    return panel_up()

def logo_path():
    for name in ("logo.ico", "logo.png", "logo.icns"):
        p = BASE / name
        if p.exists():
            return p
    return None

def open_pywebview():
    try:
        import webview
    except Exception:
        return False
    try:
        webview.create_window(TITLE, URL, width=1280, height=860,
                              min_size=(900, 600), text_select=True)
        icon = logo_path()
        try:
            webview.start(icon=str(icon) if icon else None)
        except TypeError:
            webview.start()
        return True
    except Exception as e:
        print(f"pywebview açılamadı ({e}), app penceresi deneniyor…", file=sys.stderr)
        return False

def find_chromium():
    names = ["google-chrome", "google-chrome-stable", "chromium",
             "chromium-browser", "microsoft-edge", "msedge", "brave-browser"]
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    cands = []
    if sys.platform.startswith("win"):
        for root in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
                     os.environ.get("LOCALAPPDATA", "")):
            cands += [Path(root) / "Google/Chrome/Application/chrome.exe",
                      Path(root) / "Microsoft/Edge/Application/msedge.exe"]
    elif sys.platform == "darwin":
        cands = [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                 Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
                 Path("/Applications/Chromium.app/Contents/MacOS/Chromium")]
    for c in cands:
        if c.exists():
            return str(c)
    return None

def open_app_window():
    exe = find_chromium()
    if not exe:
        return False
    profile = BASE / ".app-profile"
    args = [exe, f"--app={URL}", f"--user-data-dir={profile}",
            "--window-size=1280,860", "--no-first-run"]
    kw = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not sys.platform.startswith("win"):
        kw["start_new_session"] = True
    subprocess.Popen(args, **kw)
    return True

def main():
    if "--check" in sys.argv:
        ok = ensure_panel()
        print(f"panel={'ok' if ok else 'yok'} url={URL} "
              f"pywebview={'var' if _has_webview() else 'yok'} "
              f"chromium={find_chromium() or 'yok'} logo={logo_path()}")
        return 0 if ok else 1
    if not ensure_panel():
        print("Panel başlatılamadı. Önce kurulumu çalıştırın: "
              "python3 gui/install.py", file=sys.stderr)
        return 1
    if open_pywebview():
        return 0
    if open_app_window():
        return 0
    print("GUI motoru bulunamadı; tarayıcıda açılıyor. "
          "Gerçek GUI için: python3 gui/install.py", file=sys.stderr)
    webbrowser.open(URL)
    return 0

def _has_webview():
    try:
        import webview  # noqa
        return True
    except Exception:
        return False

if __name__ == "__main__":
    raise SystemExit(main())
