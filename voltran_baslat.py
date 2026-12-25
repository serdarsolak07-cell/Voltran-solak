#!/usr/bin/env python3
"""Voltran Solak capraz-platform baslatici / cross-platform launcher.

Linux'ta tam yol bash voltran-calistir.sh'dir; bu betik Windows/macOS
icin cekirdek Python modullerini + paneli baslatir, Linux'ta da calisir.
    python3 voltran_baslat.py [--no-browser]
Durdurma: Ctrl+C (baslatilan cocuklar kapatilir) veya voltran-durdur.sh (Linux).
"""
import os, socket, subprocess, sys, time, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIN = os.name == "nt"

# (klasor, dosya, argumanlar, port)
CORE = [
    ("plugin-mcp", "plugin_mcp.py", ["serve"], 3923),
    ("tools-mcp", "tools_mcp.py", ["serve"], 3926),
    ("kod-mcp", "kod_mcp.py", ["serve"], 3928),
    ("gozcu-mcp", "gozcu_mcp.py", ["serve"], 3930),
    ("web-mcp", "web_mcp.py", ["serve"], 3932),
    ("model-mcp", "model_mcp.py", ["serve"], 3934),
    ("talimat-mcp", "mcp_sunucu.py", ["--port", "3939"], 3939),
    ("bakim-mcp", "bakim_mcp.py", [], 3941),
    ("beyin-mcp", "beyin_mcp.py", ["serve"], 3936),
    ("panel", "panel.py", [], 3950),
]

def port_open(p):
    try:
        with socket.create_connection(("127.0.0.1", p), timeout=1):
            return True
    except OSError:
        return False

def venv_py(rel):
    p = ROOT / rel / ".venv" / ("Scripts/python.exe" if WIN else "bin/python")
    return str(p) if p.exists() else sys.executable

def main():
    children = []
    env = {k: v for k, v in os.environ.items()
           if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH")}
    for folder, script, args, port in CORE:
        if port_open(port):
            print(f"{folder}: zaten calisiyor (:{port})")
            continue
        d = ROOT / folder
        (d / ".run").mkdir(exist_ok=True)
        log = open(d / ".run" / f"{folder}.log", "ab")
        py = venv_py("ortak") if folder == "bakim-mcp" else sys.executable
        p = subprocess.Popen([py, str(d / script), *args], cwd=str(d), env=env,
                             stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL,
                             start_new_session=not WIN)
        children.append(p)
        print(f"{folder}: baslatildi (:{port}, pid {p.pid})")
    # arama-mcp (uvicorn, .venv ister)
    if not port_open(3938):
        py = venv_py("arama-mcp")
        if Path(py).exists() and py != sys.executable:
            d = ROOT / "arama-mcp"; (d / ".run").mkdir(exist_ok=True)
            log = open(d / ".run" / "arama-mcp.log", "ab")
            e = dict(env, PYTHONPATH=str(d))
            p = subprocess.Popen([py, "-m", "uvicorn", "app.main:app",
                                  "--host", "127.0.0.1", "--port", "3938"],
                                 cwd=str(d), env=e, stdout=log,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 start_new_session=not WIN)
            children.append(p); print(f"arama-mcp: baslatildi (:3938, pid {p.pid})")
        else:
            print("arama-mcp: .venv yok, atlandi (once kurulum.py calistir)")
    print("Not: skill/tarayici/devtools (Node) ve mobilerun modulleri bu "
          "baslaticida yok; Linux'ta bash voltran-calistir.sh hepsini acar.")
    for _ in range(60):
        if port_open(3950):
            break
        time.sleep(0.25)
    print("Voltran Solak: http://127.0.0.1:3950  (dil: sag ustte TR | EN)")
    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open("http://127.0.0.1:3950")
        except Exception:
            pass
    if not children:
        return 0
    print("Durdurmak icin Ctrl+C")
    try:
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        print("\nDurduruluyor...")
        for p in children:
            try:
                p.terminate()
            except Exception:
                pass
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
