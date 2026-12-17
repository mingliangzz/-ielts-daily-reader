// IELTS Daily — Vibrant Apple Editorial Luxury Reader (Dynamic Topic Tinting + Multi-User Privacy)

const LS_READ = "ielts_daily_read_v2";
const LS_VOCAB = "ielts_daily_vocab_v2";
const LS_THEME = "ielts_daily_theme_v3";
const LS_AUTOSPEAK = "ielts_daily_autospeak_v1";
const LS_MODE = "ielts_daily_mode_v1";
const LS_BATCHES = "ielts_daily_user_batches_v1";

function _getUserBatch(mode) {
  const map = loadLocal(LS_BATCHES, {});
  const rec = map[mode];
  const today = getBeijingParts().dateStr;
  if (rec && rec.date === today && rec.batch >= 1) return rec.batch;
  return 1;
}
function _setUserBatch(mode, batchNum, dateStr) {
  const map = loadLocal(LS_BATCHES, {});
  map[mode] = { date: dateStr || getBeijingParts().dateStr, batch: Number(batchNum) || 1 };
  saveLocal(LS_BATCHES, map);
}

// ===== INSTANT ENGLISH PRONUNCIATION ENGINE (Same-Origin Human MP3 + Web Speech Fallback) =====
let _preferredVoice = null;
let _ttsAudio = null;
function _getAudioPlayer() {
  if (!_ttsAudio) {
    _ttsAudio = new Audio();
    _ttsAudio.preload = "auto";
  }
  return _ttsAudio;
}

function _pickEnglishVoice() {
  if (!("speechSynthesis" in window)) return null;
  const voices = window.speechSynthesis.getVoices() || [];
  if (!voices.length) return null;
  return (
    voices.find((v) => /en-GB/i.test(v.lang) && /Natural|Sonia|Libby|Daniel|Samantha|Google/i.test(v.name)) ||
    voices.find((v) => /en-US/i.test(v.lang) && /Natural|Aria|Jenny|Samantha|Google/i.test(v.name)) ||
    voices.find((v) => /^en-(GB|US)/i.test(v.lang)) ||
    voices.find((v) => /^en/i.test(v.lang)) ||
    null
  );
}
if (typeof window !== "undefined" && "speechSynthesis" in window) {
  window.speechSynthesis.onvoiceschanged = () => { _preferredVoice = _pickEnglishVoice(); };
}

function speakWord(word, audioUrl = "") {
  const clean = String(word || "")
    .replace(/\(.*?\)/g, "")
    .split("/")[0]
    .trim();
  if (!clean) return;

  // Prefer same-origin studio human MP3 (/api/tts) so it works 100% on Windows, iOS, Android & WeChat!
  const primarySrc = `/api/tts?word=${encodeURIComponent(clean)}&accent=uk`;
  const fallbackSrc = audioUrl && audioUrl !== primarySrc ? audioUrl : "";

  try {
    const player = _getAudioPlayer();
    player.pause();
    player.currentTime = 0;

    let triedFallback = false;
    player.onerror = () => {
      if (!triedFallback && fallbackSrc) {
        triedFallback = true;
        player.src = fallbackSrc;
        player.play().catch(() => _speakTTS(clean));
      } else {
        _speakTTS(clean);
      }
    };

    player.src = primarySrc;
    const playPromise = player.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(() => {
        if (!triedFallback && fallbackSrc) {
          triedFallback = true;
          player.src = fallbackSrc;
          player.play().catch(() => _speakTTS(clean));
        } else {
          _speakTTS(clean);
        }
      });
    }
  } catch {
    _speakTTS(clean);
  }
}

function _speakTTS(text) {
  if (!("speechSynthesis" in window)) return;
  try {
    const synth = window.speechSynthesis;
    const doSpeak = () => {
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "en-GB";
      u.rate = 0.92;
      if (!_preferredVoice) _preferredVoice = _pickEnglishVoice();
      if (_preferredVoice) u.voice = _preferredVoice;
      synth.speak(u);
    };
    if (synth.speaking || synth.pending) {
      synth.cancel();
      setTimeout(doSpeak, 40);
    } else {
      doSpeak();
    }
  } catch {}
}

const SPEAKER_SVG = `<svg class="icon" style="width:13px;height:13px;" viewBox="0 0 24 24"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>`;

// Bright, vivid, luminous Apple editorial gradients — vibrant & fresh, ZERO red!
const TOPIC_THEMES = {
  cn_culture: {
    accent: "#0F766E",
    soft: "rgba(15, 118, 110, 0.12)",
    grad: "linear-gradient(135deg, #047857 0%, #0D9488 48%, #0284C7 100%)",
  },
  ecology: {
    accent: "#0D9488",
    soft: "rgba(13, 148, 136, 0.11)",
    grad: "linear-gradient(135deg, #0D9488 0%, #14B8A6 52%, #0EA5E9 100%)",
  },
  biology: {
    accent: "#16A34A",
    soft: "rgba(22, 163, 74, 0.11)",
    grad: "linear-gradient(135deg, #15803D 0%, #22C55E 52%, #14B8A6 100%)",
  },
  tech: {
    accent: "#2563EB",
    soft: "rgba(37, 99, 235, 0.11)",
    grad: "linear-gradient(135deg, #1D4ED8 0%, #2563EB 52%, #06B6D4 100%)",
  },
  health: {
    accent: "#059669",
    soft: "rgba(5, 150, 105, 0.11)",
    grad: "linear-gradient(135deg, #047857 0%, #10B981 52%, #06B6D4 100%)",
  },
  history: {
    accent: "#D97706",
    soft: "rgba(217, 119, 6, 0.11)",
    grad: "linear-gradient(135deg, #B45309 0%, #D97706 52%, #F59E0B 100%)",
  },
  education: {
    accent: "#6366F1",
    soft: "rgba(99, 102, 241, 0.11)",
    grad: "linear-gradient(135deg, #4338CA 0%, #6366F1 52%, #8B5CF6 100%)",
  },
  business: {
    accent: "#0284C7",
    soft: "rgba(2, 132, 199, 0.11)",
    grad: "linear-gradient(135deg, #0369A1 0%, #0284C7 52%, #38BDF8 100%)",
  },
  urban: {
    accent: "#4F46E5",
    soft: "rgba(79, 70, 229, 0.11)",
    grad: "linear-gradient(135deg, #3730A3 0%, #4F46E5 52%, #0EA5E9 100%)",
  },
  culture: {
    accent: "#7C3AED",
    soft: "rgba(124, 58, 237, 0.11)",
    grad: "linear-gradient(135deg, #6D28D9 0%, #8B5CF6 52%, #A855F7 100%)",
  },
  agriculture: {
    accent: "#0891B2",
    soft: "rgba(8, 145, 178, 0.11)",
    grad: "linear-gradient(135deg, #0E7490 0%, #06B6D4 52%, #10B981 100%)",
  },
};

function getTopicTheme(tid) {
  return TOPIC_THEMES[tid] || TOPIC_THEMES.tech;
}

function applyDynamicTopicTheme(tid) {
  const t = getTopicTheme(tid);
  const root = document.documentElement;
  root.style.setProperty("--topic-accent", t.accent);
  root.style.setProperty("--topic-soft", t.soft);
  root.style.setProperty("--topic-grad", t.grad);
}

function loadLocal(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}
function saveLocal(key, val) {
  try {
    localStorage.setItem(key, JSON.stringify(val));
  } catch {}
}

const state = {
  activeMode: "ielts_a",         // ielts_a | ielts_g | cet | kaoyan
  modeInfo: null,
  modePayloads: {},              // mode -> last /api/daily payload (0ms instant switch!)
  modeLexicons: {},              // mode -> clusters map
  beijingDate: "",
  refreshedAt: "",
  batchNum: 1,
  articles: [],
  activeArticleId: null,
  activeTopicFilter: "all",
  activeTab: "vocab",
  lexicon: {},
  readArticles: loadLocal(LS_READ, {}),
  savedVocab: loadLocal(LS_VOCAB, {}),
  autoSpeak: loadLocal(LS_AUTOSPEAK, true),
  highlightOn: true,
  focusMode: false,
  quizBlur: false,
  fontSize: 18,
  activeLevel: "original",       // original | ielts65 | highschool | junior
  adaptedCache: {},              // `${aid}:${level}` -> adapted article object
  adapting: false,
  timerRunning: false,
  timerSeconds: 0,
  timerInterval: null,
  currentPopupData: null,
  flashcardMode: false,
  flashcardIdx: 0,
  flashcardFlipped: false,
  zhCache: {},
};

const $ = (id) => document.getElementById(id);

function showToast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.classList.remove("show"), 2600);
}

function escapeHtml(s) {
  return String(s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ===== BEIJING TIME (UTC+8) CLOCK =====
function getBeijingParts() {
  const bjMs = Date.now() + 8 * 3600 * 1000;
  const d = new Date(bjMs);
  const pad = (n) => String(n).padStart(2, "0");
  const dateStr = `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
  const shortDate = `${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
  const timeStr = `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}`;
  const secsPassed = d.getUTCHours() * 3600 + d.getUTCMinutes() * 60 + d.getUTCSeconds();
  const secsLeft = Math.max(0, 86400 - secsPassed);
  const h = pad(Math.floor(secsLeft / 3600));
  const m = pad(Math.floor((secsLeft % 3600) / 60));
  const s = pad(secsLeft % 60);
  return { dateStr, shortDate, timeStr, countdown: `${h}:${m}:${s}` };
}

function startBeijingClock() {
  const tick = () => {
    const p = getBeijingParts();
    $("bjClock").textContent = `北京 ${p.shortDate} ${p.timeStr}`;
    $("bjCountdown").textContent = p.countdown;
    if (state.beijingDate && p.dateStr !== state.beijingDate && !state._autoTriggering) {
      state._autoTriggering = true;
      showToast("已进入北京时间新的一天，正在自动更新今日 10 篇外刊…");
      loadDailyArticles().finally(() => { state._autoTriggering = false; });
    }
  };
  tick();
  setInterval(tick, 1000);
}

// ===== DATA LOADING (MULTI-EXAM MODE WITH 0ms CLIENT CACHE) =====
function _detectInitialMode() {
  try {
    const params = new URLSearchParams(window.location.search);
    const qm = (params.get("mode") || "").trim().toLowerCase();
    if (["ielts_a", "ielts_g", "cet", "kaoyan"].includes(qm)) return qm;
  } catch {}
  const saved = localStorage.getItem(LS_MODE);
  return ["ielts_a", "ielts_g", "cet", "kaoyan"].includes(saved) ? saved : "ielts_a";
}

function updateModeSwitcherUI() {
  document.querySelectorAll("#examModeSwitcher .mode-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.mode === state.activeMode);
  });
  const info = state.modeInfo;
  if (info) {
    const tEl = $("tabVocabTitle");
    if (tEl) tEl.textContent = info.vocab_tab_label || "同义词";
    const hEl = $("sidebarHeading");
    if (hEl) hEl.textContent = `${info.name} · 今日 10 篇`;
    const lEl = $("modeLexLink");
    if (lEl && info.guide_url) {
      lEl.href = info.guide_url;
      lEl.textContent = info.short + "词库";
    }
  }
}

async function switchExamMode(mode) {
  if (!["ielts_a", "ielts_g", "cet", "kaoyan"].includes(mode)) return;
  if (mode === state.activeMode && state.articles.length > 0) return;
  state.activeMode = mode;
  try { localStorage.setItem(LS_MODE, mode); } catch {}
  updateModeSwitcherUI();

  // Instant 0ms switch if already visited in this session!
  if (state.modePayloads[mode] && state.modeLexicons[mode]) {
    state.lexicon = state.modeLexicons[mode];
    applyDailyPayload(state.modePayloads[mode]);
    return;
  }

  $("articleList").innerHTML = `<div class="loading-state"><div class="spinner"></div><div>正在切换至所选考试频道…</div></div>`;
  await Promise.all([loadLexicon(mode), loadDailyArticles(mode)]);
}

async function loadLexicon(mode = state.activeMode) {
  try {
    const res = await fetch(`/api/lexicon?mode=${encodeURIComponent(mode)}`);
    const data = await res.json();
    const clusters = data.clusters || {};
    state.modeLexicons[mode] = clusters;
    if (mode === state.activeMode) {
      state.lexicon = clusters;
    }
  } catch (e) {
    console.error("Lexicon load failed:", e);
  }
}

async function loadDailyArticles(mode = state.activeMode) {
  try {
    const userBatch = _getUserBatch(mode);
    const res = await fetch(`/api/daily?mode=${encodeURIComponent(mode)}&batch=${userBatch}`);
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    state.modePayloads[mode] = data;
    if (mode === state.activeMode) {
      applyDailyPayload(data);
    }
  } catch (e) {
    $("articleList").innerHTML = `<div class="loading-state">加载失败：${escapeHtml(e.message)}<br><br><button class="btn btn-primary" onclick="loadDailyArticles()">重试</button></div>`;
  }
}

async function triggerManualRefresh() {
  const btn = $("manualRefreshBtn");
  const lbl = $("refreshLabel");
  const mode = state.activeMode;
  const modeName = (state.modeInfo && state.modeInfo.name) || "当前频道";
  btn.disabled = true;
  lbl.textContent = "切换中…";
  showToast(`正在为「${modeName}」准备下一批精选文章（仅影响您本人页面）…`);
  try {
    const res = await fetch("/api/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode, current_batch: state.batchNum || 1 }),
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    _setUserBatch(mode, data.batch_num || 1, data.beijing_date);
    state.modePayloads[mode] = data;
    if (mode === state.activeMode) {
      applyDailyPayload(data);
    }
    const note = data.refresh_note || "";
    if (note.startsWith("cooldown:")) {
      const waitSec = note.split(":")[1] || "60";
      showToast(`已切换至第 ${data.batch_num} 批 · 新批次抓取冷却中（约 ${waitSec} 秒后可抓全新一批）`);
    } else if (note === "cycled_pool") {
      showToast(`「${modeName}」今日共 ${data.total_batches || 3} 批（30篇），已为您轮换至第 ${data.batch_num} 批`);
    } else if (note === "cached_next") {
      showToast(`秒切成功！已为您切换至「${modeName}」第 ${data.batch_num} 批（不影响其他用户）`);
    } else {
      showToast(`已为「${modeName}」抓好第 ${data.batch_num} 批全新 10 篇文章（仅更新您当前视图）`);
    }
  } catch (e) {
    showToast("刷新失败：" + e.message);
  } finally {
    btn.disabled = false;
    lbl.textContent = "换一批";
  }
}

function applyDailyPayload(data) {
  state.modeInfo = data.mode_info || state.modeInfo;
  state.beijingDate = data.beijing_date;
  state.refreshedAt = data.refreshed_at;
  state.batchNum = data.batch_num || 1;
  state.articles = data.articles || [];

  updateModeSwitcherUI();
  $("bjDateLabel").textContent = state.beijingDate;
  $("batchLabel").textContent = `第 ${state.batchNum} 批`;
  state.activeTopicFilter = "all";

  updateTopStats();
  renderTopicFilters();
  renderArticleList();

  if (state.articles.length > 0) {
    selectArticle(state.articles[0].id);
  }
}

function updateTopStats() {
  const doneToday = state.articles.filter((a) => !!state.readArticles[a.id]).length;
  $("todayDone").textContent = doneToday;
  const wpms = Object.values(state.readArticles)
    .map((r) => r.wpm)
    .filter((v) => v && v > 40);
  $("avgWpm").textContent = wpms.length
    ? Math.round(wpms.reduce((a, b) => a + b, 0) / wpms.length)
    : "--";
  $("savedCount").textContent = Object.keys(state.savedVocab).length;
}

// ===== LEFT SIDEBAR =====
function renderTopicFilters() {
  const chips = [
    `<button class="topic-chip ${state.activeTopicFilter === "all" ? "active" : ""}" data-topic="all">全部</button>`,
  ];
  const seen = new Set();
  state.articles.forEach((a) => {
    if (!seen.has(a.topic.id)) {
      seen.add(a.topic.id);
      const active = state.activeTopicFilter === a.topic.id ? "active" : "";
      chips.push(
        `<button class="topic-chip ${active}" data-topic="${a.topic.id}">${escapeHtml(a.topic.name.split("、")[0])}</button>`
      );
    }
  });
  $("topicFilters").innerHTML = chips.join("");
  $("topicFilters").querySelectorAll(".topic-chip").forEach((el) => {
    el.addEventListener("click", () => {
      state.activeTopicFilter = el.dataset.topic;
      renderTopicFilters();
      renderArticleList();
    });
  });
}

function renderArticleList() {
  const filtered =
    state.activeTopicFilter === "all"
      ? state.articles
      : state.articles.filter((a) => a.topic.id === state.activeTopicFilter);

  if (!filtered.length) {
    $("articleList").innerHTML = `<div class="loading-state">当前分类暂无文章</div>`;
    return;
  }

  $("articleList").innerHTML = filtered
    .map((a) => {
      const isDone = !!state.readArticles[a.id];
      const isActive = a.id === state.activeArticleId;
      const srcShort = a.source.split("·")[0].trim();
      const th = getTopicTheme(a.topic.id);
      return `
        <div class="art-item ${isActive ? "active" : ""}" data-aid="${a.id}" style="--item-color:${th.accent};">
          <div class="art-item-top">
            <span class="art-topic-pill" style="background:${th.grad};">${escapeHtml(a.topic.name.split("、")[0])}</span>
            ${isDone ? `<span class="art-done-check">✓ 已读</span>` : `<span class="art-band-pill">${escapeHtml(a.band)}</span>`}
          </div>
          <div class="art-item-title">${escapeHtml(a.title)}</div>
          <div class="art-item-meta">
            <span>${escapeHtml(srcShort)}</span>
            <span>·</span>
            <span>${a.word_count} 词</span>
            <span>·</span>
            <span style="color:${th.accent}; font-weight:600;">${a.ielts_unique_vocab} 核心词</span>
          </div>
        </div>
      `;
    })
    .join("");

  $("articleList").querySelectorAll(".art-item").forEach((el) => {
    el.addEventListener("click", () => selectArticle(el.dataset.aid));
  });
}

// ===== TIMER =====
function resetTimer() {
  clearInterval(state.timerInterval);
  state.timerRunning = false;
  state.timerSeconds = 0;
}

function formatSec(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return `${m}:${s}`;
}

function updateTimerUI(art) {
  const disp = $("timerDisplay");
  const wpmEl = $("wpmLive");
  const btn = $("timerToggleBtn");
  if (!disp) return;
  disp.textContent = formatSec(state.timerSeconds);
  if (state.timerSeconds >= 10 && art) {
    const wpm = Math.round((art.word_count / state.timerSeconds) * 60);
    wpmEl.textContent = `${wpm} WPM`;
  } else {
    wpmEl.textContent = `建议 ${art ? art.target_minutes : 4} 分钟`;
  }
  if (btn) {
    btn.textContent = state.timerRunning ? "暂停" : state.timerSeconds > 0 ? "继续" : "开始计时";
  }
}

function toggleTimer() {
  const art = getActiveArticle();
  if (!art) return;
  if (state.timerRunning) {
    clearInterval(state.timerInterval);
    state.timerRunning = false;
  } else {
    state.timerRunning = true;
    state.timerInterval = setInterval(() => {
      state.timerSeconds += 1;
      updateTimerUI(art);
    }, 1000);
  }
  updateTimerUI(art);
}

function finishReadingArticle() {
  const art = getActiveArticle();
  if (!art) return;
  if (state.timerRunning) toggleTimer();
  const secs = Math.max(state.timerSeconds, 25);
  const wpm = state.timerSeconds >= 15 ? Math.round((art.word_count / secs) * 60) : 0;

  let bandMsg = "已完成本篇精读打卡";
  if (wpm >= 240) bandMsg = `阅读速度 ${wpm} WPM · 雅思 8.5+ 速读节奏`;
  else if (wpm >= 200) bandMsg = `阅读速度 ${wpm} WPM · 雅思 7.5 黄金节奏`;
  else if (wpm >= 160) bandMsg = `阅读速度 ${wpm} WPM · 雅思 6.5–7.0 基准线`;
  else if (wpm > 0) bandMsg = `已记录 ${wpm} WPM，配合长难句意群断句持续提速`;

  state.readArticles[art.id] = {
    title: art.title,
    topic: art.topic.name,
    wpm,
    seconds: state.timerSeconds,
    date: state.beijingDate,
  };
  saveLocal(LS_READ, state.readArticles);
  updateTopStats();
  renderArticleList();
  if (state.activeTab === "stats") renderInspector();
  const finishBtn = $("finishArticleBtn");
  if (finishBtn) finishBtn.textContent = wpm ? `已读 · ${wpm} WPM` : "已读";
  showToast(bandMsg);
}

// ===== READER CANVAS =====
function getActiveArticle() {
  return state.articles.find((a) => a.id === state.activeArticleId) || null;
}

function getDisplayArticle() {
  const orig = getActiveArticle();
  if (!orig) return null;
  if (state.activeLevel === "original") return orig;
  const cached = state.adaptedCache[`${orig.id}:${state.activeLevel}`];
  if (!cached) return orig;
  return { ...orig, ...cached, band: cached.level_badge };
}

async function switchArticleDifficulty(level) {
  const orig = getActiveArticle();
  if (!orig || state.adapting) return;
  if (level === state.activeLevel) return;

  if (level === "original") {
    state.activeLevel = "original";
    renderReaderView();
    showToast("已切回外刊原文原版");
    return;
  }

  const key = `${orig.id}:${level}`;
  if (state.adaptedCache[key]) {
    state.activeLevel = level;
    renderReaderView();
    showToast(`已切换至「${state.adaptedCache[key].level_badge}」`);
    return;
  }

  state.adapting = true;
  const statusEl = $("diffStatus");
  if (statusEl) statusEl.textContent = "正在智能改写降难中…";
  document.querySelectorAll("[data-diff-level]").forEach((b) => (b.disabled = true));

  try {
    const res = await fetch("/api/adapt-difficulty", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        id: orig.id,
        title: orig.title,
        paragraphs: orig.paragraphs.map((p) => p.raw),
        level,
        source: orig.source,
      }),
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    state.adaptedCache[key] = data;
    state.activeLevel = level;
    renderReaderView();
    showToast(`已改写为「${data.level_badge}」(${data.avg_sentence_len} 词/句)`);
  } catch (e) {
    showToast("难度改写失败：" + e.message);
    if (statusEl) statusEl.textContent = "改写失败，请重试";
  } finally {
    state.adapting = false;
    document.querySelectorAll("[data-diff-level]").forEach((b) => (b.disabled = false));
  }
}

function renderPlainTextAsClickableWords(text) {
  return text.replace(/[A-Za-z]+(?:-[A-Za-z]+)?/g, (w) => {
    if (w.length < 3) return escapeHtml(w);
    return `<span class="clickable-word" data-word="${escapeHtml(w)}">${escapeHtml(w)}</span>`;
  });
}

function renderParagraphHTML(paraObj, idx) {
  const htmlParts = paraObj.segments.map((seg) => {
    if (seg.cid) {
      return `<span class="ielts-w f${seg.f}" data-cid="${seg.cid}" data-word="${escapeHtml(seg.t)}">${escapeHtml(seg.t)}</span>`;
    }
    return renderPlainTextAsClickableWords(seg.t);
  });
  return `
    <div class="para-wrap" data-pidx="${idx}">
      <p class="para-text">${htmlParts.join("")}</p>
      <div class="para-actions">
        <button class="para-icon-btn" data-translate-para="${idx}" title="查看本段中文译文">译</button>
        <button class="para-icon-btn" data-dissect-para="${idx}" title="拆解本段长难句">析</button>
      </div>
      <div class="para-zh" id="paraZh_${idx}" style="display:none;"></div>
    </div>
  `;
}

function selectArticle(aid) {
  state.activeArticleId = aid;
  state.activeLevel = "original";
  resetTimer();
  hideWordPopup();

  const orig = getActiveArticle();
  if (!orig) return;

  // Apply dynamic jewel-tone palette matching this article's IELTS topic!
  applyDynamicTopicTheme(orig.topic.id);
  renderArticleList();
  renderReaderView();
}

function renderReaderView() {
  const art = getDisplayArticle();
  if (!art) return;

  const prevRec = state.readArticles[art.id];
  const isDone = !!prevRec;
  const isAdapted = state.activeLevel !== "original";

  $("readerInner").innerHTML = `
    <header class="article-hero">
      <div class="article-kicker">
        <span class="hero-topic-tag">${escapeHtml(art.topic.name)} · ${escapeHtml(art.topic.en)}</span>
        <span>${escapeHtml(art.source)}</span>
        <a href="${escapeHtml(art.url)}" target="_blank" rel="noopener">查看原文 ↗</a>
      </div>
      <h1 class="article-title">${escapeHtml(art.title)}</h1>
      <div class="article-submeta">
        <span class="hero-chip"><strong>${art.word_count}</strong> 词</span>
        <span class="hero-chip"><strong>${escapeHtml(art.band)}</strong></span>
        <span class="hero-chip"><strong>${art.ielts_unique_vocab}</strong> 组${escapeHtml((state.modeInfo && state.modeInfo.vocab_tab_label) || "核心词")}</span>
        <span class="hero-chip">均句长 <strong>${art.avg_sentence_len}</strong> 词</span>
        <span class="hero-chip">建议限时 <strong>${art.target_minutes}</strong> 分钟</span>
      </div>
    </header>

    <div class="reader-toolbar">
      <div class="timer-cluster">
        <button class="btn btn-xs btn-topic" id="timerToggleBtn">开始计时</button>
        <span class="timer-readout" id="timerDisplay">00:00</span>
        <span class="wpm-sub" id="wpmLive"></span>
      </div>
      <div class="toolbar-right">
        <button class="btn btn-xs ${state.autoSpeak ? "btn-active" : "btn-ghost"}" id="toggleSpeakBtn" title="点击单词时自动朗读发音">点词发音</button>
        <button class="btn btn-xs ${state.highlightOn ? "btn-active" : "btn-ghost"}" id="toggleHlBtn">词汇标注</button>
        <button class="btn btn-xs btn-ghost" id="fontDecBtn" title="缩小字号">A-</button>
        <button class="btn btn-xs btn-ghost" id="fontIncBtn" title="放大字号">A+</button>
        <button class="btn btn-xs ${state.focusMode ? "btn-active" : "btn-ghost"}" id="focusModeBtn">专注</button>
        <button class="btn btn-xs ${isDone ? "btn-active" : "btn-topic"}" id="finishArticleBtn">
          ${isDone ? (prevRec.wpm ? `已读 · ${prevRec.wpm} WPM` : "已读") : "完成打卡"}
        </button>
      </div>
    </div>

    <div class="diff-bar">
      <div class="diff-left">
        <span>难度调节</span>
        <div class="segmented diff-seg">
          <button class="seg-btn ${state.activeLevel === "original" ? "active" : ""}" data-diff-level="original">原版</button>
          <button class="seg-btn ${state.activeLevel === "ielts65" ? "active" : ""}" data-diff-level="ielts65">雅思6.5</button>
          <button class="seg-btn ${state.activeLevel === "highschool" ? "active" : ""}" data-diff-level="highschool">高中</button>
          <button class="seg-btn ${state.activeLevel === "junior" ? "active" : ""}" data-diff-level="junior">初中</button>
        </div>
      </div>
      <span class="diff-status" id="diffStatus">
        ${isAdapted ? `${escapeHtml(art.level_badge)} (${escapeHtml(art.cefr)}) · ${escapeHtml(art.engine || "智能降难")}` : "外刊原文 · 觉得难可一键降阶至初中难度"}
      </span>
    </div>

    <div class="article-sheet">
      <article class="article-body ${state.highlightOn ? "hl-on" : ""}" id="articleBody" style="font-size:${state.fontSize}px;">
        ${art.paragraphs.map((p, idx) => renderParagraphHTML(p, idx)).join("")}
        ${art.is_excerpt ? `<div class="excerpt-banner">已精选截取前 ${art.word_count} 词作为标准雅思精读篇幅，可在 <a href="${escapeHtml(art.url)}" target="_blank" rel="noopener">原外刊页面 ↗</a> 阅读完整全文。</div>` : ""}
      </article>
    </div>

    <div class="finish-footer">
      <div>
        <div style="font-size:14.5px; font-weight:700; color:var(--text);">读完本篇了？继续锁死提分效果</div>
        <div style="font-size:12.5px; color:var(--text-secondary); margin-top:2px;">
          右侧切换「同义词」开启遮挡自测，或在「长难句」复盘主干与意群断句。
        </div>
      </div>
      <button class="btn btn-topic" id="bottomFinishBtn">完成并阅读下一篇</button>
    </div>

    <footer class="site-mini-footer">
      <span>YasiReading (yasireading.com) · 每日雅思精读训练营</span>
      <nav class="site-mini-links" aria-label="页脚导航">
        <a href="/synonyms">雅思A词典</a>
        <a href="/ielts-g">雅思G词库</a>
        <a href="/cet">四六级传统文化</a>
        <a href="/kaoyan">考研熟词僻义</a>
        <a href="/guides">提分攻略</a>
        <a href="/about">关于本站</a>
        <a href="/privacy">隐私政策</a>
        <a href="/disclaimer">版权声明</a>
        <a href="/contact">联系我们</a>
      </nav>
    </footer>
  `;

  $("readerPane").scrollTop = 0;
  updateTimerUI(art);

  $("timerToggleBtn").addEventListener("click", toggleTimer);
  $("finishArticleBtn").addEventListener("click", finishReadingArticle);
  $("bottomFinishBtn").addEventListener("click", () => {
    finishReadingArticle();
    const curIdx = state.articles.findIndex((x) => x.id === art.id);
    if (curIdx >= 0 && curIdx + 1 < state.articles.length) {
      selectArticle(state.articles[curIdx + 1].id);
    }
  });
  $("toggleSpeakBtn").addEventListener("click", () => {
    state.autoSpeak = !state.autoSpeak;
    saveLocal(LS_AUTOSPEAK, state.autoSpeak);
    $("toggleSpeakBtn").className = `btn btn-xs ${state.autoSpeak ? "btn-active" : "btn-ghost"}`;
    showToast(state.autoSpeak ? "已开启：点击单词自动发音" : "已关闭自动发音（仍可手动点喇叭发音）");
  });
  $("toggleHlBtn").addEventListener("click", () => {
    state.highlightOn = !state.highlightOn;
    $("articleBody").classList.toggle("hl-on", state.highlightOn);
    $("toggleHlBtn").className = `btn btn-xs ${state.highlightOn ? "btn-active" : "btn-ghost"}`;
  });
  $("focusModeBtn").addEventListener("click", () => {
    state.focusMode = !state.focusMode;
    $("workspace").classList.toggle("focus-mode", state.focusMode);
    $("focusModeBtn").className = `btn btn-xs ${state.focusMode ? "btn-active" : "btn-ghost"}`;
  });
  $("fontDecBtn").addEventListener("click", () => {
    state.fontSize = Math.max(15, state.fontSize - 1);
    $("articleBody").style.fontSize = state.fontSize + "px";
  });
  $("fontIncBtn").addEventListener("click", () => {
    state.fontSize = Math.min(24, state.fontSize + 1);
    $("articleBody").style.fontSize = state.fontSize + "px";
  });
  document.querySelectorAll("[data-diff-level]").forEach((btn) => {
    btn.addEventListener("click", () => switchArticleDifficulty(btn.dataset.diffLevel));
  });

  $("articleBody").addEventListener("click", (ev) => {
    const tBtn = ev.target.closest("[data-translate-para]");
    if (tBtn) {
      toggleParagraphTranslate(Number(tBtn.dataset.translatePara), art);
      return;
    }
    const dBtn = ev.target.closest("[data-dissect-para]");
    if (dBtn) {
      dissectParagraphLongest(Number(dBtn.dataset.dissectPara), art);
      return;
    }
    const ieltsEl = ev.target.closest(".ielts-w");
    if (ieltsEl) {
      openWordPopup(ieltsEl.dataset.word, ieltsEl.dataset.cid, ev.clientX, ev.clientY);
      return;
    }
    const wordEl = ev.target.closest(".clickable-word");
    if (wordEl) {
      openWordPopup(wordEl.dataset.word, null, ev.clientX, ev.clientY);
    }
  });

  $("tabVocabCnt").textContent = art.vocab.length;
  $("tabSyntaxCnt").textContent = art.complex_sentences.length;
  renderInspector();
}

async function toggleParagraphTranslate(pidx, art) {
  const box = $(`paraZh_${pidx}`);
  if (!box) return;
  if (box.style.display === "block") {
    box.style.display = "none";
    return;
  }
  box.style.display = "block";
  const raw = art.paragraphs[pidx].raw;
  if (state.zhCache[raw]) {
    box.textContent = state.zhCache[raw];
    return;
  }
  box.textContent = "正在翻译本段…";
  try {
    const res = await fetch("/api/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: raw }),
    });
    const data = await res.json();
    state.zhCache[raw] = data.zh;
    box.textContent = data.zh;
  } catch {
    box.textContent = "翻译请求失败，请稍后重试。";
  }
}

async function dissectParagraphLongest(pidx, art) {
  const raw = art.paragraphs[pidx].raw;
  const sents = raw.split(/(?<=[.!?])\s+/).filter((s) => s.length > 25);
  const longest = sents.sort((a, b) => b.length - a.length)[0] || raw;
  if (state.focusMode) {
    state.focusMode = false;
    $("workspace").classList.remove("focus-mode");
  }
  state.activeTab = "syntax";
  updateTabButtons();
  renderInspector();
  const ta = $("customSentInput");
  if (ta) {
    ta.value = longest;
    runCustomSentenceAnalysis();
  }
}

// ===== WORD POPOVER =====
async function openWordPopup(word, cid, cx, cy) {
  const pop = $("wordPopup");
  const wClean = (word || "").trim();
  $("wpWord").textContent = wClean;
  $("wpPhon").textContent = "";
  // Always show pronunciation button immediately (works via Web Speech API + upgrades to MP3 if available!)
  $("wpAudioBtn").style.display = "inline-flex";
  $("wpAudioBtn").onclick = () => speakWord(wClean, state.currentPopupData?.audio || "");
  $("wpDefs").innerHTML = "";

  // Auto-pronounce immediately on word click when enabled!
  if (state.autoSpeak) {
    speakWord(wClean);
  }

  const left = Math.min(window.innerWidth - 364, Math.max(12, cx - 40));
  const top = Math.min(window.innerHeight - 280, Math.max(66, cy + 16));
  pop.style.left = left + "px";
  pop.style.top = top + "px";
  pop.classList.add("show");

  const cluster = cid ? state.lexicon[String(cid)] : null;
  if (cluster) {
    $("wpCn").textContent = cluster.cn;
    $("wpIelts").style.display = "block";
    $("wpIelts").innerHTML = `
      <div style="font-weight:700; color:var(--amber); margin-bottom:3px;">
        雅思考点词 · ${escapeHtml(cluster.tag)}
      </div>
      <div><span style="color:var(--text-secondary);">同义替换：</span>${escapeHtml(cluster.synonyms)}</div>
      ${cluster.note ? `<div style="margin-top:3px; color:var(--text-secondary);">${escapeHtml(cluster.note)}</div>` : ""}
    `;
  } else {
    $("wpCn").textContent = "查询中…";
    $("wpIelts").style.display = "none";
  }

  state.currentPopupData = {
    word: wClean,
    cn: cluster ? cluster.cn : "",
    phonetic: "",
    synonyms: cluster ? cluster.synonyms : "",
    note: cluster ? cluster.note : "",
  };
  updatePopupSaveBtn();

  try {
    const res = await fetch(`/api/lookup?word=${encodeURIComponent(wClean)}&mode=${encodeURIComponent(state.activeMode)}`);
    const info = await res.json();
    if ($("wpWord").textContent !== wClean) return;
    if (info.phonetic) $("wpPhon").textContent = info.phonetic;
    if (info.cn && (!cluster || !cluster.cn)) {
      $("wpCn").textContent = info.cn;
    } else if (info.cn && cluster && info.cn !== cluster.cn) {
      $("wpCn").textContent = `${cluster.cn} · ${info.cn}`;
    } else if (!cluster && !info.cn) {
      $("wpCn").textContent = "暂无简明释义";
    }
    if (info.audio) {
      state.currentPopupData.audio = info.audio;
      $("wpAudioBtn").style.display = "inline-flex";
      $("wpAudioBtn").onclick = () => speakWord(wClean, info.audio);
    }
    if (info.en_defs && info.en_defs.length) {
      $("wpDefs").innerHTML = info.en_defs
        .map((d) => `<div><strong>${escapeHtml(d.pos)}.</strong> ${escapeHtml(d.def)}</div>`)
        .join("");
    }
    if (info.ielts && !cluster) {
      const c = info.ielts;
      $("wpIelts").style.display = "block";
      $("wpIelts").innerHTML = `
        <div style="font-weight:700; color:var(--amber); margin-bottom:3px;">雅思考点词</div>
        <div>${escapeHtml(c.synonyms)}</div>
      `;
      state.currentPopupData.synonyms = c.synonyms;
      state.currentPopupData.note = c.note;
    }
    state.currentPopupData.phonetic = info.phonetic || "";
    state.currentPopupData.cn = info.cn || state.currentPopupData.cn;
  } catch {
    if (!cluster) $("wpCn").textContent = "查询失败";
  }
}

function updatePopupSaveBtn() {
  const btn = $("wpSaveBtn");
  if (!state.currentPopupData) return;
  const key = state.currentPopupData.word.toLowerCase();
  btn.textContent = state.savedVocab[key] ? "已在生词本" : "加入生词本";
}

function hideWordPopup() {
  $("wordPopup").classList.remove("show");
}

function saveWordToNotebook(item) {
  const key = item.word.trim().toLowerCase();
  state.savedVocab[key] = {
    word: item.word,
    cn: item.cn || "",
    phonetic: item.phonetic || "",
    synonyms: item.synonyms || "",
    note: item.note || "",
    mastered: false,
    added_at: getBeijingParts().dateStr,
  };
  saveLocal(LS_VOCAB, state.savedVocab);
  updateTopStats();
  updatePopupSaveBtn();
  if (state.activeTab === "vocab") renderInspector();
  showToast(`已收藏「${item.word}」到生词本`);
}

// ===== RIGHT INSPECTOR =====
function updateTabButtons() {
  document.querySelectorAll(".inspector-head .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === state.activeTab);
  });
}

function renderInspector() {
  const art = getDisplayArticle();
  const box = $("tabContent");
  if (!art) {
    box.innerHTML = `<div class="loading-state">选择左侧文章开始阅读</div>`;
    return;
  }

  if (state.activeTab === "vocab") {
    const hdrLabel = (state.modeInfo && state.modeInfo.vocab_header) || "雅思同义替换";
    box.innerHTML = `
      <div class="panel-subbar">
        <span>本篇提取 <strong style="color:var(--topic-accent);">${art.vocab.length}</strong> 组${escapeHtml(hdrLabel)}</span>
        <button class="btn btn-xs ${state.quizBlur ? "btn-active" : ""}" id="toggleQuizBlurBtn">
          ${state.quizBlur ? "关闭遮挡" : "遮挡自测"}
        </button>
      </div>
      <div class="${state.quizBlur ? "quiz-blur" : ""}">
        ${art.vocab
          .map((v) => {
            const saved = !!state.savedVocab[v.surface.toLowerCase()] || !!state.savedVocab[v.headword.toLowerCase()];
            const badgeText = v.is_mode_core && v.tag ? v.tag : (v.freq >= 3 ? "必考" : "高频");
            return `
              <div class="card">
                <div class="v-top">
                  <div>
                    <span class="v-word" style="cursor:pointer;" data-speak-word="${escapeHtml(v.surface)}" title="点击发音">${escapeHtml(v.surface)}</span>
                    <button class="speak-mini-btn" data-speak-word="${escapeHtml(v.surface)}" title="点击朗读发音">${SPEAKER_SVG}</button>
                    ${v.surface.toLowerCase() !== v.headword.toLowerCase() ? `<span class="v-head-hint">${escapeHtml(v.headword)}</span>` : ""}
                    <span class="freq-badge ${v.freq >= 3 ? "freq-3" : "freq-2"}">${escapeHtml(badgeText)}</span>
                  </div>
                  <button class="btn btn-xs ${saved ? "btn-active" : "btn-ghost"}" data-save-vid="${v.id}">
                    ${saved ? "已存" : "收藏"}
                  </button>
                </div>
                <div class="v-cn">${escapeHtml(v.cn)}</div>
                <div class="v-syns">
                  <span class="v-syns-lbl">${v.is_mode_core ? "核心替换 / 关联表达" : "高频同义替换"}</span>
                  ${escapeHtml(v.synonyms)}
                </div>
                ${v.note ? `<div class="v-note">${escapeHtml(v.note)}</div>` : ""}
              </div>
            `;
          })
          .join("")}
      </div>
    `;
    $("toggleQuizBlurBtn").addEventListener("click", () => {
      state.quizBlur = !state.quizBlur;
      renderInspector();
    });
    box.querySelectorAll("[data-save-vid]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const v = art.vocab.find((x) => String(x.id) === btn.dataset.saveVid);
        if (v) saveWordToNotebook({ word: v.surface, cn: v.cn, synonyms: v.synonyms, note: v.note });
      });
    });
    box.querySelectorAll("[data-speak-word]").forEach((el) => {
      el.addEventListener("click", (e) => {
        e.stopPropagation();
        speakWord(el.dataset.speakWord);
      });
    });
    return;
  }

  if (state.activeTab === "syntax") {
    box.innerHTML = `
      <div class="card custom-input-card">
        <div style="font-size:12.5px; font-weight:700; margin-bottom:6px; color:var(--topic-accent);">自定义长难句拆解</div>
        <textarea id="customSentInput" placeholder="粘贴任意英文长句，自动意群断句、提取主干并翻译…"></textarea>
        <div style="margin-top:7px; display:flex; justify-content:flex-end;">
          <button class="btn btn-xs btn-topic" id="runCustomSentBtn">开始拆解</button>
        </div>
        <div id="customSentResult" style="margin-top:8px;"></div>
      </div>

      <div class="panel-subbar">
        <span>本篇精选 <strong style="color:var(--topic-accent);">${art.complex_sentences.length}</strong> 句长难句</span>
        <button class="btn btn-xs" id="transAllSentsBtn">全部翻译</button>
      </div>

      <div>
        ${art.complex_sentences.map((s, idx) => renderSentenceCard(s, idx)).join("")}
      </div>
    `;

    $("runCustomSentBtn").addEventListener("click", runCustomSentenceAnalysis);
    $("transAllSentsBtn").addEventListener("click", async () => {
      for (let i = 0; i < art.complex_sentences.length; i++) {
        await loadSentenceTranslation(i, art.complex_sentences[i].sentence);
      }
    });
    box.querySelectorAll("[data-trans-sent]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.transSent);
        loadSentenceTranslation(idx, art.complex_sentences[idx].sentence);
      });
    });
    return;
  }

  if (state.activeTab === "stats") {
    const doneList = Object.values(state.readArticles).reverse();
    const doneToday = state.articles.filter((a) => !!state.readArticles[a.id]).length;
    const pct = Math.round((doneToday / Math.max(state.articles.length, 1)) * 100);
    box.innerHTML = `
      <div class="card stats-hero-card">
        <div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:10px;">
          <span style="font-size:14.5px; font-weight:700;">今日精读进度</span>
          <span style="font-size:13px; font-weight:700;">${doneToday} / 10 篇</span>
        </div>
        <div style="height:8px; background:rgba(255,255,255,0.22); border-radius:99px; overflow:hidden; margin-bottom:10px;">
          <div style="width:${pct}%; height:100%; background:#FFFFFF; border-radius:99px;"></div>
        </div>
        <div style="font-size:11.5px; color:rgba(255,255,255,0.86);">
          最近刷新（北京时间）：${escapeHtml(state.refreshedAt)} · 个人数据仅存本机浏览器
        </div>
      </div>

      <div class="card">
        <div style="font-size:13px; font-weight:700; margin-bottom:8px; color:var(--text);">${escapeHtml((state.modeInfo && state.modeInfo.name) || "雅思阅读")} WPM 语速参考</div>
        <div style="font-size:12px; line-height:1.8; color:var(--text-secondary);">
          ${((state.modeInfo && state.modeInfo.wpm_guide) || [
            ["160–200 WPM", "雅思阅读 6.5 分基准"],
            ["200–240 WPM", "雅思阅读 7.5 分黄金线"],
            ["240+ WPM", "雅思阅读 8.5+ 意群扫读"],
          ])
            .map((row, idx) => `<strong style="color:${["#0284C7", "#0D9488", "#D97706"][idx] || "#2563EB"};">${escapeHtml(row[0])}</strong> · ${escapeHtml(row[1])}`)
            .join("<br>")}
        </div>
      </div>

      <div class="card">
        <div style="font-size:13px; font-weight:700; margin-bottom:8px;">阅读记录 (${doneList.length})</div>
        ${
          doneList.length === 0
            ? `<div style="font-size:12px; color:var(--text-tertiary);">读完文章后点击「完成打卡」，此处会记录你的阅读语速。</div>`
            : doneList
                .slice(0, 15)
                .map(
                  (r) => `
                  <div style="padding:7px 0; border-top:1px solid var(--hairline); font-size:12px;">
                    <div style="font-weight:600; color:var(--text);">${escapeHtml(r.title)}</div>
                    <div style="color:var(--text-tertiary); margin-top:2px;">
                      ${escapeHtml(r.date)} · ${escapeHtml(r.topic)} ${r.wpm ? `· <strong style="color:var(--topic-accent);">${r.wpm} WPM</strong>` : ""}
                    </div>
                  </div>
                `
                )
                .join("")
        }
      </div>
    `;
  }
}

function renderSentenceCard(s, idx) {
  const chunkedHtml = escapeHtml(s.chunked).replace(/\s\/\s/g, ' <span class="slash-mark">/</span> ');
  const featsHtml = (s.features || [])
    .map(
      (f) => `
      <div class="s-feat">
        <span class="s-feat-title">${escapeHtml(f.type)}</span>
        ${(f.triggers || []).map((t) => `<span class="s-feat-code">${escapeHtml(t)}</span>`).join("")}
        <div style="margin-top:2px;">${escapeHtml(f.tip)}</div>
      </div>
    `
    )
    .join("");
  const cachedZh = state.zhCache[s.sentence];

  return `
    <div class="card sent-card">
      <div class="s-meta-row">
        <span class="s-index">长难句 ${idx + 1}</span>
        <span>${s.word_count} 词</span>
      </div>
      <div class="s-chunked">${chunkedHtml}</div>
      <div class="s-skeleton">
        <span class="s-skeleton-lbl">核心主干提炼</span>
        ${escapeHtml(s.skeleton)}
      </div>
      ${featsHtml}
      <div style="margin-top:8px;">
        <button class="btn btn-xs" data-trans-sent="${idx}">参考译文</button>
      </div>
      <div class="s-zh" id="sentZh_${idx}" style="display:${cachedZh ? "block" : "none"};">${escapeHtml(cachedZh || "")}</div>
    </div>
  `;
}

async function loadSentenceTranslation(idx, sentence) {
  const box = $(`sentZh_${idx}`);
  if (!box) return;
  box.style.display = "block";
  if (state.zhCache[sentence]) {
    box.textContent = state.zhCache[sentence];
    return;
  }
  box.textContent = "翻译中…";
  try {
    const res = await fetch("/api/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: sentence }),
    });
    const data = await res.json();
    state.zhCache[sentence] = data.zh;
    box.textContent = data.zh;
  } catch {
    box.textContent = "翻译失败";
  }
}

async function runCustomSentenceAnalysis() {
  const text = ($("customSentInput").value || "").trim();
  if (!text) return;
  const out = $("customSentResult");
  out.innerHTML = `<div style="font-size:12px; color:var(--text-tertiary);">正在分析句法…</div>`;
  try {
    const res = await fetch("/api/analyze-sentence", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sentence: text }),
    });
    const info = await res.json();
    if (info.zh) state.zhCache[info.sentence] = info.zh;
    out.innerHTML = renderSentenceCard(info, 99).replace("长难句 100", "拆解结果");
  } catch {
    out.innerHTML = `<div style="font-size:12px; color:var(--text-secondary);">拆解失败</div>`;
  }
}

// ===== VOCAB NOTEBOOK =====
function openNotebook() {
  $("notebookBackdrop").classList.add("show");
  renderNotebook();
}
function closeNotebook() {
  $("notebookBackdrop").classList.remove("show");
}

function renderNotebook() {
  const body = $("notebookBody");
  const list = Object.values(state.savedVocab).reverse();

  if (!list.length) {
    body.innerHTML = `<div class="loading-state">生词本为空<br><br>阅读时点击任意单词即可一键收藏至此，数据私密保存在你自己的浏览器中。</div>`;
    return;
  }

  if (state.flashcardMode) {
    const idx = state.flashcardIdx % list.length;
    const item = list[idx];
    body.innerHTML = `
      <div style="display:flex; justify-content:space-between; margin-bottom:10px; font-size:12px; color:var(--text-secondary);">
        <span>闪卡 ${idx + 1} / ${list.length}</span>
        <span>${item.mastered ? "已掌握" : "待复习"}</span>
      </div>
      <div class="flashcard" id="fcCard">
        <div class="fc-word">${escapeHtml(item.word)} <button class="speak-mini-btn" id="fcSpeakBtn" title="点击发音">${SPEAKER_SVG}</button></div>
        ${item.phonetic ? `<div style="color:var(--text-tertiary); font-size:13px;">${escapeHtml(item.phonetic)}</div>` : ""}
        ${
          state.flashcardFlipped
            ? `<div class="fc-back">
                 <div><strong style="color:var(--text);">释义：</strong>${escapeHtml(item.cn || "—")}</div>
                 ${item.synonyms ? `<div style="margin-top:6px;"><strong style="color:var(--text);">同义替换：</strong>${escapeHtml(item.synonyms)}</div>` : ""}
               </div>`
            : `<div class="fc-hint" style="margin-top:10px;">点击卡片翻转</div>`
        }
      </div>
      <div style="display:flex; justify-content:space-between; gap:8px;">
        <button class="btn" id="fcPrev">上一个</button>
        <button class="btn btn-active" id="fcMaster">${item.mastered ? "取消掌握" : "标记已掌握"}</button>
        <button class="btn btn-topic" id="fcNext">下一个</button>
      </div>
    `;
    $("fcCard").addEventListener("click", () => {
      state.flashcardFlipped = !state.flashcardFlipped;
      renderNotebook();
    });
    $("fcSpeakBtn").addEventListener("click", (e) => {
      e.stopPropagation();
      speakWord(item.word);
    });
    $("fcPrev").addEventListener("click", () => {
      state.flashcardIdx = (state.flashcardIdx - 1 + list.length) % list.length;
      state.flashcardFlipped = false;
      renderNotebook();
    });
    $("fcNext").addEventListener("click", () => {
      state.flashcardIdx = (state.flashcardIdx + 1) % list.length;
      state.flashcardFlipped = false;
      renderNotebook();
    });
    $("fcMaster").addEventListener("click", () => {
      toggleMastered(item.word);
      renderNotebook();
    });
    return;
  }

  body.innerHTML = list
    .map(
      (item) => `
      <div class="card" style="${item.mastered ? "opacity:0.55;" : ""}">
        <div class="v-top">
          <div>
            <span class="v-word" style="cursor:pointer;" data-nb-speak="${escapeHtml(item.word)}">${escapeHtml(item.word)}</span>
            <button class="speak-mini-btn" data-nb-speak="${escapeHtml(item.word)}" title="点击发音">${SPEAKER_SVG}</button>
            <span class="v-head-hint">${escapeHtml(item.phonetic || "")}</span>
          </div>
          <div style="display:flex; gap:4px;">
            <button class="btn btn-xs ${item.mastered ? "btn-active" : "btn-ghost"}" data-nb-master="${escapeHtml(item.word)}">
              ${item.mastered ? "已掌握" : "掌握"}
            </button>
            <button class="btn btn-xs btn-ghost" data-nb-del="${escapeHtml(item.word)}">删除</button>
          </div>
        </div>
        <div class="v-cn">${escapeHtml(item.cn || "")}</div>
        ${item.synonyms ? `<div class="v-syns">${escapeHtml(item.synonyms)}</div>` : ""}
      </div>
    `
    )
    .join("");

  body.querySelectorAll("[data-nb-master]").forEach((b) => {
    b.addEventListener("click", () => {
      toggleMastered(b.dataset.nbMaster);
      renderNotebook();
    });
  });
  body.querySelectorAll("[data-nb-del]").forEach((b) => {
    b.addEventListener("click", () => {
      deleteSavedWord(b.dataset.nbDel);
      renderNotebook();
    });
  });
  body.querySelectorAll("[data-nb-speak]").forEach((b) => {
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      speakWord(b.dataset.nbSpeak);
    });
  });
}

function toggleMastered(word) {
  const key = word.toLowerCase();
  if (state.savedVocab[key]) {
    state.savedVocab[key].mastered = !state.savedVocab[key].mastered;
    saveLocal(LS_VOCAB, state.savedVocab);
  }
}

function deleteSavedWord(word) {
  delete state.savedVocab[word.toLowerCase()];
  saveLocal(LS_VOCAB, state.savedVocab);
  updateTopStats();
}

function exportVocabMarkdown() {
  const list = Object.values(state.savedVocab);
  if (!list.length) {
    showToast("生词本为空");
    return;
  }
  const lines = [
    `# IELTS Daily 生词本（${state.beijingDate}）`,
    "",
    "| 单词 | 音标 | 中文释义 | 雅思同义替换 | 状态 |",
    "| :--- | :--- | :--- | :--- | :--- |",
    ...list.map(
      (v) =>
        `| **${v.word}** | ${v.phonetic || ""} | ${(v.cn || "").replace(/\|/g, "/")} | ${(v.synonyms || "").replace(/\|/g, "/")} | ${v.mastered ? "已掌握" : "待复习"} |`
    ),
  ];
  const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `IELTS_Daily_Vocab_${state.beijingDate}.md`;
  a.click();
  showToast("已导出 Markdown 生词本");
}

// ===== BOOTSTRAP =====
document.addEventListener("DOMContentLoaded", async () => {
  const savedTheme = localStorage.getItem(LS_THEME) || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  document.querySelectorAll("[data-set-theme]").forEach((b) => {
    b.classList.toggle("active", b.dataset.setTheme === savedTheme);
    b.addEventListener("click", () => {
      const th = b.dataset.setTheme;
      document.documentElement.setAttribute("data-theme", th);
      localStorage.setItem(LS_THEME, th);
      document.querySelectorAll("[data-set-theme]").forEach((x) => x.classList.toggle("active", x === b));
    });
  });

  document.querySelectorAll(".inspector-head .seg-btn").forEach((b) => {
    b.addEventListener("click", () => {
      state.activeTab = b.dataset.tab;
      updateTabButtons();
      renderInspector();
    });
  });

  $("manualRefreshBtn").addEventListener("click", triggerManualRefresh);
  $("openNotebookBtn").addEventListener("click", openNotebook);
  $("closeNotebookBtn").addEventListener("click", closeNotebook);
  $("notebookBackdrop").addEventListener("click", (e) => {
    if (e.target === $("notebookBackdrop")) closeNotebook();
  });
  $("toggleFlashcardBtn").addEventListener("click", () => {
    state.flashcardMode = !state.flashcardMode;
    state.flashcardFlipped = false;
    $("toggleFlashcardBtn").classList.toggle("btn-active", state.flashcardMode);
    renderNotebook();
  });
  $("exportVocabBtn").addEventListener("click", exportVocabMarkdown);

  $("wpClose").addEventListener("click", hideWordPopup);
  $("wpSaveBtn").addEventListener("click", () => {
    if (state.currentPopupData) saveWordToNotebook(state.currentPopupData);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      hideWordPopup();
      closeNotebook();
    }
  });

  document.querySelectorAll("#examModeSwitcher .mode-btn").forEach((b) => {
    b.addEventListener("click", () => switchExamMode(b.dataset.mode));
  });

  state.activeMode = _detectInitialMode();
  updateModeSwitcherUI();

  startBeijingClock();
  await Promise.all([loadLexicon(state.activeMode), loadDailyArticles(state.activeMode)]);
});
