# SpecKit Talimat Üretici

Proje fikrini düzgün talimata/şartnameye çeviren MCP sistemi.
Mevcut Spec Kit iskeleti (.grok/skills, .specify) korundu; üstüne MCP sunucusu eklendi.

## Adresler
- Panel (Türkçe): http://127.0.0.1:3939/
- MCP (HTTP JSON-RPC): http://127.0.0.1:3939/mcp
- Sağlık: http://127.0.0.1:3939/saglik
- Sadece localhost'a bağlanır.

## Başlatma
    ./baslat.sh
Stdio MCP isteyen istemci için:
    python3 mcp_sunucu.py --stdio

## Araçlar
- specify: fikir -> spec.md
- clarify: kod öncesi netleştirme soruları -> clarify.md
- plan: teknik plan + boş port önerisi -> plan.md
- tasks: görev listesi -> tasks.md
- talimat_uret: hepsi + ajana verilecek tek parça talimat.md
- proje_listele, bos_port

Üretilenler specs/<proje>/ altına yazılır.

## Dürüst not
Üretim kural tabanlıdır (şablon + anayasa ilkeleri + canlı port kontrolü);
model zekâsı yoktur. Fikri anlayan, soruları fikre göre özelleştiren hâli için
ileride yerel/bulut model bağlanabilir; seçim sahibinindir.
