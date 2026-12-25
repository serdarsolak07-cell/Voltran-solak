#!/usr/bin/env python3
import pathlib, subprocess
birim = """[Unit]
Description=SpecKit Talimat Uretici MCP
After=network.target

[Service]
WorkingDirectory=/media/s/PROJELER/Voltran/talimat-mcp
ExecStart=/usr/bin/python3 /media/s/PROJELER/Voltran/talimat-mcp/mcp_sunucu.py --port 3939
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
"""
hedef = pathlib.Path.home() / ".config/systemd/user/speckit-talimat.service"
hedef.parent.mkdir(parents=True, exist_ok=True)
hedef.write_text(birim)
print("yazildi:", hedef)
for cmd in (["systemctl","--user","daemon-reload"],
            ["systemctl","--user","enable","--now","speckit-talimat.service"],
            ["systemctl","--user","is-active","speckit-talimat.service"]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(cmd[-1], r.returncode, r.stdout.strip(), r.stderr.strip())
