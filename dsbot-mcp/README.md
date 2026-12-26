# DS Bot Grubu (dsbot-mcp)

Grok Bot grup mantığı: kullanıcı paneldeki 🤖 düğmesinden grup panelini açar,
DS Chief ile konuşur; Chief (yerel Ollama modeli) isteği göreve çevirir ve
Voltran beynine onaylı modda verir. Sonuç grup panelinde görünür.

## Mimari şema

```mermaid
flowchart LR
    U[Serdar] --> P[Voltran Paneli 3950]
    P --> B[🤖 DS Bot butonu<br/>mikrofonun yanında]
    B --> O[Grup Paneli / Overlay]
    O --> K[Köprü 127.0.0.1:3947]
    K --> C[DS Chief<br/>Ollama qwen3.8-27b-heretic:32k]
    C -->|görev, onaylı mod| V[Voltran Beyni 3936/3937]
    V -->|sonuç| O
    K -.->|durum probu| G[DS Bot gateway 127.0.0.1:17830<br/>varsayılan kapalı, token kullanıcıda]
    D[Voltran/ds-bot<br/>yerel kurulum, repoda değil] -.-> G
```

## Çalıştırma
`bash baslat.sh` → http://127.0.0.1:3947/health
MCP: http://127.0.0.1:3947/mcp (ds_durum, ds_grup_oku, ds_grup_gonder)

## Dürüst sınırlar
- DS Bot'un kendisi (Electron uygulaması) Voltran klasörüne yerel kurulur;
  upstream/runtime repoya konmaz. Gateway (17830) varsayılan kapalıdır;
  açmak ve token oluşturmak kullanıcının Settings → Connect → API adımıdır.
- Köprü, gateway kapalıyken Chief görevini yerel Ollama modeliyle üretir.
- Yazma/komut işleri Voltran onay kapısındadır (mod=onayli).
