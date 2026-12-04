/* film mcp — UI logic */

const I18N = {
  en: {
    "doc.title": "film mcp — personal film search server",
    "brand.tagline": "search films and other titles on your own sources",
    "status.connecting": "connecting",
    "status.error": "server error",
    "status.sources": "{count} source(s) · v{version}",
    "lang.group": "Language",
    "btn.config": "MCP setup",
    "btn.theme": "Switch theme",
    "add.title": "Add a source",
    "add.name": "Site name",
    "add.name.ph": "e.g. JustWatch TR",
    "add.url": "Site URL",
    "add.advanced": "Advanced: search URL and notes",
    "add.template": "Search URL (optional)",
    "add.template.hint": "Leave empty to detect it from the site form. {query} is replaced with the search term.",
    "add.notes": "Notes",
    "add.notes.ph": "e.g. mainly English subtitles",
    "add.render": "Does the site load with JavaScript?",
    "add.render.auto": "Automatic (render with Chrome if needed)",
    "add.render.always": "Always render",
    "add.render.never": "Never render (HTTP only)",
    "add.submit": "Add source and detect",
    "add.detecting": "Detecting search URL…",
    "sources.title": "Sources",
    "sources.count": "{count} site(s)",
    "sources.empty.title": "No sources yet",
    "sources.empty.body": "Add a site URL; the search address is detected automatically.",
    "search.title": "Search",
    "search.meta": "on your saved sites",
    "search.meta.done": "{sites} site(s), {total} result(s) · {ms} ms",
    "search.ph": "Film, series, or title — e.g. The Matrix",
    "search.btn": "Search",
    "ready.title": "Ready to search",
    "ready.body": "All registered sites are searched in parallel, and results are grouped by site.",
    "ready.ex1": "Chat: \"Search for Matrix on my saved sites\"",
    "ready.ex2": "Chat: \"Save this site as FilmKey: https://filmkey.org\"",
    "ready.ex3": "Chat: \"Open result 3\"",
    "footer.data": "Data is stored locally:",
    "footer.note": "It only searches the sites you add; it does not use an external search engine.",
    "modal.title": "MCP server setup",
    "modal.close": "Close",
    "modal.intro": "To use this server in a chat client (Claude Desktop, Capy, Cursor, and similar), add the following block to your config file.",
    "modal.stdio": "stdio (recommended — works even if the web UI is closed)",
    "modal.http": "HTTP (while the web UI is running)",
    "modal.examples_h": "Example chat commands",
    "modal.examples": "Save this site as FilmKey: https://filmkey.org\nSearch for Matrix on my saved sites\nShow results grouped by site\nOpen the first result",
    "badge.ready": "search ready",
    "badge.missing": "no search URL",
    "badge.off": "off",
    "badge.empty": "no results",
    "badge.error": "error",
    "action.toggle": "Enable/disable",
    "action.detect": "Rediscover search URL",
    "action.edit": "Edit",
    "action.delete": "Delete",
    "edit.name": "Name",
    "edit.url": "URL",
    "edit.template": "Search URL",
    "edit.notes": "Notes",
    "edit.save": "Save",
    "edit.cancel": "Cancel",
    "presets.label": "Presets:",
    "results.none.title": "No results",
    "results.none.body": "No matches for \"{query}\" on the registered sites.",
    "results.none.hint": "If the site loads with JavaScript, edit the source and try \"Always render\".",
    "results.bar": "{total} result(s) · {ms} ms",
    "results.group": "{count} result(s) · {ms} ms",
    "results.rendered": " · JS render",
    "results.search_page": "search page",
    "results.open": "Open",
    "results.copy": "Copy link",
    "results.problems": "{count} site(s) had a problem or no results",
    "results.searching": "Searching…",
    "toast.request_failed": "Request failed ({status})",
    "toast.added_ready": "{name} added · search URL is ready{confidence}",
    "toast.confidence": " (confidence {value}%)",
    "toast.added_missing": "{name} was added but no search URL was found: {note}",
    "toast.preset_added": "{name} added",
    "toast.updated": "Source updated",
    "toast.deleted": "{name} deleted",
    "toast.delete_confirm": "Delete the source \"{name}\"?",
    "toast.detect_ok": "Search URL: {url}",
    "toast.detect_fail": "Not found: {note}",
    "toast.opened": "Opened in the browser",
    "toast.open_failed": "Could not open the browser; copying the link",
    "toast.copied": "Link copied",
    "toast.disconnected": "Could not reach the server: {error}",
  },
  tr: {
    "doc.title": "film mcp — kişisel film arama sunucusu",
    "brand.tagline": "kendi kaynaklarında film ve içerik arama sunucusu",
    "status.connecting": "bağlanıyor",
    "status.error": "sunucu hatası",
    "status.sources": "{count} kaynak · v{version}",
    "lang.group": "Dil",
    "btn.config": "MCP ayarı",
    "btn.theme": "Tema değiştir",
    "add.title": "Kaynak ekle",
    "add.name": "Site adı",
    "add.name.ph": "örn. JustWatch TR",
    "add.url": "Site adresi",
    "add.advanced": "Gelişmiş: arama adresi ve not",
    "add.template": "Arama adresi (isteğe bağlı)",
    "add.template.hint": "Boş bırakırsan formdan otomatik bulunur. {query} yerine arama kelimesi yazılır.",
    "add.notes": "Not",
    "add.notes.ph": "örn. Türkçe dublaj ağırlıklı",
    "add.render": "Site JavaScript ile mi yükleniyor?",
    "add.render.auto": "Otomatik (gerekirse Chrome ile render)",
    "add.render.always": "Her zaman render et",
    "add.render.never": "Asla render etme (sadece HTTP)",
    "add.submit": "Kaynağı ekle ve ara",
    "add.detecting": "Arama adresi bulunuyor…",
    "sources.title": "Kaynaklar",
    "sources.count": "{count} site",
    "sources.empty.title": "Henüz kaynak yok",
    "sources.empty.body": "Bir site adresi ekleyin; arama adresi otomatik bulunur.",
    "search.title": "Arama",
    "search.meta": "kayıtlı sitelerde",
    "search.meta.done": "{sites} sitede {total} sonuç · {ms} ms",
    "search.ph": "Film, dizi veya içerik adı — örn. The Matrix",
    "search.btn": "Ara",
    "ready.title": "Aramaya hazır",
    "ready.body": "Kayıtlı sitelerin tümünde paralel arama yapılır, sonuçlar site bazında listelenir.",
    "ready.ex1": "Sohbet: \"Kayıtlı sitelerimde Matrix filmini ara\"",
    "ready.ex2": "Sohbet: \"Bu siteyi FilmKey ismiyle kaydet: https://filmkey.org\"",
    "ready.ex3": "Sohbet: \"3. sonucu aç\"",
    "footer.data": "Veriler yerelde:",
    "footer.note": "Yalnızca eklediğiniz sitelerde arar, dış arama motoru kullanmaz.",
    "modal.title": "MCP sunucu ayarı",
    "modal.close": "Kapat",
    "modal.intro": "Sohbette (Claude Desktop, Capy, Cursor vb.) bu sunucuyu kullanmak için ayar dosyanıza aşağıdaki bloğu ekleyin.",
    "modal.stdio": "stdio (önerilen — web arayüzü açık olmasa da çalışır)",
    "modal.http": "HTTP (web arayüzü açıkken)",
    "modal.examples_h": "Sohbette örnek komutlar",
    "modal.examples": "Bu siteyi FilmKey ismiyle kaydet: https://filmkey.org\nKayıtlı sitelerimde Matrix filmini ara\nSonuçları site bazında göster\nİlk sonucu aç",
    "badge.ready": "arama hazır",
    "badge.missing": "arama adresi yok",
    "badge.off": "kapalı",
    "badge.empty": "sonuç yok",
    "badge.error": "hata",
    "action.toggle": "Aktif/pasif",
    "action.detect": "Arama adresini yeniden bul",
    "action.edit": "Düzenle",
    "action.delete": "Sil",
    "edit.name": "Ad",
    "edit.url": "Adres",
    "edit.template": "Arama adresi",
    "edit.notes": "Not",
    "edit.save": "Kaydet",
    "edit.cancel": "Vazgeç",
    "presets.label": "Hazır:",
    "results.none.title": "Sonuç çıkmadı",
    "results.none.body": "\"{query}\" için kayıtlı sitelerde eşleşme bulunamadı.",
    "results.none.hint": "Site JavaScript ile yükleniyorsa kaynağı düzenleyip \"her zaman render et\" seçeneğini deneyin.",
    "results.bar": "{total} sonuç · {ms} ms",
    "results.group": "{count} sonuç · {ms} ms",
    "results.rendered": " · JS render",
    "results.search_page": "arama sayfası",
    "results.open": "Aç",
    "results.copy": "Linki kopyala",
    "results.problems": "{count} sitede sorun / sonuç yok",
    "results.searching": "Aranıyor…",
    "toast.request_failed": "İstek başarısız ({status})",
    "toast.added_ready": "{name} eklendi · arama adresi hazır{confidence}",
    "toast.confidence": " (güven {value}%)",
    "toast.added_missing": "{name} eklendi ama arama adresi bulunamadı: {note}",
    "toast.preset_added": "{name} eklendi",
    "toast.updated": "Kaynak güncellendi",
    "toast.deleted": "{name} silindi",
    "toast.delete_confirm": "\"{name}\" kaynağı silinsin mi?",
    "toast.detect_ok": "Arama adresi: {url}",
    "toast.detect_fail": "Bulunamadı: {note}",
    "toast.opened": "Tarayıcıda açıldı",
    "toast.open_failed": "Tarayıcı açılamadı, link kopyalanıyor",
    "toast.copied": "Link kopyalandı",
    "toast.disconnected": "Sunucuya bağlanılamadı: {error}",
  },
};

const state = {
  sites: [],
  presets: [],
  lastSearch: null,
  selected: new Set(),
  query: "",
  searching: false,
  editing: null,
  mcp: null,
  language: "en",
  lastResults: null,
  serverLanguage: "en",
};

const $ = (selector, root = document) => root.querySelector(selector);

function parseLang(value) {
  if (!value) return null;
  const code = String(value).trim().toLowerCase().replace("-", "_").split("_")[0];
  return code === "en" || code === "tr" ? code : null;
}

function detectInitialLanguage() {
  const fromUrl = parseLang(new URLSearchParams(location.search).get("lang"));
  if (fromUrl) return fromUrl;
  const saved = parseLang(localStorage.getItem("film-mcp-lang"));
  if (saved) return saved;
  return parseLang(navigator.language) || "en";
}

state.language = detectInitialLanguage();

function t(key, vars) {
  const table = I18N[state.language] || I18N.en;
  let text = table[key] || I18N.en[key] || key;
  if (vars) {
    for (const [name, value] of Object.entries(vars)) {
      text = text.replaceAll(`{${name}}`, String(value ?? ""));
    }
  }
  return text;
}

function setLanguage(lang, persist = true) {
  const next = parseLang(lang) || "en";
  state.language = next;
  document.documentElement.lang = next;
  if (persist) localStorage.setItem("film-mcp-lang", next);
  applyStaticI18n();
  renderSites();
  renderPresets();
  renderFilters();
  renderConfig();
  if (state.lastResults) renderResults(state.lastResults);
  if (state.mcp) {
    $("#server-text").textContent = t("status.sources", {
      count: state.sites.length,
      version: state.mcp.version || "",
    });
  }
}

function applyStaticI18n() {
  document.title = t("doc.title");
  for (const el of document.querySelectorAll("[data-i18n]")) {
    el.textContent = t(el.dataset.i18n);
  }
  for (const el of document.querySelectorAll("[data-i18n-placeholder]")) {
    el.setAttribute("placeholder", t(el.dataset.i18nPlaceholder));
  }
  for (const el of document.querySelectorAll("[data-i18n-title]")) {
    el.setAttribute("title", t(el.dataset.i18nTitle));
  }
  for (const el of document.querySelectorAll("[data-i18n-aria]")) {
    el.setAttribute("aria-label", t(el.dataset.i18nAria));
  }
  for (const btn of document.querySelectorAll("[data-set-lang]")) {
    btn.setAttribute("aria-pressed", btn.dataset.setLang === state.language ? "true" : "false");
  }
}

const AVATAR_COLORS = [
  "linear-gradient(140deg,#7c6cff,#5b4bdd)",
  "linear-gradient(140deg,#35d6c7,#0f9e91)",
  "linear-gradient(140deg,#f59e0b,#d97706)",
  "linear-gradient(140deg,#f472b6,#be185d)",
  "linear-gradient(140deg,#38bdf8,#0369a1)",
  "linear-gradient(140deg,#a3e635,#4d7c0f)",
];

function avatarColor(name) {
  let sum = 0;
  for (const char of name) sum += char.charCodeAt(0);
  return AVATAR_COLORS[sum % AVATAR_COLORS.length];
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[char]));
}

function foldText(value) {
  return String(value ?? "")
    .replaceAll("ı", "i").replaceAll("İ", "i").replaceAll("ş", "s").replaceAll("Ş", "s")
    .replaceAll("ğ", "g").replaceAll("Ğ", "g").replaceAll("ü", "u").replaceAll("Ü", "u")
    .replaceAll("ö", "o").replaceAll("Ö", "o").replaceAll("ç", "c").replaceAll("Ç", "c")
    .toLowerCase();
}

function highlight(title, query) {
  const safe = escapeHtml(title);
  if (!query) return safe;
  const tokens = foldText(query).split(/[^a-z0-9]+/).filter((token) => token.length > 2);
  if (!tokens.length) return safe;
  const pattern = new RegExp(`(${tokens.map((token) => token.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  return safe.replace(pattern, "<mark>$1</mark>");
}

function toast(message, kind = "info", ttl = 4200) {
  const box = document.createElement("div");
  box.className = `toast ${kind}`;
  box.textContent = message;
  $("#toasts").append(box);
  setTimeout(() => box.remove(), ttl);
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", "X-Film-MCP-Language": state.language, ...(options.headers || {}) };
  const response = await fetch(path, { ...options, headers });
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!response.ok) {
    throw new Error((data && data.detail) || t("toast.request_failed", { status: response.status }));
  }
  return data;
}

function siteBadges(site) {
  const badges = [];
  if (site.search_template) {
    badges.push(`<span class="badge ok">${escapeHtml(t("badge.ready"))}</span>`);
  } else {
    badges.push(`<span class="badge warn">${escapeHtml(t("badge.missing"))}</span>`);
  }
  if (site.render_js === true) badges.push(`<span class="badge js">JS</span>`);
  if (!site.enabled) badges.push(`<span class="badge">${escapeHtml(t("badge.off"))}</span>`);
  if (site.last_status && site.last_status !== "ok") {
    const label = site.last_status === "empty" ? t("badge.empty") : t("badge.error");
    badges.push(`<span class="badge bad">${escapeHtml(label)}</span>`);
  }
  return badges.join("");
}

function renderSites() {
  const list = $("#site-list");
  const sites = state.sites;
  $("#sites-count").textContent = t("sources.count", { count: sites.length });
  $("#sites-empty").hidden = sites.length > 0;

  list.innerHTML = sites.map((site) => {
    const initial = escapeHtml((site.name || "?").trim().slice(0, 1).toUpperCase());
    const editing = state.editing === site.id;
    return `
      <div class="site" data-id="${site.id}">
        <div class="avatar" style="background:${avatarColor(site.name)}">${initial}</div>
        <div class="site-main">
          <div class="site-name"><span class="name-text">${escapeHtml(site.name)}</span>${siteBadges(site)}</div>
          <div class="site-meta">
            <span class="host">${escapeHtml(site.host || site.url)}</span>
            ${site.search_template ? `<span class="tmpl" title="${escapeHtml(site.search_template)}">${escapeHtml(site.search_template).slice(0, 46)}</span>` : ""}
          </div>
        </div>
        <div class="site-actions">
          <button class="switch" role="switch" aria-checked="${site.enabled ? "true" : "false"}" data-action="toggle" title="${escapeHtml(t("action.toggle"))}"></button>
          <button class="icon-btn" data-action="detect" title="${escapeHtml(t("action.detect"))}">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M20 11A8 8 0 0 0 6.3 6.3L4 8.5"/><path d="M4 4v4.5h4.5"/><path d="M4 13a8 8 0 0 0 13.7 4.7L20 15.5"/><path d="M20 20v-4.5h-4.5"/></svg>
          </button>
          <button class="icon-btn" data-action="edit" title="${escapeHtml(t("action.edit"))}">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 20h4l10-10-4-4L4 16v4Z"/><path d="M14 6l4 4"/></svg>
          </button>
          <button class="icon-btn danger" data-action="delete" title="${escapeHtml(t("action.delete"))}">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M5 7h14M9 7V5h6v2M7 7l1 13h8l1-13"/></svg>
          </button>
        </div>
        ${editing ? siteEditMarkup(site) : ""}
      </div>`;
  }).join("");
}

function siteEditMarkup(site) {
  return `
    <div class="site-edit" data-id="${site.id}">
      <div class="field" style="margin:0">
        <label>${escapeHtml(t("edit.name"))}</label>
        <input class="input" data-field="name" value="${escapeHtml(site.name)}" />
      </div>
      <div class="field" style="margin:0">
        <label>${escapeHtml(t("edit.url"))}</label>
        <input class="input" data-field="url" value="${escapeHtml(site.url)}" />
      </div>
      <div class="field" style="margin:0">
        <label>${escapeHtml(t("edit.template"))}</label>
        <input class="input" data-field="search_template" value="${escapeHtml(site.search_template || "")}" placeholder="https://site.com/search?q={query}" />
      </div>
      <div class="field" style="margin:0">
        <label>${escapeHtml(t("edit.notes"))}</label>
        <input class="input" data-field="notes" value="${escapeHtml(site.notes || "")}" />
      </div>
      <div class="row">
        <button class="btn small" data-action="save">${escapeHtml(t("edit.save"))}</button>
        <button class="btn small subtle" data-action="cancel">${escapeHtml(t("edit.cancel"))}</button>
      </div>
    </div>`;
}

function renderFilters() {
  const box = $("#filters");
  if (!state.sites.length) {
    box.innerHTML = "";
    return;
  }
  box.innerHTML = state.sites.map((site) => {
    const active = state.selected.size === 0 || state.selected.has(site.id);
    return `<button type="button" class="filter-chip" data-id="${site.id}" aria-pressed="${active}">
      ${active && state.selected.size > 0 ? '<span class="tick">✓</span>' : ""}${escapeHtml(site.name)}
    </button>`;
  }).join("");
}

function renderPresets() {
  const box = $("#presets");
  const missing = state.presets.filter((preset) => !preset.added).slice(0, 5);
  if (!missing.length) {
    box.innerHTML = "";
    return;
  }
  box.innerHTML = `<span style="font-size:11.5px;color:var(--faint);align-self:center">${escapeHtml(t("presets.label"))}</span>` +
    missing.map((preset) => `<button type="button" class="chip" data-key="${preset.key}" title="${escapeHtml(preset.notes || "")}"><span class="plus">+</span>${escapeHtml(preset.name)}</button>`).join("");
}

function renderResults(payload) {
  const box = $("#results");
  state.lastResults = payload;
  if (!payload) {
    box.innerHTML = `
      <div class="empty">
        <h3>${escapeHtml(t("ready.title"))}</h3>
        <p>${escapeHtml(t("ready.body"))}</p>
        <div class="examples">
          <code>${escapeHtml(t("ready.ex1"))}</code>
          <code>${escapeHtml(t("ready.ex2"))}</code>
          <code>${escapeHtml(t("ready.ex3"))}</code>
        </div>
      </div>`;
    return;
  }

  const ok = payload.sites.filter((site) => site.status === "ok" && site.results.length);
  const problems = payload.sites.filter((site) => site.status !== "ok" || !site.results.length);

  $("#search-meta").textContent = t("search.meta.done", {
    sites: payload.sites.length,
    total: payload.total,
    ms: payload.elapsed_ms,
  });

  if (!payload.total) {
    box.innerHTML = `
      <div class="empty">
        <h3>${escapeHtml(t("results.none.title"))}</h3>
        <p>${escapeHtml(t("results.none.body", { query: payload.query }))}</p>
        <p style="margin-top:8px">${escapeHtml(t("results.none.hint"))}</p>
      </div>` + problemsMarkup(problems);
    return;
  }

  let html = `<div class="result-bar"><span>${escapeHtml(payload.query)}</span><span class="spacer"></span><span>${escapeHtml(t("results.bar", { total: payload.total, ms: payload.elapsed_ms }))}</span></div>`;

  for (const site of ok) {
    html += `<div class="group">
      <div class="group-head">
        <span class="gname">${escapeHtml(site.site)}</span>
        <span class="gmeta">${escapeHtml(t("results.group", { count: site.results.length, ms: site.elapsed_ms }))}${site.rendered ? escapeHtml(t("results.rendered")) : ""}</span>
        <span class="spacer"></span>
        <button class="ghost small" data-open-search="${escapeHtml(site.search_url || "")}">${escapeHtml(t("results.search_page"))}</button>
      </div>`;
    for (const result of site.results) {
      html += resultMarkup(result, payload.query);
    }
    html += `</div>`;
  }

  html += problemsMarkup(problems);
  box.innerHTML = html;
}

function resultMarkup(result, query) {
  const tags = [];
  if (result.year) tags.push(`<span class="tag year">${escapeHtml(result.year)}</span>`);
  for (const quality of (result.quality || []).slice(0, 3)) tags.push(`<span class="tag">${escapeHtml(quality)}</span>`);
  if (result.episode) tags.push(`<span class="tag">${escapeHtml(result.episode)}</span>`);
  const path = (() => {
    try {
      const url = new URL(result.url);
      return `${url.hostname}${url.pathname}`;
    } catch {
      return result.url;
    }
  })();

  return `<div class="result">
    <span class="idx">${result.index ?? ""}</span>
    <div class="result-main">
      <div class="result-title"><span class="t">${highlight(result.title, query)}</span>${tags.join("")}</div>
      <div class="result-url" title="${escapeHtml(result.url)}">${escapeHtml(path).slice(0, 90)}</div>
    </div>
    <div class="result-actions">
      <button class="btn small" data-open="${escapeHtml(result.url)}">${escapeHtml(t("results.open"))}</button>
      <button class="icon-btn" data-copy="${escapeHtml(result.url)}" title="${escapeHtml(t("results.copy"))}">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M15 5H6a2 2 0 0 0-2 2v9"/></svg>
      </button>
    </div>
  </div>`;
}

function problemsMarkup(problems) {
  if (!problems.length) return "";
  const rows = problems.map((site) => `<div class="problem"><b>${escapeHtml(site.site)}</b> — ${escapeHtml(site.message || site.status)}</div>`).join("");
  return `<details class="problems" ${problems.length === 1 ? "open" : ""}>
    <summary>${escapeHtml(t("results.problems", { count: problems.length }))}</summary>
    ${rows}
  </details>`;
}

function renderSkeleton() {
  $("#results").innerHTML = `
    <div class="result-bar"><span>${escapeHtml(t("results.searching"))}</span><span class="spacer"></span><span class="spinner"></span></div>
    ${Array.from({ length: 5 }).map(() => '<div class="skeleton"></div>').join("")}`;
}

async function loadState() {
  const data = await api("/api/state");
  state.sites = data.sites;
  state.presets = data.presets;
  state.mcp = { ...data.mcp, version: data.version };
  state.lastSearch = data.last_search;
  state.serverLanguage = parseLang(data.language) || "en";
  if (!localStorage.getItem("film-mcp-lang") && !new URLSearchParams(location.search).get("lang")) {
    state.language = state.serverLanguage;
  }
  for (const id of [...state.selected]) {
    if (!state.sites.some((site) => site.id === id)) state.selected.delete(id);
  }
  $("#data-file").textContent = data.mcp.data_file.replace(/^.*\/data\//, "data/");
  applyStaticI18n();
  $("#server-text").textContent = t("status.sources", { count: data.sites.length, version: data.version });
  renderSites();
  renderPresets();
  renderFilters();
  renderConfig();
}

function renderConfig() {
  const python = (state.mcp && state.mcp.python) || ".venv/bin/python";
  const stdio = JSON.stringify(
    { mcpServers: { "film-arama": { command: python, args: ["-m", "film_mcp"], env: { FILM_MCP_LANGUAGE: state.language } } } },
    null,
    2,
  );
  $("#cfg-stdio").textContent = stdio;
  $("#cfg-http").textContent = JSON.stringify(
    { mcpServers: { "film-arama": { url: `${location.origin}/mcp` } } },
    null,
    2,
  );
  $("#cfg-examples").textContent = t("modal.examples");
}

async function addSite(form) {
  const button = $("#add-btn");
  const renderValue = form.render_js.value;
  const payload = {
    name: form.name.value.trim(),
    url: form.url.value.trim(),
    notes: form.notes.value.trim(),
    search_template: form.search_template.value.trim() || null,
    render_js: renderValue === "always" ? true : renderValue === "never" ? false : null,
  };
  if (!payload.name || !payload.url) return;

  button.disabled = true;
  button.innerHTML = `<span class="spinner"></span> ${escapeHtml(t("add.detecting"))}`;
  try {
    const data = await api("/api/sites", { method: "POST", body: JSON.stringify(payload) });
    await loadState();
    const detection = data.detection || {};
    if (data.site.search_template) {
      const confidence = detection.confidence ? t("toast.confidence", { value: detection.confidence }) : "";
      toast(t("toast.added_ready", { name: data.site.name, confidence }), "ok");
    } else {
      toast(t("toast.added_missing", { name: data.site.name, note: detection.note || "" }), "err", 8000);
    }
    form.reset();
  } catch (error) {
    toast(error.message, "err", 7000);
  } finally {
    button.disabled = false;
    button.textContent = t("add.submit");
  }
}

async function runSearch(query) {
  if (!query.trim() || state.searching) return;
  const sites = state.selected.size ? [...state.selected] : null;
  state.query = query;
  state.searching = true;
  renderSkeleton();
  $("#search-btn").disabled = true;
  try {
    const data = await api("/api/search", {
      method: "POST",
      body: JSON.stringify({ query, sites, limit_per_site: 6 }),
    });
    await loadState();
    renderResults(data);
  } catch (error) {
    toast(error.message, "err", 7000);
    renderResults(null);
  } finally {
    state.searching = false;
    $("#search-btn").disabled = false;
  }
}

async function openUrl(url) {
  if (!url) return;
  try {
    const data = await api("/api/open", { method: "POST", body: JSON.stringify({ url }) });
    toast(data.opened ? t("toast.opened") : t("toast.open_failed"), data.opened ? "ok" : "err");
    if (!data.opened) await copyText(url);
  } catch (error) {
    toast(error.message, "err");
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast(t("toast.copied"), "ok", 2200);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
    toast(t("toast.copied"), "ok", 2200);
  }
}

async function patchSite(id, fields) {
  try {
    await api(`/api/sites/${id}`, { method: "PATCH", body: JSON.stringify(fields) });
    await loadState();
    return true;
  } catch (error) {
    toast(error.message, "err");
    return false;
  }
}

document.addEventListener("click", async (event) => {
  const langBtn = event.target.closest("[data-set-lang]");
  if (langBtn) {
    setLanguage(langBtn.dataset.setLang);
    return;
  }

  const target = event.target.closest("[data-action], [data-open], [data-copy], [data-open-search], .filter-chip, .chip[data-key]");
  if (!target) return;

  if (target.matches(".filter-chip")) {
    const id = target.dataset.id;
    if (state.selected.size === 0) {
      for (const site of state.sites) if (site.id !== id) state.selected.add(site.id);
    } else if (state.selected.has(id)) {
      state.selected.delete(id);
    } else {
      state.selected.add(id);
    }
    if (state.selected.size === state.sites.length) state.selected.clear();
    renderFilters();
    return;
  }

  if (target.matches(".chip[data-key]")) {
    const preset = state.presets.find((item) => item.key === target.dataset.key);
    if (!preset) return;
    target.disabled = true;
    try {
      await api("/api/sites", {
        method: "POST",
        body: JSON.stringify({
          name: preset.name,
          url: preset.url,
          search_template: preset.search_template || null,
          notes: preset.notes || "",
          render_js: preset.render_js === true ? true : null,
        }),
      });
      await loadState();
      toast(t("toast.preset_added", { name: preset.name }), "ok");
    } catch (error) {
      toast(error.message, "err");
    } finally {
      target.disabled = false;
    }
    return;
  }

  if (target.dataset.open) {
    openUrl(target.dataset.open);
    return;
  }
  if (target.dataset.copy) {
    copyText(target.dataset.copy);
    return;
  }
  if (target.dataset.openSearch) {
    openUrl(target.dataset.openSearch);
    return;
  }

  const site = target.closest(".site");
  const id = site ? site.dataset.id : null;
  if (!id) return;

  switch (target.dataset.action) {
    case "toggle": {
      const current = state.sites.find((item) => item.id === id);
      await patchSite(id, { enabled: !current.enabled });
      break;
    }
    case "detect": {
      target.innerHTML = '<span class="spinner" style="border-color:rgba(255,255,255,.2);border-top-color:var(--accent)"></span>';
      try {
        const data = await api(`/api/sites/${id}/detect`, { method: "POST" });
        await loadState();
        toast(
          data.site.search_template ? t("toast.detect_ok", { url: data.site.search_template }) : t("toast.detect_fail", { note: data.detection.note || "" }),
          data.site.search_template ? "ok" : "err",
          6000,
        );
      } catch (error) {
        toast(error.message, "err");
      }
      break;
    }
    case "edit":
      state.editing = state.editing === id ? null : id;
      renderSites();
      break;
    case "cancel":
      state.editing = null;
      renderSites();
      break;
    case "save": {
      const editor = site.querySelector(".site-edit");
      const fields = {};
      for (const input of editor.querySelectorAll("[data-field]")) {
        fields[input.dataset.field] = input.value.trim();
      }
      if (!fields.search_template) fields.search_template = "";
      const ok = await patchSite(id, fields);
      if (ok) {
        state.editing = null;
        renderSites();
        toast(t("toast.updated"), "ok");
      }
      break;
    }
    case "delete": {
      const current = state.sites.find((item) => item.id === id);
      if (!current) return;
      if (!confirm(t("toast.delete_confirm", { name: current.name }))) return;
      try {
        await api(`/api/sites/${id}`, { method: "DELETE" });
        await loadState();
        toast(t("toast.deleted", { name: current.name }), "ok");
      } catch (error) {
        toast(error.message, "err");
      }
      break;
    }
    default:
      break;
  }
});

$("#add-form").addEventListener("submit", (event) => {
  event.preventDefault();
  addSite(event.currentTarget);
});

$("#search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  runSearch($("#q").value);
});

$("#btn-config").addEventListener("click", () => {
  $("#config-modal").hidden = false;
});

$("#btn-close-modal").addEventListener("click", () => {
  $("#config-modal").hidden = true;
});

$("#config-modal").addEventListener("click", (event) => {
  if (event.target.id === "config-modal") event.currentTarget.hidden = true;
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    $("#config-modal").hidden = true;
    if (state.editing) {
      state.editing = null;
      renderSites();
    }
  }
  if (event.key === "/" && document.activeElement.tagName !== "INPUT") {
    event.preventDefault();
    $("#q").focus();
  }
});

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("film-mcp-theme", theme);
}

$("#btn-theme").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  applyTheme(next);
});

const savedTheme = localStorage.getItem("film-mcp-theme");
if (savedTheme === "light" || savedTheme === "dark") {
  document.documentElement.dataset.theme = savedTheme;
}

applyStaticI18n();

loadState()
  .then(() => {
    const initial = new URLSearchParams(location.search).get("q");
    if (initial && initial.trim()) {
      $("#q").value = initial;
      runSearch(initial);
    }
  })
  .catch((error) => {
    $("#server-pill").classList.add("off");
    $("#server-text").textContent = t("status.error");
    toast(t("toast.disconnected", { error: error.message }), "err", 8000);
  });
