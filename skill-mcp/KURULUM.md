# Kurulum

Bu klasörü başka bir bilgisayara kopyalayın ve çalıştırın:

```bash
./install.sh
```

Script sudo istemez. Node 22 yoksa resmi Node ikilisini `.tools/node` içine indirir, bağımlılıkları kurar, sunucuyu derler, paneli açar ve kuruluysa şu istemcilere MCP kaydı yazar:

- Cursor (`~/.cursor/mcp.json`)
- Claude Code (`~/.claude.json`)
- OpenCode (`~/.config/opencode/opencode.json`)

Kayıt yalnız `local-skills` girişini değiştirir. İlk yazımdan önce dosyanın yanına `.bak-local-skills` yedeği bırakır.

## Beceri kataloğu

`skills/` klasöründe 88 beceri var: projenin kendi 3 becerisi ve `Claude-BugHunter-main/skills` içinden alınan 85 güvenlik becerisi (`hunt-*`, `*-attack`, `recon-*`, `triage-*` ve metodoloji dosyaları).

Kurulum sırasında `scripts/normalize-skills.mjs` çalışır: beceri açıklamalarındaki `<` ve `>` karakterlerini `&lt;` / `&gt;` biçimine çevirir. Metin aynı kalır, frontmatter doğrulamadan geçer. Yeni beceriler ekleyip `./install.sh` komutunu yeniden çalıştırmak yeterli; `node scripts/normalize-skills.mjs` tek başına da çalışır.

Panel hem bu klasörü hem `~/.claude/skills` klasörünü okur. Kendi becerilerinde `validate_skill` "Unexpected frontmatter key" diyorsa, o anahtar standart dışıdır.

## HTTP sunucusu

Panelin **Bağlantı** sekmesi başka bir sisteme verilecek adresi hazır gösterir. Yeni kurulumda kapalı gelir; **Ayarlar → HTTP sunucusu** bölümünden açılır.

- Adres: `http://<makine-ip>:3922/mcp` (Streamable HTTP)
- Yetki: `Authorization: Bearer <token>`; token `config.json` içindeki `server.token` alanında durur, panelden yenilenebilir.
- Token yoksa veya yanlışsa istek 401 döner. `/health` tokendan muaftır.

Streamable HTTP desteklemeyen istemciler `npx -y mcp-remote <adres> --header "Authorization: Bearer <token>"` köprüsüyle bağlanır. Panel bu komutu da kopyalanabilir verir.

HTTP dinleyicisi panelden ayrı bir portta çalışır ve `server.host` ile `server.port` ayarlarına uyar. Varsayılan `0.0.0.0:3922`, yani yerel ağdan erişilebilir.

## Günlük kullanım
```bash
./baslat.sh    # panel. Ekran varsa tarayıcıyı da açar
./durdur.sh
```

Panel adresi varsayılan olarak `http://127.0.0.1:3921`. Port doluysa bir sonrakine geçer ve `config.json` içine yazar.

Uygulama menüsünde **Yerel Beceriler** kaydı da oluşur.

## Panel

- Kütüphane: arama, okuma, düzenleme, yeni beceri, silme
- Ayarlar: ek dizinler, keşif bayrakları, port, istemci kaydı, kopyalanabilir MCP parçası

Ayarlar `config.json` dosyasına yazılır. MCP istemcisi `scripts/mcp.sh` üzerinden bağlanır ve bu dosyayı her oturumda okur. Kayıtlı bir istemcinin yeni ayarı görmesi için o oturumun yeniden açılması gerekir.

Arama, beceri adı ve açıklamasındaki kelimelere bakar. Katalog yerel ve küçük olduğu için gömme modeli kurulmaz.
