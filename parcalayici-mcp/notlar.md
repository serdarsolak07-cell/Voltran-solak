# Parçalayıcı — notlar

- Konum: Voltran/parcalayici-mcp
- Panel: http://127.0.0.1:3945 (port PARCALAYICI_PORT ile degisir)
- Tek dosya: parcalayici.py, sadece Python standart kutuphanesi, venv yok.
- Baslatma Ubuntu: ./start.sh | Windows: start.bat
- Muse kullanimi (MuseLink exec, cwd media/s/PROJELER):
  - env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH python3 Voltran/parcalayici-mcp/parcalayici.py analiz <yol>
  - cikarma sadece kullanici onayiyla: ... cikar raporlar/<rapor>.json --onay
  - panel saglik: curl http://127.0.0.1:3945/saglik (curl icin env -u LD_LIBRARY_PATH)
- Model: .env icinde LLM_API_BASE_URL/LLM_API_KEY/LLM_MODEL (DeepSeek/NVIDIA).
  Anahtar bos ise kural tabanli siralama calisir, raporda belirtilir.
- Ortak Hafiza: MCP http://127.0.0.1:8795/mcp, hafiza_yaz, katman orta,
  agac projeler/parcalayici. Sifre gerekmez (MCP yazma), panel sifresi kullanilmaz.
- Raporlar: raporlar/*.json + *.md | Ciktilar: ciktilar/<proje>-<tarih>/<parca>/PARCA.md
- Repomix CLI yoksa hafif tarama; Code-Graph-RAG (kardes klasor)
  varsa raporda not edilir (motor olarak bagli degil, ileride baglanabilir).

- Panel guncelleme 2026-12-23: modern arayuz + Ayarlar (tema/ses motoru/ses/hiz/perde/
  mik dili/otomatik oku/model). Ses: yerel turkce-ses bagli (TTS 8895 Piper/XTTS,
  STT 8896 faster-whisper), panel vekil /api/ses/*; calismazsa Web Speech.
  Ayarlar'da "Yerel sesi baslat" = turkce-ses/baslat.sh.
- MCP: stdio `python3 parcalayici.py mcp`; HTTP POST http://127.0.0.1:3945/mcp.
  Araclar: parcalayici_analiz/cikar(onay sart)/hafiza/raporlar/saglik.
- Yedek: parcalayici.py.yedek-20261223

- Evrensel + REA 2026-12-25: tek dosya analizi (exe/dll/elf/apk/arsiv/pdf/resim/db/wasm/...),
  cikarma arsiv girdisi/bolum/overlay/strings/ozet. REA 6.5.0 (~/.local/bin/rea) MCP stdio
  ile bagli (207 arac); rea-venv (235MB, pwntools 4.15.0/pyelftools 0.33/unicorn 2.1.2)
  REA_PWNTOOLS_PYTHON olarak otomatik verilir. Komutlar: rea-durum, rea <arac> '<json>',
  analiz --reasiz/--rea-derin. MCP: parcalayici_rea_durum + parcalayici_rea (allowlist).
  Test: MuseLink setup.exe (PE+overlay+arsiv girdileri+REA pe_resources/managed),
  /bin/true ELF (REA binary_layout/go/rust), ornek-proje, panel 13945 saglik+analiz, MCP list.
  Hopper derin analiz sandbox'ta Xvfb/ekran sorunu verebilir; statik araclar calisir.
  Yedek: parcalayici.py.yedek-20261225-evvel
- Voltran modulu 2026-12-25: Voltran/parcalayici-mcp, panel/MCP 3945, beyin araclari parcala_* (7). Baslat: baslat.sh / Voltran calistirici.
