const $ = (id) => document.getElementById(id);
const state = {
  sessionId: null,
  searchId: null,
  sessions: [],
  channels: [],
  settings: null,
  customSources: [],
  results: [],
  filter: null,
  sort: "score",
  editingSourceId: null,
};

/* ---------------- basics ---------------- */
async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) throw new Error((await res.text()) || res.statusText);
  return res.json();
}
const escapeHtml = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let toastTimer = null;
function toast(text) {
  const el = $("toast");
  el.textContent = text;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
}

function addBubble(role, text) {
  const el = document.createElement("div");
  el.className = `bubble ${role}`;
  el.textContent = text;
  $("log").appendChild(el);
  $("log").scrollTop = $("log").scrollHeight;
  return el;
}

/* ---------------- theme ---------------- */
function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $("themeToggle").textContent = theme === "dark" ? "Açık temaya geç" : "Koyu temaya geç";
  localStorage.setItem("aramaajan.theme", theme);
}
$("themeToggle").onclick = () =>
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");

/* ---------------- models & health ---------------- */
async function refreshModels() {
  const data = await api("/api/models");
  const previous = $("modelSelect").value;
  $("modelSelect").innerHTML = data.models
    .map((m) => `<option value="${escapeHtml(m.id)}" ${m.ready ? "" : "disabled"}>${escapeHtml(m.label)}</option>`)
    .join("");
  const ready = data.models.find((m) => m.ready);
  if (previous && [...$("modelSelect").options].some((o) => o.value === previous && !o.disabled)) {
    $("modelSelect").value = previous;
  } else if (ready) {
    $("modelSelect").value = ready.id;
  }
}

async function refreshHealth() {
  try {
    const h = await api("/api/health");
    const enabled = Object.values(h.settings?.sources || {}).filter(Boolean).length + (h.custom_sources || 0);
    const rows = [];
    rows.push(
      `<div class="row"><span class="dot ${h.deepseek.configured ? "ok" : "bad"}"></span>
       DeepSeek ${h.deepseek.configured ? "hazır" : "anahtarı yok"}</div>`
    );
    rows.push(
      `<div class="row"><span class="dot ${h.ollama.ok ? "ok" : "bad"}"></span>
       Ollama ${h.ollama.ok ? `${h.ollama.model_count} model` : "kapalı"}</div>`
    );
    rows.push(
      `<div class="row"><span class="dot ${h.github_token ? "ok" : ""}"></span>
       GitHub ${h.github_token ? "token var" : "anonim kota"}</div>`
    );
    rows.push(`<div class="row muted">${enabled} kaynak açık · DS ${h.memory?.deepseek?.memories || 0} / OL ${h.memory?.ollama?.memories || 0} hafıza</div>`);
    $("health").innerHTML = rows.join("");
    $("sourcePill").textContent = `${enabled} kaynak açık`;
    $("brandSub").textContent = `${h.channels?.length || 0} yerleşik kaynak · akıllı sıralama`;
  } catch (err) {
    $("health").innerHTML = `<div class="row"><span class="dot bad"></span>Sağlık bilgisi alınamadı</div>`;
  }
}

/* ---------------- sessions ---------------- */
async function refreshSessions() {
  const data = await api("/api/sessions");
  state.sessions = data.sessions || [];
  renderSessions();
}

function renderSessions() {
  const q = ($("sessionFilter").value || "").toLowerCase();
  $("clearFilter").classList.toggle("hidden", !q);
  const rows = state.sessions.filter((s) => !q || (s.title || s.id).toLowerCase().includes(q));
  $("sessions").innerHTML = rows.length
    ? rows
        .map(
          (s) =>
            `<button data-id="${s.id}" class="${s.id === state.sessionId ? "active" : ""}">${escapeHtml(
              s.title || s.id
            )}</button>`
        )
        .join("")
    : `<div class="muted" style="padding:6px 9px">Sohbet yok</div>`;
  $("sessions").querySelectorAll("button[data-id]").forEach((b) => {
    b.onclick = () => loadSession(b.dataset.id);
  });
}

async function loadSession(id) {
  state.sessionId = id;
  const data = await api(`/api/sessions/${id}/messages`);
  $("log").innerHTML = "";
  for (const m of data.messages || []) addBubble(m.role, m.content);
  $("chatTitle").textContent = state.sessions.find((s) => s.id === id)?.title || "Sohbet";
  await renderSessions();
}

async function newChat() {
  const s = await api("/api/sessions", { method: "POST" });
  state.sessionId = s.session_id;
  state.searchId = null;
  state.results = [];
  state.filter = null;
  $("log").innerHTML = "";
  $("progress").innerHTML = "";
  renderResults({ results: [] });
  $("chatTitle").textContent = "AramaAjan";
  addBubble("system", "Yeni sohbet. İsteğini yaz, istersen doğrudan Sitelerde ara.");
  await refreshSessions();
}

/* ---------------- graph progress ---------------- */
const SPECIAL_LABELS = {
  ingest: "Hazırlık",
  intent: "Niyet",
  clarify: "Netleştirme",
  merge_rank: "Sıralama",
  persist: "Kayıt",
  respond: "Yanıt",
  gguf_resolve: "GGUF",
  gguf_pull: "GGUF indirme",
};
const progressState = new Map();

function channelLabel(id) {
  if (SPECIAL_LABELS[id]) return SPECIAL_LABELS[id];
  if (id.startsWith("custom:")) {
    const src = state.customSources.find((s) => `custom:${s.id}` === id);
    return src?.name || "Özel";
  }
  return state.channels.find((c) => c.id === id)?.label || id;
}

function resetProgress() {
  progressState.clear();
  $("progress").innerHTML = "";
}

function pushProgress(node, status, payload) {
  if (status === "start" && !progressState.has(node)) {
    progressState.set(node, { status: "start", count: null });
  } else if (status === "retry") {
    progressState.set(node, { status: "start", count: null });
  } else {
    progressState.set(node, { status, count: payload?.count ?? null });
  }
  const chips = [];
  for (const [id, value] of progressState) {
    const cls = value.status === "ok" ? "ok" : value.status === "error" ? "error" : "start";
    const count = value.count != null ? `<span class="count">${value.count}</span>` : "…";
    chips.push(`<span class="p-chip ${cls}">${escapeHtml(channelLabel(id))} ${count}</span>`);
  }
  $("progress").innerHTML = chips.join("");
}

/* ---------------- results ---------------- */
function itemPopularity(item) {
  return Number(item.stars || item.downloads || item.likes || item.score || 0);
}

function sourceLabel(sourceId) {
  if (String(sourceId || "").startsWith("custom:")) {
    const src = state.customSources.find((s) => `custom:${s.id}` === sourceId.split(":")[1]);
    return src?.name || "Özel";
  }
  return state.channels.find((c) => c.id === sourceId)?.label || sourceId || "?";
}

function renderResults(payload) {
  if (payload?.results) state.results = payload.results;
  if (payload?.search_id) state.searchId = payload.search_id;

  const results = state.results || [];
  $("resultMeta").textContent = results.length ? `${results.length} kayıt` : "";

  const sources = [...new Set(results.map((r) => r.source))];
  const chips = [`<button class="chip ${state.filter ? "" : "active"}" data-src="">Tümü</button>`]
    .concat(
      sources.map((s) => {
        const n = results.filter((r) => r.source === s).length;
        return `<button class="chip ${state.filter === s ? "active" : ""}" data-src="${escapeHtml(s)}">${escapeHtml(
          sourceLabel(s)
        )} · ${n}</button>`;
      })
    )
    .join("");
  $("sourceFilters").innerHTML = results.length ? chips : "";
  $("sourceFilters").querySelectorAll(".chip").forEach((chip) => {
    chip.onclick = () => {
      state.filter = chip.dataset.src || null;
      renderResults({});
    };
  });

  let rows = results.filter((r) => !state.filter || r.source === state.filter);
  if (state.sort === "stars") rows = [...rows].sort((a, b) => itemPopularity(b) - itemPopularity(a));
  if (state.sort === "title") rows = [...rows].sort((a, b) => String(a.title || "").localeCompare(String(b.title || "")));
  if (!state.sort || state.sort === "score") rows = [...rows].sort((a, b) => (b.score || 0) - (a.score || 0));

  if (!rows.length) {
    $("results").innerHTML = `<div class="empty">Sonuçlar burada görünecek.</div>`;
    return;
  }

  $("results").innerHTML = rows
    .map((item, index) => {
      const kindClass = `k-${escapeHtml(item.kind || "web")}`;
      const bits = [];
      if (item.stars) bits.push(`★ ${item.stars}`);
      if (item.downloads) bits.push(`↓ ${Number(item.downloads).toLocaleString("tr")}`);
      if (item.likes) bits.push(`♥ ${item.likes}`);
      if (item.language) bits.push(escapeHtml(item.language));
      if (item.published) bits.push(escapeHtml(item.published));
      if (item.version) bits.push(`v${escapeHtml(item.version)}`);
      return `
      <article class="card" data-index="${index}">
        <div class="head">
          <div>
            <span class="badge ${kindClass}">${escapeHtml(sourceLabel(item.source))}</span>
            <span class="badge">${escapeHtml(item.kind || "")}</span>
          </div>
          <span class="score-pill">${item.score != null ? Number(item.score).toFixed(1) : ""}</span>
        </div>
        <h3>${escapeHtml(item.title || item.id || "")}</h3>
        ${item.summary ? `<p>${escapeHtml(item.summary)}</p>` : ""}
        <a class="url" href="${escapeHtml(item.url || "#")}" target="_blank" rel="noopener">${escapeHtml(item.url || "")}</a>
        <div class="meta">${bits.join(" · ")}</div>
        <div class="row-actions"></div>
      </article>`;
    })
    .join("");

  $("results").querySelectorAll(".card").forEach((card) => {
    const item = rows[Number(card.dataset.index)];
    const actions = card.querySelector(".row-actions");
    const add = (label, cls, handler) => {
      const b = document.createElement("button");
      b.className = `btn tiny ${cls}`;
      b.textContent = label;
      b.onclick = handler;
      actions.appendChild(b);
      return b;
    };
    add("Kopyala", "ghost", async () => {
      try {
        await navigator.clipboard.writeText(item.url || "");
        toast("Link kopyalandı");
      } catch {
        toast("Kopyalanamadı");
      }
    });
    if (item.downloadable) {
      add("İndir", "", () => downloadItem(item, false));
      add("Büyük indir", "ghost", () => downloadItem(item, true));
    }
    if (item.source === "huggingface" || item.source === "hf_datasets") {
      add("İncele", "", () => inspectItem(item));
    }
    if (item.source === "huggingface" && item.kind === "model") {
      add("GGUF çek", "accent", () => pullGguf(item, true));
    }
    const ollamaName = ollamaTarget(item);
    if (ollamaName) add("Ollama'ya ekle", "accent", () => pullOllama(ollamaName));
  });
}

async function downloadItem(item, confirmLarge) {
  addBubble("system", confirmLarge ? "Büyük indirme onaylandı, deneniyor..." : "İndirme başlıyor...");
  try {
    const res = await api("/api/download", {
      method: "POST",
      body: JSON.stringify({ session_id: state.sessionId, item, confirm_large: confirmLarge }),
    });
    if (res.ok) {
      addBubble("assistant", `İndi.\nYol: ${res.path || res.zip}\nYöntem: ${res.method}`);
    } else {
      addBubble(
        "assistant",
        `${res.message || res.error || "İndirilmedi."}\nLink: ${res.url || item.url}` +
          (res.clone_url ? `\nClone: git clone --depth 1 ${res.clone_url}` : "") +
          (res.ollama_hint ? `\n${res.ollama_hint}` : "")
      );
    }
  } catch (err) {
    addBubble("system", String(err));
  }
}

async function inspectItem(item) {
  addBubble("system", "Kart / README okunuyor (ağırlıklar yüklenmez)...");
  try {
    const info = await api("/api/inspect", {
      method: "POST",
      body: JSON.stringify({ session_id: state.sessionId, item }),
    });
    const features = (info.features || []).map((f) => "• " + f).join("\n");
    addBubble("assistant", `${info.title || item.title}\n${info.url || ""}\n${features}`);
  } catch (err) {
    addBubble("system", String(err));
  }
}

function ollamaTarget(item) {
  if (item.source === "ollama_lib" && item.id) return String(item.id).split(":")[0];
  const hint = item.ollama_hint || "";
  const m = hint.match(/ollama pull\s+(\S+)/i);
  return m ? m[1] : "";
}

async function pullGguf(item, pull) {
  addBubble("system", pull ? "GGUF çözülüyor ve Ollama çekimi başlıyor..." : "GGUF varyantı aranıyor...");
  const live = addBubble("assistant", "");
  await readSSE(
    "/api/gguf",
    { session_id: state.sessionId, item, prefer: "Q4_K_M", pull: !!pull },
    (ev) => {
      if (ev.type === "graph" && ev.node === "gguf_pull" && ev.status === "progress") {
        const p = ev.payload || {};
        live.textContent = `${p.status || "indiriliyor"} ${p.percent != null ? p.percent + "%" : ""}`;
      }
      if (ev.type === "final") live.textContent = ev.text || live.textContent;
    }
  );
  await refreshModels();
  await refreshHealth();
}

async function pullOllama(name) {
  addBubble("system", `Ollama pull: ${name}`);
  const live = addBubble("assistant", "");
  const res = await fetch("/api/ollama/pull", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    const parts = buf.split("\n\n");
    buf = parts.pop() || "";
    for (const part of parts) {
      const line = part.replace(/^data:\s*/, "").trim();
      if (!line) continue;
      try {
        const ev = JSON.parse(line);
        if (ev.type === "progress") live.textContent = `${ev.status || "indiriliyor"} ${ev.percent != null ? ev.percent + "%" : ""}`;
        else if (ev.type === "error") live.textContent = ev.text || "pull hatası";
        else if (ev.type === "done") live.textContent = `Eklendi: ${name}`;
      } catch {}
    }
  }
  await refreshModels();
  toast("Model eklendi");
}

/* ---------------- SSE ---------------- */
async function readSSE(url, body, onEvent) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    onEvent({ type: "error", text: await res.text() });
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const parts = buf.split("\n\n");
    buf = parts.pop();
    for (const part of parts) {
      const line = part.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      try {
        onEvent(JSON.parse(line.slice(5).trim()));
      } catch {}
    }
  }
}

/* ---------------- chat & search ---------------- */
async function send(searchNow) {
  const text = $("input").value.trim();
  if (!text && !searchNow) return;
  if (text) {
    addBubble("user", text);
    $("input").value = "";
  }
  resetProgress();
  const live = addBubble("assistant", "");
  let streamed = "";

  await readSSE(
    "/api/chat",
    {
      session_id: state.sessionId,
      message: text || "Hazır olduğum sonuçları getir.",
      model: $("modelSelect").value,
      thinking: $("thinking").checked,
      search_now: !!searchNow,
      deep: $("deepToggle").checked || null,
    },
    (ev) => {
      if (ev.type === "session" && ev.session_id) state.sessionId = ev.session_id;
      if (ev.type === "token" || ev.type === "reasoning") {
        streamed += ev.text || "";
        live.textContent = streamed;
      }
      if (ev.type === "error") live.textContent += `\n[hata] ${ev.text}`;
      if (ev.type === "graph") {
        pushProgress(ev.node, ev.status, ev.payload);
        if (ev.node === "respond" && ev.status === "done" && ev.payload?.results) {
          renderResults(ev.payload);
        }
      }
      if (ev.type === "final" && ev.payload) renderResults(ev.payload);
      if (ev.type === "final" && ev.text && !live.textContent) live.textContent = ev.text;
    }
  );

  if (!live.textContent) live.textContent = searchNow ? "Arama tamamlandı." : "(boş yanıt)";
  if (!state.sessions.some((s) => s.id === state.sessionId)) await refreshSessions();
  else await refreshSessions();
  await refreshHealth();
}

/* ---------------- settings ---------------- */
async function loadSettings() {
  const data = await api("/api/settings");
  state.settings = data.settings;
  state.channels = data.channels || [];
  state.customSources = data.custom_sources || [];
  fillSettingsForm();
  return data;
}

function fillSettingsForm() {
  const s = state.settings || {};
  const setRange = (id, value) => {
    $(id).value = value;
    $(`${id}Out`).textContent = value;
  };
  setRange("resultsPerSource", s.results_per_source ?? 6);
  setRange("totalResults", s.total_results ?? 60);
  setRange("minStars", s.min_stars ?? 0);
  setRange("maxDownload", s.max_auto_download_mb ?? 50);
  setRange("intentTimeout", s.intent_timeout_seconds ?? 15);
  $("autoSearch").checked = !!s.auto_search;
  $("deepSearch").checked = !!s.deep_search;
  $("hideGated").checked = !!s.hide_gated;
  $("mcpEnabled").checked = s.mcp_enabled !== false;
  $("a2aEnabled").checked = s.a2a_enabled !== false;
  $("publicBaseUrl").value = s.public_base_url || "";
  $("mcpToken").value = s.mcp_auth_token || "";
  $("deepToggle").checked = !!s.deep_search;
  renderSourceGrid();
  renderCustomList();
}

function renderSourceGrid() {
  if (!state.channels.length) {
    $("sourceGrid").innerHTML = `<div class="muted">Kaynak listesi yüklenemedi.</div>`;
    return;
  }
  $("sourceGrid").innerHTML = state.channels
    .map((c) => {
      const checked = state.settings?.sources?.[c.id] ? "checked" : "";
      return `
      <div class="source-item">
        <div>
          <div class="name">${escapeHtml(c.label)}</div>
          <div class="desc">${escapeHtml(c.description)}</div>
          <div class="group">${escapeHtml(c.group)}</div>
        </div>
        <label class="switch"><input type="checkbox" data-channel="${c.id}" ${checked} /><span></span></label>
      </div>`;
    })
    .join("");
}

function renderCustomList() {
  const list = state.customSources || [];
  $("csCountMeta").textContent = list.length ? `${list.length} kaynak` : "henüz yok";
  if (!list.length) {
    $("customList").innerHTML = `<div class="empty">Kendi API'ni, RSS beslemeni veya bir HTML arama sayfasını ekleyebilirsin.</div>`;
    return;
  }
  $("customList").innerHTML = list
    .map(
      (s) => `
    <div class="custom-item" data-id="${escapeHtml(s.id)}">
      <div>
        <div class="name">${escapeHtml(s.name)}</div>
        <div class="meta">${escapeHtml(s.driver)} · ${escapeHtml(s.url_template).slice(0, 70)}…</div>
      </div>
      <div class="actions">
        <label class="switch"><input type="checkbox" data-custom-toggle="${escapeHtml(s.id)}" ${
        s.enabled ? "checked" : ""
      } /><span></span></label>
        <button class="btn tiny ghost" data-edit="${escapeHtml(s.id)}">Düzenle</button>
        <button class="btn tiny ghost" data-delete="${escapeHtml(s.id)}">Sil</button>
      </div>
    </div>`
    )
    .join("");

  $("customList").querySelectorAll("[data-delete]").forEach((b) => {
    b.onclick = async () => {
      const res = await api(`/api/sources/custom/${b.dataset.delete}`, { method: "DELETE" });
      state.customSources = res.custom_sources || [];
      renderCustomList();
      toast("Kaynak silindi");
    };
  });
  $("customList").querySelectorAll("[data-custom-toggle]").forEach((input) => {
    input.onchange = async () => {
      const src = state.customSources.find((s) => s.id === input.dataset.customToggle);
      if (!src) return;
      const res = await api(`/api/sources/custom/${src.id}`, {
        method: "PUT",
        body: JSON.stringify({ ...src, enabled: input.checked }),
      });
      state.customSources = res.custom_sources || [];
      toast(input.checked ? "Kaynak açıldı" : "Kaynak kapatıldı");
    };
  });
  $("customList").querySelectorAll("[data-edit]").forEach((b) => {
    b.onclick = () => {
      const src = state.customSources.find((s) => s.id === b.dataset.edit);
      if (!src) return;
      state.editingSourceId = src.id;
      $("csName").value = src.name || "";
      $("csDriver").value = src.driver || "json";
      $("csUrl").value = src.url_template || "";
      $("csItems").value = src.items_path || "";
      $("csTitle").value = src.title_path || "";
      $("csUrlField").value = src.url_path || "";
      $("csSummary").value = src.summary_path || "";
      $("csLimit").value = src.limit || 5;
      $("csSave").textContent = "Kaynağı güncelle";
      $("csStatus").textContent = "Düzenleme modu";
      syncJsonFields();
    };
  });
}

function customPayload() {
  return {
    id: state.editingSourceId || undefined,
    name: $("csName").value.trim(),
    driver: $("csDriver").value,
    url_template: $("csUrl").value.trim(),
    items_path: $("csItems").value.trim(),
    title_path: $("csTitle").value.trim(),
    url_path: $("csUrlField").value.trim(),
    summary_path: $("csSummary").value.trim(),
    limit: Number($("csLimit").value) || 5,
    enabled: true,
  };
}

function syncJsonFields() {
  const isJson = $("csDriver").value === "json";
  document.querySelectorAll(".json-only").forEach((el) => el.classList.toggle("hidden", !isJson));
}

async function testCustomSource() {
  $("csStatus").textContent = "Test ediliyor…";
  $("csPreview").innerHTML = "";
  try {
    const res = await api("/api/sources/custom/test", {
      method: "POST",
      body: JSON.stringify({ ...customPayload(), query: $("csTestQuery").value || "llama" }),
    });
    if (!res.ok) {
      $("csStatus").textContent = res.error || "Test başarısız";
      return;
    }
    $("csStatus").textContent = `${res.count} sonuç`;
    $("csPreview").innerHTML = res.items
      .map(
        (it) => `<div class="item"><a href="${escapeHtml(it.url)}" target="_blank" rel="noopener">${escapeHtml(
          it.title
        )}</a><div class="muted">${escapeHtml(it.summary || "")}</div></div>`
      )
      .join("");
  } catch (err) {
    $("csStatus").textContent = String(err);
  }
}

async function saveCustomSource() {
  const payload = customPayload();
  try {
    const res = await api("/api/sources/custom", { method: "POST", body: JSON.stringify(payload) });
    state.customSources = res.custom_sources || [];
    renderCustomList();
    $("csStatus").textContent = state.editingSourceId ? "Güncellendi" : "Eklendi";
    state.editingSourceId = null;
    $("csSave").textContent = "Kaynağı ekle";
    $("csPreview").innerHTML = "";
    toast("Özel kaynak kaydedildi");
  } catch (err) {
    $("csStatus").textContent = String(err);
  }
}

async function saveSettings() {
  $("saveStatus").textContent = "Kaydediliyor…";
  const sources = {};
  document.querySelectorAll("[data-channel]").forEach((input) => {
    sources[input.dataset.channel] = input.checked;
  });
  const payload = {
    results_per_source: Number($("resultsPerSource").value),
    total_results: Number($("totalResults").value),
    min_stars: Number($("minStars").value),
    deep_search: $("deepSearch").checked,
    auto_search: $("autoSearch").checked,
    hide_gated: $("hideGated").checked,
    max_auto_download_mb: Number($("maxDownload").value),
    intent_timeout_seconds: Number($("intentTimeout").value),
    mcp_enabled: $("mcpEnabled").checked,
    a2a_enabled: $("a2aEnabled").checked,
    public_base_url: $("publicBaseUrl").value.trim(),
    mcp_auth_token: $("mcpToken").value.trim(),
    sources,
  };
  try {
    const res = await api("/api/settings", { method: "PUT", body: JSON.stringify(payload) });
    state.settings = res.settings;
    $("saveStatus").textContent = "Kaydedildi";
    $("deepToggle").checked = !!res.settings.deep_search;
    await refreshHealth();
    await refreshProtocols();
    setTimeout(() => ($("saveStatus").textContent = ""), 1800);
  } catch (err) {
    $("saveStatus").textContent = String(err);
  }
}

/* ---------------- MCP / A2A ---------------- */
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast("Kopyalandı");
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
    toast("Kopyalandı");
  }
}

function renderProtocols(info) {
  const status = info.status || {};
  const mcpStatus = status.mcp || {};
  const a2aStatus = status.a2a || {};
  $("protocolStatus").textContent =
    `MCP ${mcpStatus.enabled ? "açık" : "kapalı"} · ${(mcpStatus.tools || []).length} araç · ` +
    `A2A ${a2aStatus.enabled ? "açık" : "kapalı"}`;

  const endpoints = [
    ["MCP uç noktası", info.mcp.url, info.mcp.enabled],
    ["A2A uç noktası", info.a2a.endpoint, info.a2a.enabled],
    ["Ajan kartı", info.a2a.agent_card, info.a2a.enabled],
    ["Ajan kartı (eski yol)", info.a2a.agent_card_legacy, info.a2a.enabled],
  ];
  $("endpointList").innerHTML = endpoints
    .map(
      ([label, value, on]) => `
      <div class="endpoint">
        <div class="info">
          <div class="label">${escapeHtml(label)}</div>
          <div class="value ${on ? "" : "off"}">${escapeHtml(value)}</div>
        </div>
        <button class="btn tiny" data-copy="${escapeHtml(value)}" ${on ? "" : "disabled"}>Kopyala</button>
      </div>`
    )
    .join("");

  const snippets = [
    ["mcp-remote (URL ile bağlan)", info.clients.mcp_remote],
    ["Claude Desktop · mcp-remote", JSON.stringify(info.clients.claude_desktop, null, 2)],
    ["Claude Desktop · stdio", JSON.stringify(info.clients.claude_desktop_stdio, null, 2)],
    ["stdio komutu", info.clients.stdio_command],
    ["curl · initialize", info.clients.curl_initialize],
    ["curl · arama aracı", info.clients.curl_search],
    ["curl · A2A mesajı", info.clients.a2a_curl],
  ];
  $("snippetList").innerHTML = snippets
    .map(
      ([label, body]) => `
      <div class="snippet">
        <div class="head">
          <strong>${escapeHtml(label)}</strong>
          <button class="btn tiny" data-copy="${escapeHtml(body)}">Kopyala</button>
        </div>
        <pre>${escapeHtml(body)}</pre>
      </div>`
    )
    .join("");

  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.onclick = () => copyText(button.dataset.copy);
  });
}

async function refreshProtocols() {
  try {
    const info = await api("/api/protocols");
    renderProtocols(info);
  } catch (err) {
    $("protocolStatus").textContent = "bağlantı bilgisi alınamadı";
  }
}

/* ---------------- wiring ---------------- */
$("composer").addEventListener("submit", (e) => {
  e.preventDefault();
  send(false);
});
$("searchBtn").onclick = () => send(true);
$("newChat").onclick = newChat;
$("input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    send(false);
  }
});
$("scanOllama").onclick = async () => {
  await refreshModels();
  await refreshHealth();
  toast("Ollama listesi yenilendi");
};
$("sessionFilter").addEventListener("input", renderSessions);
$("clearFilter").onclick = () => {
  $("sessionFilter").value = "";
  renderSessions();
};
$("sortSelect").onchange = () => {
  state.sort = $("sortSelect").value;
  renderResults({});
};

$("openSettings").onclick = openSettings;
$("topSettings").onclick = openSettings;
$("closeSettings").onclick = closeSettings;
$("cancelSettings").onclick = closeSettings;
$("saveSettings").onclick = saveSettings;
$("resetSettings").onclick = async () => {
  const res = await api("/api/settings/reset", { method: "POST" });
  state.settings = res.settings;
  fillSettingsForm();
  $("saveStatus").textContent = "Varsayılanlara dönüldü";
  await refreshHealth();
};
$("settingsTabs").querySelectorAll(".tab").forEach((tab) => {
  tab.onclick = () => {
    $("settingsTabs").querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    document.querySelectorAll("[data-panel]").forEach((p) => {
      p.classList.toggle("active", p.dataset.panel === tab.dataset.tab);
    });
  };
});
$("allSourcesOn").onclick = () => {
  document.querySelectorAll("[data-channel]").forEach((i) => (i.checked = true));
};
$("allSourcesOff").onclick = () => {
  document.querySelectorAll("[data-channel]").forEach((i) => (i.checked = false));
};
$("settingsModal").addEventListener("click", (e) => {
  if (e.target === $("settingsModal")) closeSettings();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("settingsModal").classList.contains("hidden")) closeSettings();
});

["resultsPerSource", "totalResults", "minStars", "maxDownload", "intentTimeout"].forEach((id) => {
  $(id).addEventListener("input", () => {
    $(`${id}Out`).textContent = $(id).value;
  });
});
$("csDriver").addEventListener("change", syncJsonFields);
$("genToken").onclick = () => {
  const token = (crypto.randomUUID() + crypto.randomUUID()).replace(/-/g, "").slice(0, 40);
  $("mcpToken").value = token;
  toast("Anahtar üretildi, kaydetmeyi unutma");
};
$("csTest").onclick = testCustomSource;
$("csSave").onclick = saveCustomSource;

async function openSettings() {
  $("settingsModal").classList.remove("hidden");
  try {
    await loadSettings();
    await refreshProtocols();
    $("saveStatus").textContent = "";
  } catch (err) {
    toast("Ayarlar yüklenemedi: " + err);
  }
}
function closeSettings() {
  $("settingsModal").classList.add("hidden");
  state.editingSourceId = null;
  $("csSave").textContent = "Kaynağı ekle";
}

/* ---------------- boot ---------------- */
(async function init() {
  applyTheme(localStorage.getItem("aramaajan.theme") || "dark");
  try {
    await loadSettings();
    const enabled = Object.values(state.settings?.sources || {}).filter(Boolean).length;
    addBubble(
      "system",
      `Sistem hazır · ${enabled} kaynak açık. Ayarlardan kaynakları, sonuç sayısını ve özel aramaları düzenleyebilirsin.`
    );
  } catch (err) {
    addBubble("system", "Ayarlar okunamadı: " + err);
  }
  await refreshModels();
  await refreshHealth();
  await newChat();
  setInterval(() => {
    refreshModels().catch(() => {});
    refreshHealth().catch(() => {});
  }, 30000);
})();
