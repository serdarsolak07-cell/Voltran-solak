const state = {
  view: "library",
  query: "",
  skills: [],
  selected: null,
  tab: "read",
  overview: null,
  draft: "",
};

const CLIENT_ID = "local-skills";

const main = document.querySelector("#main");
const toast = document.querySelector("#toast");

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function errorText(error) {
  const extra = error.payload?.validation?.errors?.join(" · ");
  return extra ? `${error.message}: ${extra}` : error.message;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 2400);
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: { "content-type": "application/json", ...(options.headers ?? {}) },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "İstek başarısız");
    error.payload = data;
    throw error;
  }
  return data;
}

function chip(text, kind = "") {
  return `<span class="chip ${kind}">${escapeHtml(text)}</span>`;
}

function validationChips(validation) {
  if (!validation) return "";
  if (!validation.valid) return chip("geçersiz", "bad");
  if (validation.warnings?.length) return chip("uyarı var", "warn");
  return chip("geçerli", "good");
}

function messages(validation) {
  if (!validation) return "";
  const lines = [
    ...(validation.errors ?? []).map((item) => `<li class="bad">${escapeHtml(item)}</li>`),
    ...(validation.warnings ?? []).map((item) => `<li class="warn">${escapeHtml(item)}</li>`),
  ];
  return lines.length ? `<ul class="messages">${lines.join("")}</ul>` : "";
}

function renderConnection() {
  const o = state.overview;
  if (!o) {
    main.innerHTML = `<p class="lede">Yükleniyor</p>`;
    return;
  }
  const pretty = (value) => (typeof value === "string" ? value : JSON.stringify(value, null, 2));
  const server = o.server;
  const httpBlocks = server.enabled
    ? [
        {
          id: "http-url",
          title: "HTTP adresi · başka sistemden",
          hint: "Bu adresi ve token'ı verdiğiniz sistem MCP istemcisine yazar; kurulum gerekmez.",
          text: server.primaryUrl,
        },
        {
          id: "http-token",
          title: "Bearer token",
          hint: "Authorization: Bearer başlığında kullanılır.",
          text: server.token,
        },
        {
          id: "http-json",
          title: "HTTP istemci tanımı",
          hint: "Streamable HTTP destekleyen istemciler için.",
          text: pretty({
            mcpServers: {
              [CLIENT_ID]: {
                type: "http",
                url: server.primaryUrl,
                headers: { Authorization: `Bearer ${server.token}` },
              },
            },
          }),
          lang: "json",
        },
        {
          id: "http-bridge",
          title: "stdio köprüsü · mcp-remote",
          hint: "Yalnız stdio konuşan istemciler bu komutla bağlanır.",
          text: `npx -y mcp-remote ${server.primaryUrl} --header "Authorization: Bearer ${server.token}"`,
          lang: "bash",
        },
        ...(server.urls.length > 1
          ? [
              {
                id: "http-all",
                title: "Tüm arayüz adresleri",
                hint: "Makine birden fazla ağdaysa hangisinin erişilebilir olduğunu deneyin.",
                text: server.urls.join("\n"),
              },
            ]
          : []),
      ]
    : [];
  const blocks = [
    {
      id: "launcher",
      title: "Başlatıcı komut",
      hint: "MCP istemcisi bu dosyayı çalıştırır. Yolu başka bir makinede farklı olacaksa oradaki yolu verin.",
      text: o.launcher,
    },
    {
      id: "cursor",
      title: "Cursor · ~/.cursor/mcp.json",
      hint: "mcpServers altına ekleyin.",
      text: pretty(o.snippets.cursor),
      lang: "json",
    },
    {
      id: "claudedesktop",
      title: "Claude Desktop · claude_desktop_config.json",
      hint: "Ayarlar → Developer → Edit Config.",
      text: pretty(o.snippets.claudeDesktop),
      lang: "json",
    },
    {
      id: "claudecode",
      title: "Claude Code · terminal",
      hint: "Tek satır, kabukta çalıştırın.",
      text: o.snippets.claudeCli,
      lang: "bash",
    },
    {
      id: "opencode",
      title: "OpenCode · ~/.config/opencode/opencode.json",
      hint: "mcp.servers altına ekleyin.",
      text: pretty(o.snippets.opencode),
      lang: "json",
    },
    {
      id: "generic",
      title: "Genel stdio tanımı",
      hint: "Kendi istemciniz için alanlar.",
      text: pretty(o.snippets.generic),
      lang: "json",
    },
  ];

  const httpPanel = server.enabled
    ? httpBlocks
        .map(
          (block) => `<section class="panel">
            <div class="row" style="justify-content: space-between;">
              <h3>${escapeHtml(block.title)}</h3>
              <button type="button" class="ghost" data-copy="${block.id}">Kopyala</button>
            </div>
            <p class="note">${escapeHtml(block.hint)}</p>
            <div class="snippet"><pre data-copytext="${block.id}">${escapeHtml(block.text)}</pre></div>
          </section>`
        )
        .join("")
    : `<section class="panel">
        <h3>HTTP adresi kapalı</h3>
        <p class="lede">Başka bir sistemin ağdan bağlanması için HTTP sunucusunu açın. Kapalıyken yalnız bu bilgisayardaki istemciler stdio ile bağlanır.</p>
        <div class="actions"><button type="button" class="primary" data-view="settings">Ayarlara git</button></div>
      </section>`;

  main.innerHTML = `
    <div class="top"><div><h1>Bağlantı</h1><p class="lede">Bu sunucuyu başka bir sisteme tanıtmak için aşağıdaki tanımı kopyalayın. Aynı makinede stdio komutu, ağdan gelen istemciler için token'lı HTTP adresi kullanılır.</p></div></div>
    <div class="settings">
      ${httpPanel}
      ${blocks
        .map(
          (block) => `<section class="panel">
            <div class="row" style="justify-content: space-between;">
              <h3>${escapeHtml(block.title)}</h3>
              <button type="button" class="ghost" data-copy="${block.id}">Kopyala</button>
            </div>
            <p class="note">${escapeHtml(block.hint)}</p>
            <div class="snippet"><pre data-copytext="${block.id}">${escapeHtml(block.text)}</pre></div>
          </section>`
        )
        .join("")}
      <section class="panel">
        <h3>Taşınabilir kurulum</h3>
        <p class="lede">Başka bir bilgisayara bu klasörü kopyalayıp <span class="path">./install.sh</span> çalıştırın. Script yolları kendisi yazar, bu sayfadaki tanımı elle yapıştırmanız gerekmez. Makineler arasında dosya kopyalamak için <span class="path">tools.transfer_files</span> ya da <span class="path">scp -r</span> kullanılabilir.</p>
      </section>
    </div>`;
  state.copyTexts = Object.fromEntries([...httpBlocks, ...blocks].map((block) => [block.id, block.text]));
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    area.remove();
    return ok;
  }
}

function renderLibrary() {
  const rows = state.skills.length
    ? state.skills
        .map((skill) => {
          const selected = state.selected?.name === skill.name ? "is-selected" : "";
          return `<button type="button" class="skill-row ${selected}" data-skill="${escapeHtml(skill.name)}">
            <strong>${escapeHtml(skill.name)}</strong>
            <span>${escapeHtml(skill.description || "Açıklama yok")}</span>
          </button>`;
        })
        .join("")
    : `<div class="empty">Bu aramaya uyan beceri yok.</div>`;

  const detail = state.selected ? renderDetail() : renderWelcome();
  main.innerHTML = `
    <div class="top">
      <div>
        <h1>Kütüphane</h1>
        <p class="lede">Beceriler diskten okunur. Düzenleme kaydedildiği anda MCP istemcisi bir sonraki çağrıda yeni metni görür.</p>
      </div>
      <input class="search" id="search" value="${escapeHtml(state.query)}" placeholder="Ad veya açıklama ara" />
    </div>
    <div class="workspace">
      <section class="list" aria-label="Beceriler">${rows}</section>
      ${detail}
    </div>`;
  document.querySelector(".skill-row.is-selected")?.scrollIntoView({ block: "nearest" });
  if (state.keepSearchFocus) {
    const input = document.querySelector("#search");
    input.focus();
    const end = input.value.length;
    input.setSelectionRange(end, end);
  }
}

function renderWelcome() {
  const count = state.overview?.skillCount ?? state.skills.length;
  return `<section class="detail">
    <h2>Bir beceri seçin</h2>
    <p class="lede">${count} beceri keşfedildi. Soldan açın ya da yeni bir tane yazın.</p>
    <div class="actions">
      <button type="button" class="primary" id="new-skill">Yeni beceri</button>
    </div>
    <p class="note">Arama, ad ve açıklamadaki kelimelere bakar. Katalog yerel olduğu için gömme modeli yok.</p>
  </section>`;
}

function renderDetail() {
  const skill = state.selected;
  const raw = state.tab === "edit" ? state.draft : skill.raw;
  const body = state.tab === "edit"
    ? `<textarea id="editor">${escapeHtml(raw)}</textarea>`
    : state.tab === "files"
      ? `<div class="actions">${(skill.files ?? []).map((file) => `<button type="button" class="ghost" data-file="${escapeHtml(file)}">${escapeHtml(file)}</button>`).join("") || "<span class='meta'>Ek dosya yok</span>"}</div><pre class="file" id="file-view">${escapeHtml(state.fileText || "Bir dosya seçin.")}</pre>`
      : `<pre class="body-view">${escapeHtml(skill.raw || skill.content || "")}</pre>`;
  return `<section class="detail">
    <div class="chips">
      ${chip(skill.shipped ? "paket" : "yerel")}
      ${validationChips(skill.validation)}
    </div>
    <h2>${escapeHtml(skill.title || skill.name)}</h2>
    <p class="lede">${escapeHtml(skill.description || "")}</p>
    <p class="path">${escapeHtml(skill.path || "")}</p>
    ${messages(skill.validation)}
    <div class="tabs">
      <button type="button" data-tab="read" class="${state.tab === "read" ? "is-active" : ""}">Oku</button>
      <button type="button" data-tab="edit" class="${state.tab === "edit" ? "is-active" : ""}">Düzenle</button>
      <button type="button" data-tab="files" class="${state.tab === "files" ? "is-active" : ""}">Dosyalar</button>
    </div>
    ${body}
    <div class="actions">
      ${state.tab === "edit" ? `<button type="button" class="primary" id="save-skill">Kaydet</button>` : ""}
      <button type="button" class="ghost" id="new-skill">Yeni beceri</button>
      <button type="button" class="danger" id="delete-skill">Sil</button>
    </div>
  </section>`;
}

function renderCreate() {
  const dirs = (state.overview?.directories ?? []).filter((dir) => dir.exists && dir.writable);
  const preferred = dirs.find((dir) => dir.kind !== "proje") ?? dirs[0];
  const options = dirs
    .map((dir) => `<option value="${escapeHtml(dir.path)}" ${dir.path === preferred?.path ? "selected" : ""}>${escapeHtml(dir.path)}</option>`)
    .join("");
  main.innerHTML = `
    <div class="top"><div><h1>Yeni beceri</h1><p class="lede">Ad kebab-case olmalı. Açıklamada ne zaman kullanılacağını yazın.</p></div></div>
    <section class="panel settings">
      <label class="field"><span>Ad</span><input id="new-name" type="text" placeholder="ornek-beceri" /></label>
      <label class="field"><span>Açıklama</span><textarea class="short" id="new-description" placeholder="Use when the user asks to ..."></textarea></label>
      <label class="field"><span>Gövde</span><textarea id="new-body">Bu beceri şu işi yapar. Adımları kısa tut.</textarea></label>
      <label class="field"><span>Kayıt dizini</span><select id="new-dir">${options}</select></label>
      <div class="actions">
        <button type="button" class="primary" id="create-skill">Oluştur</button>
        <button type="button" class="ghost" id="cancel-create">Vazgeç</button>
      </div>
    </section>`;
}

function renderSettings() {
  const overview = state.overview;
  if (!overview) {
    main.innerHTML = `<p class="lede">Ayarlar yükleniyor</p>`;
    return;
  }
  const config = overview.config;
  const dirs = overview.directories
    .map((dir) => `<div class="dir"><div><div class="path">${escapeHtml(dir.path)}</div><div class="chips">${chip(dir.kind)} ${dir.exists ? chip("var", "good") : chip("yok", "bad")} ${dir.writable ? chip("yazılabilir") : chip("salt okunur")}</div></div></div>`)
    .join("");
  const extras = config.skills.extraDirs
    .map((dir) => `<div class="dir"><span class="path">${escapeHtml(dir)}</span><button type="button" class="ghost" data-remove-dir="${escapeHtml(dir)}">Çıkar</button></div>`)
    .join("");
  const clients = overview.clients
    .map((client) => `<div class="dir"><div><strong>${escapeHtml(client.label)}</strong><div class="path">${escapeHtml(client.path)}</div></div><div class="chips">${client.available ? chip(client.registered ? "kayıtlı" : "kayıt yok", client.registered ? "good" : "warn") : chip("kurulu değil")}</div></div>`)
    .join("");
  const snippet = JSON.stringify(overview.snippets.cursor, null, 2);
  main.innerHTML = `
    <div class="top"><div><h1>Ayarlar</h1><p class="lede">Dizin ve keşif ayarları bu dosyaya yazılır. MCP istemcisi bunları bir sonraki oturumda okur.</p>
        <p class="path">${escapeHtml(overview.configPath)}</p></div></div>
    <div class="settings">
      <section class="panel">
        <h3>Keşif</h3>
        ${dirs || `<p class="meta">Dizin yok</p>`}
        <div class="field"><span>Ek dizin</span><div class="row"><input id="extra-dir" type="text" placeholder="/yol/beceriler" /><button type="button" class="primary" id="add-dir">Ekle</button></div></div>
        ${extras}
        ${toggle("recursive", "İç içe dizinleri tara", "Derinlik 8 ile sınırlı. Gruplanmış beceri klasörleri için açın.", config.skills.recursive)}
        ${toggle("projectDirs", "Proje köklerini ekle", ".claude/skills, .codex/skills, .agents/skills ve skills.", config.skills.projectDirs)}
        ${toggle("noBuiltins", "Paket becerilerini kapat", "Depodaki skills/ klasörünü taramaya dahil etme.", config.skills.noBuiltins)}
        ${toggle("noDefaultDirs", "Varsayılan dizinleri kapat", "~/.claude/skills ve ./skills otomatik eklenmez.", config.skills.noDefaultDirs)}
        ${toggle("compact", "Kısa araç açıklaması", "get_skill açıklamasına tüm beceri listesini yazma.", config.skills.compact)}
        <div class="actions"><button type="button" class="primary" id="save-settings">Ayarları kaydet</button></div>
      </section>
      <section class="panel">
        <h3>Panel</h3>
        <label class="field"><span>Port</span><input id="web-port" type="number" min="1" max="65535" value="${config.web.port}" /></label>
        <p class="note">Panel yalnız bu bilgisayarda, 127.0.0.1 üzerinde dinler. Port değişince ./baslat.sh ile yeniden açın.</p>
      </section>
      <section class="panel">
        <h3>HTTP sunucusu</h3>
        <p class="lede">Açıkken MCP sunucusu ağdan da bağlanır. Her istek Bearer token ister; adres <span class="path">/mcp</span> yolundadır.</p>
        ${toggle("server-enabled", "Ağdan bağlantı", "Kapalıyken yalnız stdio çalışır.", config.server.enabled, "server")}
        <label class="field"><span>Dinlenecek adres</span><input id="server-host" type="text" value="${escapeHtml(config.server.host)}" /></label>
        <label class="field"><span>HTTP portu</span><input id="server-port" type="number" min="1" max="65535" value="${config.server.port}" /></label>
        <label class="field"><span>Token</span><div class="row"><input id="server-token" type="text" value="${escapeHtml(config.server.token)}" /><button type="button" class="ghost" id="regen-token">Yenile</button></div></label>
        <p class="note">Değişiklikler ./baslat.sh ile yürürlüğe girer.</p>
      </section>
      <section class="panel">
        <h3>İstemciler</h3>
        <p class="lede">Kayıt, mevcut ayar dosyasının yanına bir yedek bırakır ve yalnız local-skills girişini yazar.</p>
        ${clients}
        <div class="actions"><button type="button" class="primary" id="register-clients">İstemcilere kaydet</button></div>
        <div class="snippet"><pre>${escapeHtml(snippet)}</pre></div>
        <div class="actions"><button type="button" class="ghost" id="copy-snippet">Cursor kaydını kopyala</button></div>
      </section>
      <section class="panel">
        <h3>Arama</h3>
        <p class="note">Gömme modeli yok. Arama, beceri adı ve açıklamasındaki kelime örtüşmesine bakıyor. Yerel katalog için bu yeterli; modeli indirmeye gerek kalmıyor.</p>
      </section>
    </div>`;
}

function toggle(name, title, help, checked, group = "setting") {
  return `<label class="toggle"><span>${escapeHtml(title)}<small>${escapeHtml(help)}</small></span><input type="checkbox" data-${group}="${name}" ${checked ? "checked" : ""} /></label>`;
}

async function loadOverview() {
  state.overview = await api("/api/overview");
  document.querySelector("#brand-version").textContent = `v${state.overview.version} · :${state.overview.port}`;
  document.querySelector("#rail-status").textContent = `${state.overview.skillCount} beceri · ${state.overview.host}:${state.overview.port}`;
}

async function loadSkills() {
  const data = await api(`/api/skills?q=${encodeURIComponent(state.query)}&limit=500`);
  state.skills = data.skills;
}

async function openSkill(name) {
  state.selected = await api(`/api/skills/${encodeURIComponent(name)}`);
  state.draft = state.selected.raw || "";
  state.fileText = "";
  state.view = "library";
  history.replaceState(null, "", `#/beceri/${encodeURIComponent(name)}`);
  render();
}

function render() {
  document.querySelectorAll(".nav button").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.view === state.view);
  });
  if (state.view === "settings") renderSettings();
  else if (state.view === "connection") renderConnection();
  else if (state.view === "create") renderCreate();
  else renderLibrary();
}

function syncHash() {
  const next = state.view === "settings" ? "#/ayarlar"
    : state.view === "connection" ? "#/baglanti"
    : state.view === "create" ? "#/yeni"
    : "#/kutuphane";
  if (location.hash !== next) history.replaceState(null, "", next);
}

document.querySelector(".nav").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  state.view = button.dataset.view;
  syncHash();
  render();
});

document.querySelector("#theme-toggle").addEventListener("click", (event) => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.setItem("local-skills-theme", next);
  event.currentTarget.textContent = next === "dark" ? "Açık tema" : "Koyu tema";
});

main.addEventListener("input", (event) => {
  if (event.target.id === "search") {
    state.query = event.target.value;
    clearTimeout(main.searchTimer);
    main.searchTimer = setTimeout(async () => {
      state.keepSearchFocus = true;
      await loadSkills();
      render();
      state.keepSearchFocus = false;
    }, 160);
  }
  if (event.target.id === "editor") state.draft = event.target.value;
});

main.addEventListener("click", async (event) => {
  const skillButton = event.target.closest("[data-skill]");
  if (skillButton) {
    await openSkill(skillButton.dataset.skill);
    return;
  }
  const tab = event.target.closest("[data-tab]");
  if (tab) {
    state.tab = tab.dataset.tab;
    if (state.tab === "edit") state.draft = state.selected.raw || "";
    render();
    return;
  }
  if (event.target.id === "new-skill") {
    state.view = "create";
    render();
    return;
  }
  if (event.target.id === "cancel-create") {
    state.view = "library";
    render();
    return;
  }
  if (event.target.id === "create-skill") {
    try {
      const created = await api("/api/skills", {
        method: "POST",
        body: JSON.stringify({
          name: document.querySelector("#new-name").value.trim(),
          description: document.querySelector("#new-description").value.trim(),
          body: document.querySelector("#new-body").value,
          targetDir: document.querySelector("#new-dir").value,
        }),
      });
      showToast("Beceri oluşturuldu");
      await loadOverview();
      await loadSkills();
      state.selected = created;
      state.view = "library";
      state.tab = "read";
      render();
    } catch (error) {
      showToast(errorText(error));
    }
    return;
  }
  if (event.target.id === "save-skill") {
    try {
      state.selected = await api(`/api/skills/${encodeURIComponent(state.selected.name)}`, {
        method: "PUT",
        body: JSON.stringify({ raw: state.draft }),
      });
      state.draft = state.selected.raw;
      showToast("Kaydedildi");
      await loadSkills();
      render();
    } catch (error) {
      showToast(errorText(error));
    }
    return;
  }
  if (event.target.id === "delete-skill") {
    const name = state.selected.name;
    const warning = state.selected.shipped ? "Bu paketle gelen bir beceri. " : "";
    if (!confirm(`${warning}${name} silinsin mi?`)) return;
    await api(`/api/skills/${encodeURIComponent(name)}`, { method: "DELETE" });
    state.selected = null;
    await loadOverview();
    await loadSkills();
    showToast("Silindi");
    render();
    return;
  }
  const copyButton = event.target.closest("[data-copy]");
  if (copyButton) {
    const text = state.copyTexts?.[copyButton.dataset.copy] ?? "";
    const ok = await copyText(text);
    showToast(ok ? "Kopyalandı" : "Kopyalanamadı");
    return;
  }
  const fileButton = event.target.closest("[data-file]");
  if (fileButton) {
    const file = await api(`/api/skills/${encodeURIComponent(state.selected.name)}/file?path=${encodeURIComponent(fileButton.dataset.file)}`);
    state.fileText = file.content;
    render();
    return;
  }
  if (event.target.id === "add-dir") {
    const value = document.querySelector("#extra-dir").value.trim();
    if (!value) return;
    state.overview.config.skills.extraDirs = [...new Set([...state.overview.config.skills.extraDirs, value])];
    render();
    return;
  }
  const remove = event.target.closest("[data-remove-dir]");
  if (remove) {
    state.overview.config.skills.extraDirs = state.overview.config.skills.extraDirs.filter((dir) => dir !== remove.dataset.removeDir);
    render();
    return;
  }
  if (event.target.id === "save-settings") {
    const skills = { ...state.overview.config.skills };
    document.querySelectorAll("[data-setting]").forEach((input) => {
      skills[input.dataset.setting] = input.checked;
    });
    const port = Number(document.querySelector("#web-port").value);
    const enabled = document.querySelector('[data-server="server-enabled"]').checked;
    const server = {
      enabled,
      host: document.querySelector("#server-host").value.trim(),
      port: Number(document.querySelector("#server-port").value),
      token: document.querySelector("#server-token").value.trim(),
    };
    try {
      const saved = await api("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ web: { port }, server, skills }),
      });
      showToast(saved.restartRequired ? "Kaydedildi. Port için ./baslat.sh gerekir." : "Ayarlar kaydedildi");
      await loadOverview();
      await loadSkills();
      render();
    } catch (error) {
      showToast(error.message);
    }
    return;
  }
  if (event.target.id === "regen-token") {
    try {
      const result = await api("/api/server/token", { method: "POST", body: "{}" });
      document.querySelector("#server-token").value = result.token;
      showToast("Yeni token yazıldı. ./baslat.sh ile uygulayın.");
    } catch (error) {
      showToast(errorText(error));
    }
    return;
  }
  if (event.target.id === "register-clients") {
    try {
      const result = await api("/api/clients/register", { method: "POST", body: "{}" });
      const names = result.updated.map((item) => item.id).join(", ") || "yok";
      showToast(`Kaydedildi: ${names}`);
      await loadOverview();
      render();
    } catch (error) {
      showToast(error.message);
    }
    return;
  }
  if (event.target.id === "copy-snippet") {
    await navigator.clipboard.writeText(JSON.stringify(state.overview.snippets.cursor, null, 2));
    showToast("Kopyalandı");
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "/" && document.activeElement?.tagName !== "INPUT" && document.activeElement?.tagName !== "TEXTAREA") {
    event.preventDefault();
    state.view = "library";
    state.keepSearchFocus = true;
    render();
    state.keepSearchFocus = false;
  }
});

const skillHash = location.hash.match(/^#\/beceri\/([^/]+)$/);
if (location.hash === "#/ayarlar") state.view = "settings";
if (location.hash === "#/baglanti") state.view = "connection";
if (location.hash === "#/yeni") state.view = "create";
if (skillHash) state.pendingSkill = decodeURIComponent(skillHash[1]);

const savedTheme = localStorage.getItem("local-skills-theme");
if (savedTheme === "light" || savedTheme === "dark") {
  document.documentElement.dataset.theme = savedTheme;
  document.querySelector("#theme-toggle").textContent = savedTheme === "dark" ? "Açık tema" : "Koyu tema";
}

Promise.all([loadOverview(), loadSkills()])
  .then(async () => {
    if (state.pendingSkill) {
      await openSkill(state.pendingSkill);
      return;
    }
    syncHash();
    render();
  })
  .catch((error) => {
    main.innerHTML = `<section class="panel"><h1>Panel açılamadı</h1><p>${escapeHtml(error.message)}</p></section>`;
  });
