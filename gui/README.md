# Voltran Solak GUI + Otomatik Kurulum

Masaüstünden çift tıklayınca Voltran Solak **kendi GUI penceresinde** açılır
(tarayıcı sekmesi değil). Panel çalışmıyorsa GUI onu otomatik başlatır
(`http://127.0.0.1:3950`, sadece localhost).

## Kurulum (otomatik)

| Sistem | Komut |
|---|---|
| Linux | `bash gui/setup.sh` |
| macOS (Apple) | `bash gui/setup.sh` |
| Windows | `gui\setup.bat` çift tıkla veya `powershell -ExecutionPolicy Bypass -File gui\setup.ps1` |

Kurulum şunları yapar:
1. `gui/.venv` sanal ortamı + `pywebview` (GUI motoru) ve `Pillow` yükler.
   Yüklenemezse GUI, Chrome/Edge `--app` penceresine düşer; o da yoksa tarayıcı.
2. Logo dosyalarını üretir: `logo.png`, `logo.ico` (Windows), `logo.icns` (Mac).
3. **Masaüstüne kısayol atar:**
   - Linux: `~/Desktop/Voltran Solak.desktop` (+ uygulama menüsü)
   - Windows: `Masaüstü\Voltran Solak.lnk` (konsolsuz, logolu)
   - macOS: `~/Desktop/Voltran Solak.app` (logolu uygulama paketi)

Gereken tek şey: Python 3.9+. Linux'ta pywebview için sistemde
GTK/WebKit gerekebilir; yoksa app-penceresi yedeği çalışır.

## Kullanım / kontrol

```bash
python3 gui/voltran_solak_gui.py          # GUI'yi aç
python3 gui/voltran_solak_gui.py --check  # panel/motor/logo durumu
python3 gui/install.py --no-venv          # sadece kısayolu yenile
```

Web UI ayrıca her zamanki gibi: `bash panel/baslat.sh` → http://127.0.0.1:3950
Dil: Panel → ⚙ Ayarlar → Genel → Arayüz dili: Türkçe / English.
