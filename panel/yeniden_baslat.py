import os, signal, time, subprocess, sys, urllib.request
for pid in os.listdir("/proc"):
    if pid.isdigit() and int(pid)!=os.getpid():
        try:
            cmd=open(f"/proc/{pid}/cmdline","rb").read().decode(errors="ignore")
            if "panel/panel.py" in cmd or cmd.endswith("panel.py\x00"):
                print("kill",pid,cmd.replace("\x00"," "))
                os.kill(int(pid),signal.SIGTERM)
        except Exception:
            pass
time.sleep(1)
env={k:v for k,v in os.environ.items() if k not in ("LD_LIBRARY_PATH","PYTHONHOME","PYTHONPATH")}
p=subprocess.Popen([sys.executable,"panel.py"],cwd="/media/s/PROJELER/Voltran/panel",env=env,
    stdout=open("/media/s/PROJELER/Voltran/panel/panel.log","ab"),stderr=subprocess.STDOUT,
    stdin=subprocess.DEVNULL,start_new_session=True)
open("/media/s/PROJELER/Voltran/panel/panel.pid","w").write(str(p.pid))
for _ in range(20):
    try:
        print(urllib.request.urlopen("http://127.0.0.1:3950/health",timeout=2).read().decode()); break
    except Exception:
        time.sleep(0.5)
print("yeni pid",p.pid)
