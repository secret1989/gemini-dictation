const PROMPT_PROFILES = {
  natural_fa:
    "این فایل صوتی را با نهایت دقت به متن فارسی تبدیل کن. اگر گوینده کلمات یا اصطلاحات انگلیسی هم به کار برد، همان‌ها را درست بنویس. املای فارسی، نیم‌فاصله‌ها (مثل می‌شود، برنامه‌ها، نمی‌کنم) و علائم نگارشی را صحیح رعایت کن. فقط و فقط متن نهایی گفته‌شده را خروجی بده؛ هیچ توضیح اضافه، پیشوند، گیومه یا پاسخی به متن ننویس.",
  formal_fa:
    "این فایل صوتی را به متن فارسی کاملاً رسمی و اداری تبدیل کن. املا، نیم‌فاصله‌ها و علائم نگارشی را دقیق رعایت کن و فقط متن نهایی را برگردان.",
  casual_fa:
    "این فایل صوتی را دقیقاً به فارسی محاوره‌ای تمیز و خوانا (بدون غلط املایی و با علائم نگارشی مناسب) تبدیل کن. فقط متن نهایی را برگردان.",
  kurdish_sorani:
    "ئەم فایلە دەنگییە بە ڕێنووسی ستانداردی کوردی سۆرانی (کوردیی ناوەندی) و بەبێ هیچ هەڵەیەکی ڕێنووسی بنووسەوە. تەنها پیتە ستانداردەکانی کوردی بەکاربهێنە: ئـ، ا، ب، پ، ت، ج، چ، ح، خ، د، ر، ڕ، ز، ژ، س، ش، ع، غ، ف، ڤ، ق، ک، گ، ل، ڵ، م، ن، و، ۆ، وو، هـ، ە، ی، ێ. بەهیچ شێوەیەک پیتی عەرەبی وەک (ك، ي، ى، ة) بەکارمەهێنە؛ لەجیاتیان (ک، ی، ە) بنووسە. ئاگاداری جیاوازیی نێوان (ڕ/ر)، (ڵ/ل)، (ێ/ی)، (ۆ/و)، (ە/هـ) و (وو) بە. ئەگەر قسەکەر وشەی ئینگلیزیی بەکارهێنا، بە ڕێنووسی دروستی ئینگلیزی بینووسە. ئەگەر هەڵەیەک لە قسەکردن یان دەنگەکەدا هەبوو، بەپێی واتای ڕستەکە ڕاستی بکەرەوە. پێش وەڵامدانەوە هەموو دەقەکە بۆ ڕێنووس و خاڵبەندی پێداچوونەوە بکە. ئەگەر قسەکەر بە تەواوی بە فارسی قسەی کرد، بە فارسییەکی دروست بینووسە و تێکەڵی مەکە. تەنها و تەنها دەقە کۆتایییەکە بنووسە؛ هیچ ڕوونکردنەوە، پێشەکی، یان گیومەیەک زیاد مەکە.",
  translate_en:
    "Listen to this audio and translate it accurately into natural English. Output ONLY the final translation.",
};

const PROVIDER_DEFAULTS = {
  gemini: {
    base_url: "https://generativelanguage.googleapis.com/v1beta",
    models: ["gemini-3.5-flash-lite", "gemini-2.5-flash", "gemini-2.5-pro"],
    key_url: "https://aistudio.google.com/apikey",
  },
  groq: {
    base_url: "https://api.groq.com/openai/v1",
    models: ["whisper-large-v3-turbo", "whisper-large-v3"],
    key_url: "https://console.groq.com/keys",
  },
  openai: {
    base_url: "https://api.openai.com/v1",
    models: ["whisper-1", "gpt-4o-transcribe", "gpt-4o-mini-transcribe"],
    key_url: "https://platform.openai.com/api-keys",
  },
  custom: {
    base_url: "http://localhost:8000/v1",
    models: ["whisper-large-v3-turbo"],
    key_url: "",
  },
};

const NUM_BARS = 18;
let ready = false;
let lastHistoryHash = "";
let toastTimer = null;
let providersState = {};
let activeProvider = "gemini";

function showToast(msg, type = "ok") {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `toast show ${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2200);
}

function switchTab(tab) {
  document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${tab}`));
}

function buildWaveform() {
  const wf = document.getElementById("waveform");
  wf.innerHTML = "";
  for (let i = 0; i < NUM_BARS; i++) {
    const b = document.createElement("div");
    b.className = "wave-bar";
    wf.appendChild(b);
  }
}

function updateWaveform(level, state) {
  const bars = document.querySelectorAll(".wave-bar");
  const c = (bars.length - 1) / 2;
  const t = performance.now() / 150;
  bars.forEach((b, i) => {
    if (state === "recording") {
      const dist = Math.abs(i - c) / c;
      const env = Math.max(0.25, 1 - dist * 0.7);
      const w = 0.65 + 0.35 * Math.sin(t + i * 0.65);
      b.style.height = `${Math.max(5, Math.min(24, 5 + level * 22 * env * w))}px`;
      b.style.background = "var(--red)";
    } else if (state === "processing") {
      b.style.height = `${6 + Math.abs(Math.sin(t + i * 0.5)) * 12}px`;
      b.style.background = "var(--amber)";
    } else {
      b.style.height = "5px";
      b.style.background = "var(--wave-idle)";
    }
  });
}

function fmt(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function api() { return window.pywebview.api; }

function renderMiniHistory(items) {
  const hash = JSON.stringify(items || []);
  if (hash === lastHistoryHash) return;
  lastHistoryHash = hash;
  const box = document.getElementById("miniHistory");
  if (!items || !items.length) {
    box.innerHTML = `<div class="muted" style="text-align:center;padding:8px">خالی است</div>`;
    return;
  }
  box.innerHTML = "";
  items.forEach((it) => {
    const row = document.createElement("div");
    row.className = "hist-row";
    row.innerHTML = `<span class="hist-txt"></span><span class="hist-time">${it.time || ""}</span>`;
    row.querySelector(".hist-txt").textContent = it.text || "";
    row.onclick = async () => {
      await api().copy_text(it.text || "");
      showToast("کپی شد");
    };
    box.appendChild(row);
  });
}

let fullHistoryCache = [];

function renderFullHistory() {
  const box = document.getElementById("fullHistoryList");
  if (!box) return;
  const q = (document.getElementById("historySearchInput")?.value || "").trim().toLowerCase();
  const indexed = fullHistoryCache
    .map((it, idx) => ({ it, idx }))
    .filter(({ it }) => !q || (it.text || "").toLowerCase().includes(q));
  if (!indexed.length) {
    box.innerHTML = `<div class="muted" style="text-align:center;padding:14px">موردی یافت نشد</div>`;
    return;
  }
  box.innerHTML = "";
  indexed.forEach(({ it, idx }) => {
    const row = document.createElement("div");
    row.className = "full-hist-row";
    row.innerHTML = `<div class="full-hist-body"></div><div class="full-hist-meta"><span class="hist-time">${it.time || ""}</span><button class="hist-del" type="button" title="حذف">×</button></div>`;
    row.querySelector(".full-hist-body").textContent = it.text || "";
    row.onclick = async () => {
      await api().copy_text(it.text || "");
      showToast("کپی شد");
    };
    row.querySelector(".hist-del").onclick = async (e) => {
      e.stopPropagation();
      fullHistoryCache = await api().delete_history_item(idx);
      renderFullHistory();
      renderMiniHistory(fullHistoryCache.slice(0, 5));
    };
    box.appendChild(row);
  });
}

async function loadFullHistory() {
  fullHistoryCache = await api().get_history();
  renderFullHistory();
}

function getSelectedModel() {
  const sel = document.getElementById("modelSelect");
  if (sel.value === "__custom__") {
    return document.getElementById("modelCustomInput").value.trim() || "gemini-3.5-flash-lite";
  }
  return sel.value || "gemini-3.5-flash-lite";
}

function fillModels(list, selectedValue) {
  const sel = document.getElementById("modelSelect");
  const customInp = document.getElementById("modelCustomInput");
  const current = selectedValue !== undefined ? selectedValue : getSelectedModel();
  const items = Array.from(new Set([...(list || [])])).filter(Boolean);
  if (current && !items.includes(current) && current !== "__custom__") {
    items.unshift(current);
  }
  sel.innerHTML = "";
  items.forEach((m) => {
    const o = document.createElement("option");
    o.value = m;
    o.textContent = m;
    sel.appendChild(o);
  });
  const cust = document.createElement("option");
  cust.value = "__custom__";
  cust.textContent = "مدل سفارشی (دستی)...";
  sel.appendChild(cust);

  if (current && items.includes(current)) {
    sel.value = current;
    customInp.classList.add("hidden");
  } else {
    sel.value = items[0] || "__custom__";
    customInp.classList.toggle("hidden", sel.value !== "__custom__");
  }
}

function syncChips(cfg) {
  document.getElementById("hotkeyChip").textContent = (cfg.hotkey || "ctrl+space").toUpperCase();
  const pid = cfg.provider || "gemini";
  const p = (cfg.providers || {})[pid] || {};
  document.getElementById("modelChip").textContent = p.model || cfg.model || "gemini-3.5-flash-lite";
}

function saveCurrentProviderForm() {
  providersState[activeProvider] = {
    api_key: document.getElementById("apiKeyInput").value.trim(),
    model: getSelectedModel(),
    base_url: document.getElementById("baseUrlInput").value.trim() || PROVIDER_DEFAULTS[activeProvider].base_url,
  };
}

function loadProviderIntoForm(pid) {
  activeProvider = PROVIDER_DEFAULTS[pid] ? pid : "gemini";
  const defs = PROVIDER_DEFAULTS[activeProvider];
  const st = providersState[activeProvider] || {};
  document.getElementById("providerSelect").value = activeProvider;
  document.getElementById("apiKeyInput").value = st.api_key || "";
  document.getElementById("baseUrlInput").value = st.base_url || defs.base_url;
  document.getElementById("baseUrlField").classList.toggle("hidden", activeProvider !== "custom");
  document.getElementById("getApiKeyLink").classList.toggle("hidden", !defs.key_url);
  fillModels(defs.models, st.model || defs.models[0]);
  document.getElementById("connStatus").textContent = "";
}

async function bootstrap() {
  const data = await api().get_bootstrap();
  const cfg = data.config;

  providersState = JSON.parse(JSON.stringify(cfg.providers || {}));
  Object.keys(PROVIDER_DEFAULTS).forEach((pid) => {
    if (!providersState[pid]) {
      providersState[pid] = {
        api_key: pid === "gemini" ? cfg.api_key || "" : "",
        model: PROVIDER_DEFAULTS[pid].models[0],
        base_url: PROVIDER_DEFAULTS[pid].base_url,
      };
    }
  });

  const micSel = document.getElementById("micSelect");
  micSel.innerHTML = `<option value="">میکروفون پیش‌فرض سیستم</option>`;
  (data.microphones || []).forEach((m) => {
    const o = document.createElement("option");
    o.value = m.name;
    o.textContent = m.name;
    micSel.appendChild(o);
  });
  micSel.value = cfg.input_device || "";

  document.getElementById("hotkeyInput").value = cfg.hotkey || "ctrl+space";
  document.getElementById("recordModeSelect").value = cfg.record_mode || "toggle";
  const ph = cfg.profile_hotkeys || {};
  document.getElementById("hkFaInput").value = ph.natural_fa || "";
  document.getElementById("hkCkbInput").value = ph.kurdish_sorani || "";
  document.getElementById("hkEnInput").value = ph.translate_en || "";
  document.getElementById("profileSelect").value = cfg.prompt_profile || "natural_fa";
  document.getElementById("promptInput").value = cfg.prompt || PROMPT_PROFILES.natural_fa;
  document.getElementById("proxyInput").value = cfg.proxy || "";
  setThemeChipUI(cfg.theme || "system");
  document.getElementById("dailyLimitInput").value = cfg.daily_limit !== undefined ? cfg.daily_limit : 250;
  document.getElementById("beepToggle").checked = Boolean(cfg.beep_enabled);
  document.getElementById("restoreClipToggle").checked = Boolean(cfg.restore_clipboard);
  document.getElementById("autostartToggle").checked = Boolean(data.autostart);

  applyTheme(data.effective_theme || cfg.theme || "midnight");
  loadProviderIntoForm(cfg.provider || "gemini");
  syncChips(cfg);
  renderMiniHistory(data.history || []);
  renderUsage(data.usage);

  if (data.app_version) {
    const verEl = document.getElementById("appVersionText");
    if (verEl) verEl.textContent = `v${data.app_version}`;
  }
  if (data.update_info) renderUpdateInfo(data.update_info);

  if (!data.has_key) {
    document.getElementById("noKeyBanner").classList.remove("hidden");
    switchTab("settings");
  }
  ready = true;
}

function renderUpdateInfo(info) {
  const banner = document.getElementById("updateBanner");
  const stEl = document.getElementById("updateStatus");
  const instBtn = document.getElementById("installUpdateBtn");
  if (!info || !stEl || !instBtn || !banner) return;

  if (info.has_update) {
    banner.textContent = `نسخه جدید ${info.latest_tag} آماده است — برای آپدیت کلیک کنید`;
    banner.classList.remove("hidden");
    stEl.className = "conn-msg ok";
    stEl.textContent = `نسخه جدید: ${info.latest_tag}`;
    instBtn.classList.remove("hidden");
  } else {
    banner.classList.add("hidden");
    instBtn.classList.add("hidden");
    if (info.checked) {
      stEl.className = info.ok ? "conn-msg ok" : "conn-msg err";
      stEl.textContent = info.message || (info.ok ? "شما آخرین نسخه را دارید ✓" : "خطا در بررسی");
    }
  }
}

function setThemeChipUI(themeVal) {
  const val = themeVal || "system";
  const hidden = document.getElementById("themeSelect");
  if (hidden) hidden.value = val;
  document.querySelectorAll(".theme-chip").forEach((c) => {
    c.classList.toggle("active", c.dataset.themeVal === val);
  });
}

function applyTheme(effTheme) {
  const t = effTheme || "midnight";
  if (document.documentElement.getAttribute("data-theme") !== t) {
    document.documentElement.setAttribute("data-theme", t);
  }
}

function renderUsage(u) {
  if (!u) return;
  const pillEl = document.getElementById("quotaPill");
  const txtEl = document.getElementById("quotaText");
  if (!pillEl || !txtEl) return;

  const reqs = Number(u.requests || 0);
  const limit = Number(u.daily_limit || 0);
  const rlHits = Number(u.rate_limits || 0);
  const sq = u.server_quota;
  const audioTxt = fmt(u.audio_sec || 0);

  if (sq && Number(sq.limit) > 0) {
    const used = Math.max(0, Number(sq.limit) - Number(sq.remaining));
    const pct = Math.min(100, Math.round((used / Number(sq.limit)) * 100));
    txtEl.textContent = `${sq.remaining}/${sq.limit}`;
    pillEl.className = `quota-pill${pct >= 90 || rlHits > 0 ? " crit" : pct >= 75 ? " warn" : ""}`;
    pillEl.title = `سهمیه سرور: ${sq.remaining} از ${sq.limit} مانده · امروز: ${reqs} درخواست · ${audioTxt} صوت`;
    return;
  }

  if (limit > 0) {
    const rem = Math.max(0, limit - reqs);
    const pct = Math.min(100, Math.round((reqs / limit) * 100));
    txtEl.textContent = `${reqs}/${limit}`;
    pillEl.className = `quota-pill${pct >= 95 || rlHits > 0 ? " crit" : pct >= 80 ? " warn" : ""}`;
    pillEl.title = `امروز: ${reqs} از ${limit} (${rem} مانده) · ${audioTxt} صوت${rlHits > 0 ? ` · ${rlHits} خطای 429` : ""}`;
  } else {
    txtEl.textContent = `${reqs}`;
    pillEl.className = `quota-pill${rlHits > 0 ? " crit" : ""}`;
    pillEl.title = `امروز: ${reqs} درخواست (نامحدود) · ${audioTxt} صوت${rlHits > 0 ? ` · ${rlHits} خطای 429` : ""}`;
  }
}

async function poll() {
  if (!ready || !window.pywebview?.api) return;
  try {
    const st = await api().get_state();
    const dot = document.getElementById("statusDot");
    const btn = document.getElementById("recordBtn");
    const txt = document.getElementById("heroStatus");
    const cancel = document.getElementById("cancelBtn");

    dot.className = `dot ${st.state}`;
    btn.className = `mic-btn ${st.state}`;
    cancel.classList.toggle("hidden", st.state !== "recording");

    if (st.state === "recording") {
      txt.textContent = "در حال ضبط...";
      document.getElementById("timerText").textContent = fmt(st.elapsed || 0);
    } else if (st.state === "processing") {
      txt.textContent = "در حال تبدیل با Gemini...";
    } else if (st.state === "error") {
      txt.textContent = st.error || "خطا";
    } else {
      txt.textContent = st.has_key ? "آماده به کار" : "کلید API وارد نشده";
      document.getElementById("timerText").textContent = "00:00";
    }

    updateWaveform(st.level || 0, st.state);
    if (st.last_text) document.getElementById("lastText").textContent = st.last_text;
    if (st.last_elapsed) document.getElementById("speedChip").textContent = `${st.last_elapsed}s`;
    renderMiniHistory(st.history || []);
    if (st.usage) renderUsage(st.usage);
    if (st.effective_theme) applyTheme(st.effective_theme);
    if (st.update_info && st.update_info.has_update) {
      const b = document.getElementById("updateBanner");
      if (b && b.classList.contains("hidden")) renderUpdateInfo(st.update_info);
    }
    document.getElementById("noKeyBanner").classList.toggle("hidden", Boolean(st.has_key));
  } catch (_) {}
}

function bindSingleHotkeyInput(inp, allowClear) {
  if (!inp) return;
  let capturing = false;
  let prevVal = "";

  inp.addEventListener("focus", () => {
    capturing = true;
    prevVal = inp.value;
    inp.value = "کلید بزنید...";
    inp.style.borderColor = "var(--amber)";
  });

  inp.addEventListener("blur", () => {
    if (capturing) {
      capturing = false;
      inp.value = prevVal;
      inp.style.borderColor = "";
    }
  });

  inp.addEventListener("keydown", (e) => {
    if (!capturing) return;
    e.preventDefault();
    e.stopPropagation();

    if (e.key === "Escape") {
      capturing = false;
      inp.value = prevVal;
      inp.style.borderColor = "";
      inp.blur();
      return;
    }

    if (allowClear && (e.key === "Backspace" || e.key === "Delete")) {
      prevVal = "";
      capturing = false;
      inp.value = "";
      inp.style.borderColor = "";
      inp.blur();
      return;
    }

    const parts = [];
    if (e.ctrlKey) parts.push("ctrl");
    if (e.altKey) parts.push("alt");
    if (e.shiftKey) parts.push("shift");
    if (e.metaKey) parts.push("win");

    const k = e.key.toLowerCase();
    if (["control", "alt", "shift", "meta"].includes(k)) return;

    if (k === " " || e.code === "Space") {
      parts.push("space");
    } else if (k.startsWith("f") && !isNaN(Number(k.slice(1)))) {
      parts.push(k);
    } else if (k.length === 1 && /[a-z0-9]/.test(k)) {
      parts.push(k);
    } else {
      return;
    }

    const combo = parts.join("+");
    prevVal = combo;
    capturing = false;
    inp.value = combo;
    inp.style.borderColor = "var(--green)";
    setTimeout(() => { inp.style.borderColor = ""; }, 600);
    inp.blur();
  });
}

function bindHotkeyRecorder() {
  bindSingleHotkeyInput(document.getElementById("hotkeyInput"), false);
  bindSingleHotkeyInput(document.getElementById("hkFaInput"), true);
  bindSingleHotkeyInput(document.getElementById("hkCkbInput"), true);
  bindSingleHotkeyInput(document.getElementById("hkEnInput"), true);
}

function bind() {
  bindHotkeyRecorder();
  document.querySelectorAll(".seg-btn").forEach((b) => {
    b.onclick = () => {
      switchTab(b.dataset.tab);
      if (b.dataset.tab === "history") loadFullHistory();
    };
  });
  const histSearch = document.getElementById("historySearchInput");
  if (histSearch) histSearch.oninput = renderFullHistory;
  const exportBtn = document.getElementById("exportHistBtn");
  if (exportBtn) {
    exportBtn.onclick = async () => {
      const r = await api().export_history_txt();
      if (r?.ok) showToast(`${r.count} مورد در دسکتاپ ذخیره شد`);
      else showToast(r?.message || "خطا", "err");
    };
  }
  const clearBtn = document.getElementById("clearHistBtn");
  if (clearBtn) {
    clearBtn.onclick = async () => {
      fullHistoryCache = await api().clear_history();
      renderFullHistory();
      renderMiniHistory([]);
      document.getElementById("lastText").textContent = "هنوز متنی تبدیل نشده است.";
      showToast("تاریخچه پاک شد");
    };
  }
  const quotaPill = document.getElementById("quotaPill");
  if (quotaPill) {
    quotaPill.onclick = () => {
      switchTab("settings");
      setTimeout(() => document.getElementById("dailyLimitInput")?.focus(), 80);
    };
  }
  document.getElementById("recordBtn").onclick = () => api().toggle_recording();
  document.getElementById("cancelBtn").onclick = () => api().cancel_recording();
  document.getElementById("copyLastBtn").onclick = async () => {
    const t = document.getElementById("lastText").textContent;
    if (t && t !== "هنوز متنی تبدیل نشده است.") {
      await api().copy_text(t);
      showToast("کپی شد");
    }
  };
  document.getElementById("toggleKeyBtn").onclick = () => {
    const i = document.getElementById("apiKeyInput");
    const b = document.getElementById("toggleKeyBtn");
    const show = i.type === "password";
    i.type = show ? "text" : "password";
    b.textContent = show ? "مخفی" : "نمایش";
  };
  document.getElementById("providerSelect").onchange = (e) => {
    saveCurrentProviderForm();
    loadProviderIntoForm(e.target.value);
  };
  document.getElementById("getApiKeyLink").onclick = (e) => {
    e.preventDefault();
    const url = PROVIDER_DEFAULTS[activeProvider]?.key_url;
    if (url) api().open_url(url);
  };
  document.getElementById("profileSelect").onchange = (e) => {
    if (PROMPT_PROFILES[e.target.value]) {
      document.getElementById("promptInput").value = PROMPT_PROFILES[e.target.value];
    }
  };
  document.getElementById("promptInput").oninput = () => {
    document.getElementById("profileSelect").value = "custom";
  };
  document.getElementById("modelSelect").onchange = (e) => {
    const customInp = document.getElementById("modelCustomInput");
    const isCustom = e.target.value === "__custom__";
    customInp.classList.toggle("hidden", !isCustom);
    if (isCustom) customInp.focus();
  };
  document.getElementById("testConnBtn").onclick = async () => {
    const s = document.getElementById("connStatus");
    s.className = "conn-msg";
    s.textContent = "در حال تست...";
    const r = await api().test_connection(
      activeProvider,
      document.getElementById("apiKeyInput").value,
      getSelectedModel(),
      document.getElementById("baseUrlInput").value,
      document.getElementById("proxyInput").value
    );
    s.className = `conn-msg ${r.ok ? "ok" : "err"}`;
    s.textContent = (r.ok ? "✓ " : "✕ ") + r.message;
  };
  document.getElementById("fetchModelsBtn").onclick = async () => {
    const btn = document.getElementById("fetchModelsBtn");
    btn.textContent = "...";
    const prev = getSelectedModel();
    const r = await api().fetch_models(
      activeProvider,
      document.getElementById("apiKeyInput").value,
      document.getElementById("baseUrlInput").value,
      document.getElementById("proxyInput").value
    );
    btn.textContent = "لیست";
    if (r.ok) {
      fillModels(r.models, prev);
      showToast(`${r.models.length} مدل دریافت شد — منو را باز کنید`);
    } else {
      showToast(r.message || "خطا", "err");
    }
  };
  document.querySelectorAll(".theme-chip").forEach((chip) => {
    chip.onclick = async () => {
      const val = chip.dataset.themeVal || "system";
      setThemeChipUI(val);
      const res = await api().preview_theme(val);
      if (res?.effective_theme) applyTheme(res.effective_theme);
    };
  });
  document.getElementById("checkUpdateBtn").onclick = async () => {
    const btn = document.getElementById("checkUpdateBtn");
    const st = document.getElementById("updateStatus");
    btn.textContent = "در حال بررسی...";
    st.className = "conn-msg";
    st.textContent = "";
    const info = await api().check_for_update();
    btn.textContent = "بررسی آپدیت";
    renderUpdateInfo({ ...info, checked: true });
  };
  document.getElementById("installUpdateBtn").onclick = async () => {
    const btn = document.getElementById("installUpdateBtn");
    const st = document.getElementById("updateStatus");
    btn.disabled = true;
    btn.textContent = "در حال دانلود...";
    st.className = "conn-msg";
    st.textContent = "لطفاً کمی صبر کنید...";
    const res = await api().download_and_install_update();
    if (!res?.ok) {
      btn.disabled = false;
      btn.textContent = "دانلود و نصب";
      st.className = "conn-msg err";
      st.textContent = res?.message || "خطا در دانلود";
      showToast(res?.message || "خطا در دانلود", "err");
    } else {
      st.className = "conn-msg ok";
      st.textContent = res.message || "در حال اجرای نصب‌کننده...";
    }
  };
  document.getElementById("resetUsageBtn").onclick = async () => {
    const u = await api().reset_usage();
    renderUsage(u);
    showToast("شمارنده امروز صفر شد");
  };
  document.getElementById("saveBtn").onclick = async () => {
    saveCurrentProviderForm();
    const res = await api().save_settings({
      provider: activeProvider,
      providers: providersState,
      hotkey: document.getElementById("hotkeyInput").value.trim().toLowerCase() || "ctrl+space",
      record_mode: document.getElementById("recordModeSelect").value || "toggle",
      profile_hotkeys: {
        natural_fa: document.getElementById("hkFaInput").value.trim().toLowerCase(),
        kurdish_sorani: document.getElementById("hkCkbInput").value.trim().toLowerCase(),
        translate_en: document.getElementById("hkEnInput").value.trim().toLowerCase(),
      },
      prompt_profile: document.getElementById("profileSelect").value,
      prompt: document.getElementById("promptInput").value.trim(),
      input_device: document.getElementById("micSelect").value,
      proxy: document.getElementById("proxyInput").value.trim(),
      theme: document.getElementById("themeSelect").value,
      daily_limit: Number(document.getElementById("dailyLimitInput").value || 0),
      beep_enabled: document.getElementById("beepToggle").checked,
      restore_clipboard: document.getElementById("restoreClipToggle").checked,
      autostart: document.getElementById("autostartToggle").checked,
    });
    if (res.ok) {
      syncChips(res.config);
      showToast("ذخیره شد");
      switchTab("home");
    } else {
      showToast(res.message || "خطا", "err");
    }
  };
}

window.addEventListener("pywebviewready", async () => {
  buildWaveform();
  bind();
  await bootstrap();
  setInterval(poll, 85);
});
