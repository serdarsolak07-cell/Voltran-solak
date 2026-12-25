# notlar
- Sistem: SpecKit Talimat Üretici (MCP)
- Panel: http://127.0.0.1:3939/
- MCP: http://127.0.0.1:3939/mcp (HTTP JSON-RPC) / stdio: python3 mcp_sunucu.py --stdio
- Port: 3939 (port envanteri + canlı ss kontrolüyle boş seçildi, 2026-12-24)
- Başlatma: ./baslat.sh
- Test: python3 test_sunucu.py
- 2026-12-24: Voltran icine tasindi (Voltran/talimat-mcp), port 3939 (panel+MCP).
  Beyin araclari: talimat_uret, sartname_yaz, netlestir, plan_yaz, gorev_bol,
  talimat_proje_listele, bos_port_oner. Yazma araclari onayli modda onay ister.
