// IELTS Daily — Vibrant Apple Editorial Luxury Reader (Dynamic Topic Tinting + Multi-User Privacy)

const LS_READ = "ielts_daily_read_v2";
const LS_VOCAB = "ielts_daily_vocab_v2";
const LS_THEME = "ielts_daily_theme_v3";
const LS_AUTOSPEAK = "ielts_daily_autospeak_v1";
const LS_MODE = "ielts_daily_mode_v1";
const LS_BATCHES = "ielts_daily_user_batches_v1";
const LS_WORD_GOAL = "ielts_daily_word_goal_v1";
const LS_META = "ielts_daily_meta_v1";
const LS_AUDIO_PREF = "ielts_daily_audio_pref_v1";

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

// Bright, vivid, luminous Apple editorial gradients + topic-harmonized photo scrims — ZERO red!
const TOPIC_THEMES = {
  cn_culture: {
    accent: "#0F766E",
    soft: "rgba(15, 118, 110, 0.12)",
    grad: "linear-gradient(135deg, #047857 0%, #0D9488 48%, #0284C7 100%)",
    scrim: "linear-gradient(108deg, rgba(6, 44, 38, 0.88) 0%, rgba(15, 118, 110, 0.56) 48%, rgba(2, 132, 199, 0.18) 100%)",
  },
  ecology: {
    accent: "#0D9488",
    soft: "rgba(13, 148, 136, 0.11)",
    grad: "linear-gradient(135deg, #0D9488 0%, #14B8A6 52%, #0EA5E9 100%)",
    scrim: "linear-gradient(108deg, rgba(8, 47, 56, 0.88) 0%, rgba(13, 148, 136, 0.56) 48%, rgba(14, 165, 233, 0.20) 100%)",
  },
  biology: {
    accent: "#16A34A",
    soft: "rgba(22, 163, 74, 0.11)",
    grad: "linear-gradient(135deg, #15803D 0%, #22C55E 52%, #14B8A6 100%)",
    scrim: "linear-gradient(108deg, rgba(10, 46, 28, 0.88) 0%, rgba(21, 128, 61, 0.56) 48%, rgba(20, 184, 166, 0.20) 100%)",
  },
  tech: {
    accent: "#2563EB",
    soft: "rgba(37, 99, 235, 0.11)",
    grad: "linear-gradient(135deg, #1D4ED8 0%, #2563EB 52%, #06B6D4 100%)",
    scrim: "linear-gradient(108deg, rgba(15, 23, 56, 0.88) 0%, rgba(29, 78, 216, 0.58) 48%, rgba(6, 182, 212, 0.20) 100%)",
  },
  health: {
    accent: "#059669",
    soft: "rgba(5, 150, 105, 0.11)",
    grad: "linear-gradient(135deg, #047857 0%, #10B981 52%, #06B6D4 100%)",
    scrim: "linear-gradient(108deg, rgba(6, 46, 38, 0.88) 0%, rgba(4, 120, 87, 0.56) 48%, rgba(6, 182, 212, 0.20) 100%)",
  },
  history: {
    accent: "#D97706",
    soft: "rgba(217, 119, 6, 0.11)",
    grad: "linear-gradient(135deg, #B45309 0%, #D97706 52%, #F59E0B 100%)",
    scrim: "linear-gradient(108deg, rgba(46, 28, 12, 0.88) 0%, rgba(146, 64, 14, 0.56) 48%, rgba(217, 119, 6, 0.20) 100%)",
  },
  education: {
    accent: "#6366F1",
    soft: "rgba(99, 102, 241, 0.11)",
    grad: "linear-gradient(135deg, #4338CA 0%, #6366F1 52%, #8B5CF6 100%)",
    scrim: "linear-gradient(108deg, rgba(24, 21, 66, 0.88) 0%, rgba(67, 56, 202, 0.58) 48%, rgba(139, 92, 246, 0.22) 100%)",
  },
  business: {
    accent: "#0284C7",
    soft: "rgba(2, 132, 199, 0.11)",
    grad: "linear-gradient(135deg, #0369A1 0%, #0284C7 52%, #38BDF8 100%)",
    scrim: "linear-gradient(108deg, rgba(12, 34, 58, 0.88) 0%, rgba(3, 105, 161, 0.58) 48%, rgba(56, 189, 248, 0.20) 100%)",
  },
  urban: {
    accent: "#4F46E5",
    soft: "rgba(79, 70, 229, 0.11)",
    grad: "linear-gradient(135deg, #3730A3 0%, #4F46E5 52%, #0EA5E9 100%)",
    scrim: "linear-gradient(108deg, rgba(19, 20, 58, 0.88) 0%, rgba(55, 48, 163, 0.58) 48%, rgba(14, 165, 233, 0.22) 100%)",
  },
  culture: {
    accent: "#7C3AED",
    soft: "rgba(124, 58, 237, 0.11)",
    grad: "linear-gradient(135deg, #6D28D9 0%, #8B5CF6 52%, #A855F7 100%)",
    scrim: "linear-gradient(108deg, rgba(34, 18, 68, 0.88) 0%, rgba(109, 40, 217, 0.56) 48%, rgba(168, 85, 247, 0.22) 100%)",
  },
  agriculture: {
    accent: "#0891B2",
    soft: "rgba(8, 145, 178, 0.11)",
    grad: "linear-gradient(135deg, #0E7490 0%, #06B6D4 52%, #10B981 100%)",
    scrim: "linear-gradient(108deg, rgba(8, 46, 56, 0.88) 0%, rgba(14, 116, 144, 0.56) 48%, rgba(16, 185, 129, 0.20) 100%)",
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
  root.style.setProperty("--topic-scrim", t.scrim || TOPIC_THEMES.tech.scrim);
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
  activeView: "discovery",       // discovery | studio
  activeMoodFilter: "all",
  slimBriefCollapsed: false,
  _teaserPlayingId: null,
  _teaserAudio: null,
  _scrollMilestone50: false,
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
  wordGoal: Number(loadLocal(LS_WORD_GOAL, 5000)) || 5000,
  meta: loadLocal(LS_META, { audio_finished: 0, unlocked_badges: [] }),
  audioPref: loadLocal(LS_AUDIO_PREF, { voice: "uk_f", rate: 1.0 }),
  autoSpeak: loadLocal(LS_AUTOSPEAK, true),
  highlightOn: true,
  focusMode: false,
  quizBlur: false,
  vocabShowAll: false,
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
  nbFilter: "all",       // all | due | mastered
  nbSyncOpen: false,
  quizCache: {},         // `${mode}:${aid}` -> quiz payload
  quizAnswers: {},       // `${mode}:${aid}` -> { qIdx: optIdx }
  quizSubmitted: {},     // `${mode}:${aid}` -> boolean
  selectedText: "",
  mobileView: "reader",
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
    if (
      state.beijingDate &&
      p.dateStr !== state.beijingDate &&
      state._autoTriggeredForDate !== p.dateStr &&
      !state._autoTriggering
    ) {
      state._autoTriggering = true;
      state._autoTriggeredForDate = p.dateStr;
      showToast("已进入北京时间新的一天，正在后台为您更新今日 10 篇外刊…");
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
  document.querySelectorAll("#examModeSwitcher .mode-btn, #discoveryModeBar .dmode-btn").forEach((b) => {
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

function stopDiscoveryTeaser() {
  if (state._teaserAudio) {
    try { state._teaserAudio.pause(); } catch {}
  }
  state._teaserPlayingId = null;
  document.querySelectorAll(".fc-teaser-btn.playing").forEach((b) => {
    b.classList.remove("playing");
    b.textContent = "▶ 15s 导听";
  });
}

async function playDiscoveryTeaser(aid, btnEl) {
  const art = state.articles.find((x) => x.id === aid);
  if (!art) return;
  if (state._teaserPlayingId === aid) {
    stopDiscoveryTeaser();
    return;
  }
  stopDiscoveryTeaser();
  stopFullArticleAudio(true);

  const firstPara = (art.paragraphs && art.paragraphs[0] && art.paragraphs[0].raw) || art.excerpt_summary || art.title;
  const clip = firstPara.slice(0, 210);
  state._teaserPlayingId = aid;
  if (btnEl) {
    btnEl.classList.add("playing");
    btnEl.textContent = "⏸ 导听中…";
  }
  try {
    const url = await _fetchParaBlobUrl(clip, (state.audioPref && state.audioPref.voice) || "uk_f");
    if (state._teaserPlayingId !== aid) return;
    if (!state._teaserAudio) state._teaserAudio = new Audio();
    const audio = state._teaserAudio;
    audio.pause();
    audio.src = url;
    audio.onended = () => { if (state._teaserPlayingId === aid) stopDiscoveryTeaser(); };
    audio.onerror = () => { if (state._teaserPlayingId === aid) stopDiscoveryTeaser(); };
    await audio.play();
  } catch {
    stopDiscoveryTeaser();
    showToast("音频导听加载失败，可直接进入正文播放");
  }
}

function setActiveView(view) {
  const v = view === "studio" ? "studio" : "discovery";
  if (v === "studio") stopDiscoveryTeaser();
  state.activeView = v;
  document.body.setAttribute("data-active-view", v);
  const dBtn = $("navViewDiscovery");
  const sBtn = $("navViewStudio");
  if (dBtn) dBtn.classList.toggle("active", v === "discovery");
  if (sBtn) sBtn.classList.toggle("active", v === "studio");
  const mobKey = v === "discovery" ? "discovery" : (state.mobileView === "inspector" ? "inspector" : "reader");
  document.querySelectorAll("#mobileTabbar .mob-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.mobView === mobKey);
  });
}

function _buildFusionCardHTML(a, variant = "standard") {
  const th = getTopicTheme(a.topic.id);
  const isDone = !!state.readArticles[a.id];
  const hasCnHook = !!(a.cn_hook && a.cn_hook.trim());
  const hook = hasCnHook ? a.cn_hook : a.title;
  const tmins = a.target_minutes || Math.max(2, Math.round((a.word_count || 600) / 150));
  const topicShort = (a.topic.name || "").split("、")[0];
  const hasCover = !!a.cover_url;
  const imgTag = hasCover
    ? `<img class="fc-bg" src="${escapeHtml(a.cover_url)}" alt="${escapeHtml(a.topic.en)}" loading="lazy" decoding="async" />`
    : "";

  const isSide = variant === "flagship" || variant === "wide";
  const overlayHtml = isSide
    ? `<div class="fc-blur-left"></div><div class="${variant === "flagship" ? "fc-scrim-left-obsidian" : "fc-scrim-left-teal"}"></div>`
    : `<div class="fc-blur-bottom"></div><div class="fc-scrim-bottom"></div>`;

  const bodyCls = variant === "hero" ? "fc-body is-hero" : isSide ? "fc-body is-side" : "fc-body";
  const cardCls = `fusion-card${variant === "flagship" ? " is-flagship-dark" : ""}`;
  const isPlaying = state._teaserPlayingId === a.id;

  return `
    <article class="${cardCls}" data-disc-aid="${a.id}" style="--card-fallback-grad:${th.grad};">
      ${imgTag}
      ${overlayHtml}
      <div class="${bodyCls}">
        <div class="fc-top-row">
          <span class="fc-tag" style="background:${th.grad};">${escapeHtml(topicShort)}</span>
          ${a.mood_tags && a.mood_tags[0] && a.mood_tags[0] !== topicShort ? `<span class="fc-tag" style="background:rgba(255,255,255,0.18); backdrop-filter:blur(8px);">${escapeHtml(a.mood_tags[0])}</span>` : ""}
          ${isDone ? `<span class="fc-done-badge">✓ 已读</span>` : ""}
        </div>
        <div class="fc-hook">${escapeHtml(hook)}</div>
        ${variant !== "compact" && hasCnHook ? `<div class="fc-en-sub">${escapeHtml(a.title)}</div>` : ""}
        <div class="fc-footer">
          <span class="fc-meta">约 ${tmins} 分钟 · ${a.word_count} 词</span>
          <div class="fc-actions">
            ${variant === "hero" || variant === "flagship" ? `<button class="fc-teaser-btn ${isPlaying ? "playing" : ""}" data-teaser-aid="${a.id}">${isPlaying ? "⏸ 导听中…" : "▶ 15s 导听"}</button>` : ""}
            ${variant === "hero" ? `<button class="fc-read-btn" data-open-aid="${a.id}">立即精读 →</button>` : ""}
          </div>
        </div>
      </div>
    </article>
  `;
}

function renderDiscoveryView() {
  const grid = $("discoveryGrid");
  const moodBar = $("discoveryMoodBar");
  const metaEl = $("discoveryDateMeta");
  if (!grid) return;

  const modeName = (state.modeInfo && state.modeInfo.name) || "雅思 A类";
  if (metaEl) {
    metaEl.textContent = `${state.beijingDate || "--"} · ${modeName} · 第 ${state.batchNum || 1} 批 · 3 秒扫完今日 10 篇看点，点任意大片直接进入纸质精读`;
  }

  // Build dynamic mood filter pills present in current 10 articles
  if (moodBar) {
    const moodOrder = ["3分钟快读", "颠覆认知", "东方文化", "前沿科技", "职场与思维"];
    const present = moodOrder.filter((m) => state.articles.some((a) => (a.mood_tags || []).includes(m)));
    const pills = [
      `<button class="mood-pill ${state.activeMoodFilter === "all" ? "active" : ""}" data-mood="all">全部 ${state.articles.length} 篇</button>`,
      ...present.map(
        (m) => `<button class="mood-pill ${state.activeMoodFilter === m ? "active" : ""}" data-mood="${escapeHtml(m)}">${escapeHtml(m)}</button>`
      ),
    ];
    moodBar.innerHTML = pills.join("");
    moodBar.querySelectorAll(".mood-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeMoodFilter = btn.dataset.mood;
        renderDiscoveryView();
      });
    });
  }

  const filtered =
    state.activeMoodFilter === "all"
      ? state.articles
      : state.articles.filter((a) => (a.mood_tags || []).includes(state.activeMoodFilter));

  if (!filtered.length) {
    grid.innerHTML = `<div class="loading-state">该心情标签下暂无文章，点击「全部」查看今日 10 篇精选</div>`;
    return;
  }

  if (filtered.length >= 5) {
    const topHtml = `
      <div class="bento-top">
        ${_buildFusionCardHTML(filtered[0], "hero")}
        <div class="bento-right-stack">
          ${_buildFusionCardHTML(filtered[1], "flagship")}
          ${_buildFusionCardHTML(filtered[2], "wide")}
          <div class="bento-pair">
            ${_buildFusionCardHTML(filtered[3], "compact")}
            ${_buildFusionCardHTML(filtered[4], "compact")}
          </div>
        </div>
      </div>
    `;
    const rest = filtered.slice(5);
    const moreHtml = rest.length
      ? `<div class="bento-more">${rest.map((a) => _buildFusionCardHTML(a, "standard")).join("")}</div>`
      : "";
    grid.innerHTML = topHtml + moreHtml;
  } else {
    grid.innerHTML = `<div class="bento-more">${filtered.map((a, i) => _buildFusionCardHTML(a, i === 0 ? "hero" : "standard")).join("")}</div>`;
  }

  grid.querySelectorAll("[data-teaser-aid]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      playDiscoveryTeaser(btn.dataset.teaserAid, btn);
    });
  });
  grid.querySelectorAll("[data-disc-aid]").forEach((card) => {
    card.addEventListener("click", () => {
      selectArticle(card.dataset.discAid, true);
    });
  });
}

function renderSlimBriefBar() {
  const chipsEl = $("slimBriefChips");
  if (!chipsEl) return;
  chipsEl.innerHTML = state.articles
    .map((a) => {
      const th = getTopicTheme(a.topic.id);
      const isActive = a.id === state.activeArticleId;
      const lbl = a.short_cn_label || (a.topic.name || "").split("、")[0];
      return `
        <button class="brief-chip ${isActive ? "active" : ""}" data-brief-aid="${a.id}" title="${escapeHtml(a.cn_hook || a.title)}">
          <span class="brief-dot" style="background:${th.accent};"></span>
          <span>${escapeHtml(lbl)} · ${a.target_minutes || Math.max(2, Math.round((a.word_count || 600) / 150))}min</span>
        </button>
      `;
    })
    .join("");
  chipsEl.querySelectorAll(".brief-chip").forEach((b) => {
    b.addEventListener("click", () => selectArticle(b.dataset.briefAid, true));
  });
}

async function switchExamMode(mode) {
  if (!["ielts_a", "ielts_g", "cet", "kaoyan"].includes(mode)) return;
  if (mode === state.activeMode && state.articles.length > 0) return;
  stopFullArticleAudio(true);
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
  const dg = $("discoveryGrid");
  if (dg) dg.innerHTML = `<div class="loading-state"><div class="spinner"></div><div>正在切换至所选频道今日 10 篇…</div></div>`;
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

async function loadDailyArticles(mode = state.activeMode, _pollAttempt = 0) {
  try {
    const userBatch = _getUserBatch(mode);
    const res = await fetch(`/api/daily?mode=${encodeURIComponent(mode)}&batch=${userBatch}`);
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    state.modePayloads[mode] = data;
    if (mode === state.activeMode) {
      if (_pollAttempt === 0) {
        applyDailyPayload(data);
      } else {
        // Silent hot-swap of freshly generated Gemini Chinese hooks / reading questions without resetting user reading position!
        const prevId = state.activeArticleId;
        state.articles = data.articles || state.articles;
        renderArticleList();
        renderDiscoveryView();
        renderSlimBriefBar();
        if (prevId && state.articles.some((a) => a.id === prevId) && state.activeView === "studio") {
          const curArt = getActiveArticle();
          const heroHook = document.querySelector(".article-cn-hook");
          if (curArt && curArt.cn_hook && !heroHook) {
            renderReaderView();
          }
        }
      }
      // If backend is still enriching Gemini hooks in the background, silently re-check once after 3.5s & 7.5s
      if (data.refreshing && _pollAttempt < 2) {
        clearTimeout(state._enrichPollTimer);
        state._enrichPollTimer = setTimeout(() => {
          if (state.activeMode === mode) {
            loadDailyArticles(mode, _pollAttempt + 1);
          }
        }, _pollAttempt === 0 ? 3500 : 5000);
      }
    }
  } catch (e) {
    if (_pollAttempt === 0) {
      $("articleList").innerHTML = `<div class="loading-state">加载失败：${escapeHtml(e.message)}<br><br><button class="btn btn-primary" onclick="loadDailyArticles()">重试</button></div>`;
    }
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
  state.activeMoodFilter = "all";

  updateTopStats();
  renderTopicFilters();
  renderArticleList();
  renderDiscoveryView();

  if (state.articles.length > 0) {
    selectArticle(state.articles[0].id, false);
  }
  renderSlimBriefBar();
}

function updateTopStats() {
  const m = computeReadingMetrics();
  const doneToday = state.articles.filter((a) => !!state.readArticles[a.id]).length;
  $("todayDone").textContent = doneToday;
  const twEl = $("totalWordsTop");
  if (twEl) twEl.textContent = m.totalWords.toLocaleString();
  $("avgWpm").textContent = m.avgWpm || "--";
  $("savedCount").textContent = m.savedCount;
}

// ===== READING METRICS, WORD GOALS, ACHIEVEMENT BADGES & SHARE POSTER =====
function computeReadingMetrics() {
  const recs = Object.values(state.readArticles || {});
  const today = state.beijingDate || getBeijingParts().dateStr;
  let totalWords = 0;
  let todayWords = 0;
  let todayCount = 0;
  let maxWpm = 0;
  let cnCultureCount = 0;
  const wpms = [];
  const datesSet = new Set();

  recs.forEach((r) => {
    const wc = Number(r.word_count) || 620;
    totalWords += wc;
    if (r.date) datesSet.add(r.date);
    if (r.date === today) {
      todayWords += wc;
      todayCount += 1;
    }
    if (r.wpm && r.wpm > 40) {
      wpms.push(r.wpm);
      if (r.wpm > maxWpm) maxWpm = r.wpm;
    }
    if (r.topic_id === "cn_culture" || (r.topic && r.topic.includes("中国传统文化"))) {
      cnCultureCount += 1;
    }
  });

  // Compute consecutive Beijing-day streak ending today (or yesterday)
  const sortedDates = Array.from(datesSet).sort().reverse();
  let streakDays = 0;
  if (sortedDates.length) {
    const toDayNum = (ds) => Math.floor(Date.parse(ds + "T00:00:00Z") / 86400000);
    const todayNum = toDayNum(today);
    const firstNum = toDayNum(sortedDates[0]);
    if (todayNum - firstNum <= 1) {
      streakDays = 1;
      let prev = firstNum;
      for (let i = 1; i < sortedDates.length; i++) {
        const cur = toDayNum(sortedDates[i]);
        if (prev - cur === 1) {
          streakDays += 1;
          prev = cur;
        } else {
          break;
        }
      }
    }
  }

  const avgWpm = wpms.length ? Math.round(wpms.reduce((a, b) => a + b, 0) / wpms.length) : 0;
  const savedCount = Object.keys(state.savedVocab || {}).length;
  const audioFinished = Number((state.meta && state.meta.audio_finished) || 0);
  const wordGoal = Math.max(500, Number(state.wordGoal) || 5000);
  const goalPct = Math.min(100, Math.round((totalWords / wordGoal) * 100));

  return {
    totalArticles: recs.length,
    totalWords,
    todayWords,
    todayCount,
    streakDays,
    avgWpm,
    maxWpm,
    savedCount,
    audioFinished,
    cnCultureCount,
    wordGoal,
    goalPct,
    today,
  };
}

const BADGE_SVG = {
  flag: `<svg viewBox="0 0 24 24"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/></svg>`,
  target: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>`,
  book: `<svg viewBox="0 0 24 24"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>`,
  zap: `<svg viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>`,
  award: `<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/></svg>`,
  headphones: `<svg viewBox="0 0 24 24"><path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3z"/><path d="M3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/></svg>`,
  compass: `<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>`,
  layers: `<svg viewBox="0 0 24 24"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>`,
};

function computeBadges(m) {
  const defs = [
    { id: "first_read", name: "初露锋芒", desc: "完成第 1 篇打卡", progress: `${Math.min(m.totalArticles, 1)}/1 篇`, ok: m.totalArticles >= 1, icon: "flag", grad: "linear-gradient(135deg,#2563EB,#06B6D4)" },
    { id: "word_goal", name: "目标达成", desc: `达成 ${m.wordGoal.toLocaleString()} 词目标`, progress: `${m.goalPct}%`, ok: m.totalWords >= m.wordGoal, icon: "target", grad: "linear-gradient(135deg,#059669,#14B8A6)" },
    { id: "w_1k", name: "千词启程", desc: "累计精读 1,000 词", progress: `${Math.min(m.totalWords, 1000).toLocaleString()}/1千`, ok: m.totalWords >= 1000, icon: "book", grad: "linear-gradient(135deg,#0284C7,#38BDF8)" },
    { id: "w_5k", name: "五千词行者", desc: "累计精读 5,000 词", progress: `${Math.min(m.totalWords, 5000).toLocaleString()}/5千`, ok: m.totalWords >= 5000, icon: "layers", grad: "linear-gradient(135deg,#4F46E5,#06B6D4)" },
    { id: "w_10k", name: "万词破局", desc: "累计精读 10,000 词", progress: `${Math.min(m.totalWords, 10000).toLocaleString()}/1万`, ok: m.totalWords >= 10000, icon: "award", grad: "linear-gradient(135deg,#7C3AED,#2563EB)" },
    { id: "w_30k", name: "三万词宗师", desc: "累计精读 30,000 词", progress: `${Math.min(m.totalWords, 30000).toLocaleString()}/3万`, ok: m.totalWords >= 30000, icon: "award", grad: "linear-gradient(135deg,#D97706,#F59E0B)" },
    { id: "daily_3", name: "日读三篇", desc: "单日完成 3 篇精读", progress: `${Math.min(m.todayCount, 3)}/3 篇`, ok: m.todayCount >= 3, icon: "zap", grad: "linear-gradient(135deg,#0D9488,#0EA5E9)" },
    { id: "streak_3", name: "连签三星", desc: "连续打卡 3 天", progress: `${Math.min(m.streakDays, 3)}/3 天`, ok: m.streakDays >= 3, icon: "compass", grad: "linear-gradient(135deg,#1D4ED8,#4F46E5)" },
    { id: "streak_7", name: "七日自律", desc: "连续打卡 7 天", progress: `${Math.min(m.streakDays, 7)}/7 天`, ok: m.streakDays >= 7, icon: "award", grad: "linear-gradient(135deg,#047857,#10B981)" },
    { id: "speed_200", name: "极速扫读", desc: "单篇突破 200 WPM", progress: `${Math.min(m.maxWpm, 200)}/200`, ok: m.maxWpm >= 200, icon: "zap", grad: "linear-gradient(135deg,#6366F1,#06B6D4)" },
    { id: "audio_1", name: "磨耳朵达人", desc: "听完 1 篇全文朗读", progress: `${Math.min(m.audioFinished, 1)}/1 篇`, ok: m.audioFinished >= 1, icon: "headphones", grad: "linear-gradient(135deg,#0891B2,#2563EB)" },
    { id: "cn_culture_3", name: "文化使者", desc: "精读 3 篇传统文化", progress: `${Math.min(m.cnCultureCount, 3)}/3 篇`, ok: m.cnCultureCount >= 3, icon: "book", grad: "linear-gradient(135deg,#0F766E,#22C55E)" },
  ];
  return defs;
}

function checkAndCelebrateNewBadges() {
  const m = computeReadingMetrics();
  const badges = computeBadges(m);
  if (!state.meta) state.meta = { audio_finished: 0, unlocked_badges: [] };
  const prev = new Set(state.meta.unlocked_badges || []);
  const newly = badges.filter((b) => b.ok && !prev.has(b.id));
  if (newly.length) {
    newly.forEach((b) => prev.add(b.id));
    state.meta.unlocked_badges = Array.from(prev);
    saveLocal(LS_META, state.meta);
    const names = newly.map((b) => `「${b.name}」`).join("、");
    setTimeout(() => {
      showToast(`解锁新成就徽章：${names}！去「战绩」可生成打卡图`);
    }, 800);
  }
}

// ===== FULL-ARTICLE FREE NEURAL AUDIO READER (磨耳朵) =====
const fullAudio = {
  playing: false,
  paused: false,
  paraIdx: -1,
  articleId: null,
  runToken: 0,
  player: new Audio(),
  blobCache: new Map(), // `${voice}:${textKey}` -> objectURL
};

function _audioCacheKey(voice, text) {
  return `${voice}:${text.slice(0, 80)}:${text.length}`;
}

async function _fetchParaBlobUrl(text, voice) {
  const key = _audioCacheKey(voice, text);
  if (fullAudio.blobCache.has(key)) return fullAudio.blobCache.get(key);
  const res = await fetch("/api/tts-para", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, voice }),
  });
  if (!res.ok) throw new Error("TTS HTTP " + res.status);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  if (fullAudio.blobCache.size > 30) {
    const firstKey = fullAudio.blobCache.keys().next().value;
    try { URL.revokeObjectURL(fullAudio.blobCache.get(firstKey)); } catch {}
    fullAudio.blobCache.delete(firstKey);
  }
  fullAudio.blobCache.set(key, url);
  return url;
}

function _updateAudioBarUI(statusText = "") {
  const playBtn = $("fullAudioPlayBtn");
  const stopBtn = $("fullAudioStopBtn");
  const statusEl = $("fullAudioStatus");
  if (playBtn) {
    if (fullAudio.playing && !fullAudio.paused) {
      playBtn.innerHTML = `<span>⏸ 暂停</span>`;
      playBtn.className = "btn btn-xs btn-active";
    } else if (fullAudio.playing && fullAudio.paused) {
      playBtn.innerHTML = `<span>▶ 继续</span>`;
      playBtn.className = "btn btn-xs btn-topic";
    } else {
      playBtn.innerHTML = `<span>▶ 朗读</span>`;
      playBtn.className = "btn btn-xs btn-topic";
    }
  }
  if (stopBtn) stopBtn.style.display = fullAudio.playing ? "inline-flex" : "none";
  if (statusEl) {
    if (statusText) statusEl.textContent = statusText;
    statusEl.style.display = fullAudio.playing && statusEl.textContent ? "inline" : "none";
  }
}

function _highlightSpeakingPara(idx) {
  document.querySelectorAll(".para-wrap.is-speaking").forEach((el) => el.classList.remove("is-speaking"));
  if (idx >= 0) {
    const target = document.querySelector(`.para-wrap[data-pidx="${idx}"]`);
    if (target) {
      target.classList.add("is-speaking");
      target.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }
}

function stopFullArticleAudio(silent = false) {
  fullAudio.runToken += 1;
  fullAudio.playing = false;
  fullAudio.paused = false;
  fullAudio.paraIdx = -1;
  try {
    fullAudio.player.pause();
    fullAudio.player.onended = null;
    fullAudio.player.onerror = null;
  } catch {}
  try { if ("speechSynthesis" in window) window.speechSynthesis.cancel(); } catch {}
  _highlightSpeakingPara(-1);
  if (!silent) _updateAudioBarUI("免费真人神经网络朗读 · 支持英/美音与倍速磨耳朵");
}

function toggleFullArticleAudio() {
  if (fullAudio.playing && !fullAudio.paused) {
    fullAudio.paused = true;
    try { fullAudio.player.pause(); } catch {}
    _updateAudioBarUI(`已暂停 · 第 ${fullAudio.paraIdx + 1} 段`);
    return;
  }
  if (fullAudio.playing && fullAudio.paused) {
    fullAudio.paused = false;
    try {
      fullAudio.player.playbackRate = state.audioPref.rate || 1.0;
      fullAudio.player.play().catch(() => {});
    } catch {}
    const art = getDisplayArticle();
    const total = art ? art.paragraphs.length : 0;
    _updateAudioBarUI(`正在朗读第 ${fullAudio.paraIdx + 1} / ${total} 段…`);
    return;
  }
  playArticleFromParagraph(0);
}

async function playArticleFromParagraph(startIdx = 0) {
  const art = getDisplayArticle();
  if (!art || !art.paragraphs || !art.paragraphs.length) return;
  stopFullArticleAudio(true);

  const token = ++fullAudio.runToken;
  fullAudio.playing = true;
  fullAudio.paused = false;
  fullAudio.articleId = art.id;
  const total = art.paragraphs.length;
  const voice = (state.audioPref && state.audioPref.voice) || "uk_f";

  const playOne = async (idx) => {
    if (token !== fullAudio.runToken) return;
    if (idx >= total) {
      stopFullArticleAudio(true);
      _updateAudioBarUI("全文朗读已完成 · 磨耳朵 +1");
      if (!state.meta) state.meta = { audio_finished: 0, unlocked_badges: [] };
      state.meta.audio_finished = (state.meta.audio_finished || 0) + 1;
      saveLocal(LS_META, state.meta);
      checkAndCelebrateNewBadges();
      if (state.activeTab === "stats") renderInspector();
      showToast("全文真人朗读已完成！");
      return;
    }

    fullAudio.paraIdx = idx;
    _highlightSpeakingPara(idx);
    _updateAudioBarUI(`正在加载第 ${idx + 1} / ${total} 段真人音频…`);

    const rawText = (idx === 0 ? `${art.title}. ` : "") + art.paragraphs[idx].raw;
    try {
      const url = await _fetchParaBlobUrl(rawText, voice);
      if (token !== fullAudio.runToken) return;

      // Prefetch next paragraph silently in background for seamless zero-gap playback!
      if (idx + 1 < total) {
        _fetchParaBlobUrl(art.paragraphs[idx + 1].raw, voice).catch(() => {});
      }

      const p = fullAudio.player;
      p.src = url;
      p.playbackRate = Number(state.audioPref.rate) || 1.0;
      p.onended = () => {
        if (token === fullAudio.runToken) playOne(idx + 1);
      };
      p.onerror = () => {
        if (token === fullAudio.runToken) playOne(idx + 1);
      };
      _updateAudioBarUI(`正在朗读第 ${idx + 1} / ${total} 段 · ${p.playbackRate}x`);
      await p.play();
    } catch {
      if (token !== fullAudio.runToken) return;
      // Graceful fallback to browser speech synthesis if offline
      if ("speechSynthesis" in window) {
        _updateAudioBarUI(`使用本机语音朗读第 ${idx + 1} / ${total} 段…`);
        const u = new SpeechSynthesisUtterance(rawText);
        u.lang = voice === "us_f" ? "en-US" : "en-GB";
        u.rate = Number(state.audioPref.rate) || 1.0;
        u.onend = () => { if (token === fullAudio.runToken) playOne(idx + 1); };
        window.speechSynthesis.speak(u);
      } else {
        stopFullArticleAudio();
        showToast("当前网络暂无法加载音频，请稍后重试");
      }
    }
  };

  playOne(startIdx);
}

// ===== CANVAS CHECK-IN SHARE POSTER GENERATOR (3:4 HD PNG) =====
function _drawRoundedRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

async function openSharePosterModal() {
  const modal = $("sharePosterBackdrop");
  const canvas = $("sharePosterCanvas");
  const preview = $("sharePosterPreview");
  if (!modal || !canvas || !preview) return;

  const ctx = canvas.getContext("2d");
  const W = 900, H = 1200;
  const m = computeReadingMetrics();
  const badges = computeBadges(m);
  const unlocked = badges.filter((b) => b.ok);

  // 1. Vivid luminous zero-red Apple gradient backdrop
  const bg = ctx.createLinearGradient(0, 0, W, H);
  bg.addColorStop(0, "#EEF2FF");
  bg.addColorStop(0.45, "#F8FAFC");
  bg.addColorStop(0.78, "#E0F2FE");
  bg.addColorStop(1, "#ECFDF5");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Soft ambient orbs
  const orb1 = ctx.createRadialGradient(800, 120, 20, 800, 120, 340);
  orb1.addColorStop(0, "rgba(56,189,248,0.28)");
  orb1.addColorStop(1, "rgba(56,189,248,0)");
  ctx.fillStyle = orb1;
  ctx.fillRect(0, 0, W, H);

  const orb2 = ctx.createRadialGradient(120, 1080, 20, 120, 1080, 340);
  orb2.addColorStop(0, "rgba(99,102,241,0.22)");
  orb2.addColorStop(1, "rgba(99,102,241,0)");
  ctx.fillStyle = orb2;
  ctx.fillRect(0, 0, W, H);

  // 2. Top Brand Header with Reading Lamp Icon
  let logoImg = null;
  try {
    logoImg = await new Promise((resolve) => {
      const im = new Image();
      im.crossOrigin = "anonymous";
      im.onload = () => resolve(im);
      im.onerror = () => resolve(null);
      im.src = "/static/brand-icon.png";
    });
  } catch {}

  if (logoImg) {
    ctx.save();
    _drawRoundedRect(ctx, 64, 56, 62, 62, 16);
    ctx.clip();
    ctx.drawImage(logoImg, 64, 56, 62, 62);
    ctx.restore();
  }
  ctx.fillStyle = "#0F172A";
  ctx.font = '800 32px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText("YasiReading", 142, 86);
  ctx.fillStyle = "#475569";
  ctx.font = '600 18px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText("每日英文外刊精读打卡记录", 142, 114);

  // Date pill top-right
  _drawRoundedRect(ctx, 648, 64, 188, 46, 23);
  ctx.fillStyle = "#0F172A";
  ctx.fill();
  ctx.fillStyle = "#E0F2FE";
  ctx.font = '700 20px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.textAlign = "center";
  ctx.fillText(m.today, 742, 94);
  ctx.textAlign = "left";

  // 3. Hero Word-Count & Goal Card (Sapphire -> Cyan gradient + subtle active article cover backdrop)
  let posterCoverImg = null;
  const activeArtForPoster = getActiveArticle();
  if (activeArtForPoster && activeArtForPoster.cover_url) {
    try {
      posterCoverImg = await new Promise((resolve) => {
        const im = new Image();
        im.crossOrigin = "anonymous";
        const to = setTimeout(() => resolve(null), 2600);
        im.onload = () => { clearTimeout(to); resolve(im); };
        im.onerror = () => { clearTimeout(to); resolve(null); };
        im.src = activeArtForPoster.cover_url;
      });
    } catch {}
  }

  ctx.save();
  _drawRoundedRect(ctx, 64, 152, 772, 326, 30);
  ctx.clip();
  const heroG = ctx.createLinearGradient(64, 152, 836, 478);
  heroG.addColorStop(0, "#1D4ED8");
  heroG.addColorStop(0.52, "#2563EB");
  heroG.addColorStop(1, "#06B6D4");
  ctx.fillStyle = heroG;
  ctx.fillRect(64, 152, 772, 326);

  if (posterCoverImg && posterCoverImg.naturalWidth > 0) {
    const cardW = 772, cardH = 326;
    const scale = Math.max(cardW / posterCoverImg.naturalWidth, cardH / posterCoverImg.naturalHeight);
    const dw = posterCoverImg.naturalWidth * scale;
    const dh = posterCoverImg.naturalHeight * scale;
    ctx.globalAlpha = 0.34;
    ctx.drawImage(posterCoverImg, 64 + (cardW - dw) / 2, 152 + (cardH - dh) / 2, dw, dh);
    ctx.globalAlpha = 1;
    const scrimG = ctx.createLinearGradient(64, 152, 836, 478);
    scrimG.addColorStop(0, "rgba(15, 23, 56, 0.78)");
    scrimG.addColorStop(0.55, "rgba(29, 78, 216, 0.54)");
    scrimG.addColorStop(1, "rgba(6, 182, 212, 0.32)");
    ctx.fillStyle = scrimG;
    ctx.fillRect(64, 152, 772, 326);
  }
  ctx.restore();

  ctx.fillStyle = "rgba(255,255,255,0.86)";
  ctx.font = '700 22px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText("累计精读英文总字数", 106, 212);

  ctx.fillStyle = "#FFFFFF";
  ctx.font = '900 84px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(m.totalWords.toLocaleString(), 104, 308);
  const wWidth = ctx.measureText(m.totalWords.toLocaleString()).width;
  ctx.font = '700 28px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillStyle = "#BAE6FD";
  ctx.fillText("词", 118 + wWidth, 304);

  // Goal progress bar inside hero card
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.font = '600 21px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(`阅读目标：${m.wordGoal.toLocaleString()} 词`, 106, 366);
  ctx.textAlign = "right";
  ctx.fillText(`${m.goalPct}%${m.totalWords >= m.wordGoal ? " · 已达成" : ""}`, 794, 366);
  ctx.textAlign = "left";

  _drawRoundedRect(ctx, 106, 386, 688, 22, 11);
  ctx.fillStyle = "rgba(255,255,255,0.22)";
  ctx.fill();
  const fillW = Math.max(22, Math.round(688 * (m.goalPct / 100)));
  _drawRoundedRect(ctx, 106, 386, fillW, 22, 11);
  const barG = ctx.createLinearGradient(106, 386, 794, 386);
  barG.addColorStop(0, "#FFFFFF");
  barG.addColorStop(1, "#67E8F9");
  ctx.fillStyle = barG;
  ctx.fill();

  ctx.fillStyle = "rgba(255,255,255,0.85)";
  ctx.font = '500 18px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(`今日精读 ${m.todayWords.toLocaleString()} 词 · 连续坚持 ${m.streakDays} 天`, 106, 446);

  // 4. Four Crisp KPI Glass Tiles
  const kpis = [
    { val: `${m.totalArticles}`, lbl: "累计精读篇数", col: "#1D4ED8" },
    { val: m.avgWpm ? `${m.avgWpm}` : "--", lbl: "平均语速 WPM", col: "#0D9488" },
    { val: `${m.savedCount}`, lbl: "生词本积累", col: "#4F46E5" },
    { val: `${unlocked.length}/${badges.length}`, lbl: "已解锁徽章", col: "#0284C7" },
  ];
  kpis.forEach((k, i) => {
    const x = 64 + i * 198;
    _drawRoundedRect(ctx, x, 506, 178, 134, 22);
    ctx.fillStyle = "#FFFFFF";
    ctx.fill();
    ctx.strokeStyle = "rgba(15,23,42,0.08)";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.textAlign = "center";
    ctx.fillStyle = k.col;
    ctx.font = '900 42px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillText(k.val, x + 89, 574);
    ctx.fillStyle = "#475569";
    ctx.font = '600 18px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillText(k.lbl, x + 89, 614);
  });
  ctx.textAlign = "left";

  // 5. Achievement Badges Showcase Box
  _drawRoundedRect(ctx, 64, 668, 772, 344, 28);
  ctx.fillStyle = "#FFFFFF";
  ctx.fill();
  ctx.strokeStyle = "rgba(15,23,42,0.08)";
  ctx.stroke();

  ctx.fillStyle = "#0F172A";
  ctx.font = '800 24px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText(`成就徽章收藏（${unlocked.length} / ${badges.length}）`, 102, 718);

  const showBadges = (unlocked.length ? unlocked : badges).slice(0, 6);
  const pillColors = ["#2563EB", "#059669", "#0284C7", "#4F46E5", "#0D9488", "#D97706"];
  showBadges.forEach((b, i) => {
    const col = i % 3;
    const row = Math.floor(i / 3);
    const bx = 102 + col * 238;
    const by = 746 + row * 124;
    _drawRoundedRect(ctx, bx, by, 220, 104, 18);
    ctx.fillStyle = b.ok ? "#F8FAFC" : "#F1F5F9";
    ctx.fill();
    ctx.strokeStyle = b.ok ? pillColors[i % pillColors.length] : "rgba(15,23,42,0.08)";
    ctx.lineWidth = b.ok ? 2 : 1;
    ctx.stroke();

    _drawRoundedRect(ctx, bx + 16, by + 24, 52, 52, 14);
    ctx.fillStyle = b.ok ? pillColors[i % pillColors.length] : "#94A3B8";
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.textAlign = "center";
    ctx.font = '900 24px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillText(b.ok ? "★" : "○", bx + 42, by + 59);

    ctx.textAlign = "left";
    ctx.fillStyle = b.ok ? "#0F172A" : "#64748B";
    ctx.font = '800 20px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillText(b.name, bx + 80, by + 48);
    ctx.fillStyle = "#64748B";
    ctx.font = '600 15px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillText(b.ok ? "已解锁" : b.progress, bx + 80, by + 76);
  });

  // 6. Footer CTA Banner
  _drawRoundedRect(ctx, 64, 1042, 772, 104, 24);
  const footG = ctx.createLinearGradient(64, 1042, 836, 1146);
  footG.addColorStop(0, "#0F172A");
  footG.addColorStop(1, "#1E3A8A");
  ctx.fillStyle = footG;
  ctx.fill();

  ctx.fillStyle = "#FFFFFF";
  ctx.font = '900 30px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText("yasireading.com", 104, 1094);
  ctx.fillStyle = "#BAE6FD";
  ctx.font = '600 18px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText("免费外刊精读 · 雅思A/G · 四六级传统文化 · 考研熟词僻义", 104, 1126);

  _drawRoundedRect(ctx, 668, 1068, 134, 52, 26);
  ctx.fillStyle = "#38BDF8";
  ctx.fill();
  ctx.fillStyle = "#0F172A";
  ctx.textAlign = "center";
  ctx.font = '800 19px "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.fillText("一起打卡", 735, 1101);
  ctx.textAlign = "left";

  const dataUrl = canvas.toDataURL("image/png");
  preview.src = dataUrl;
  modal.classList.add("show");
}

function downloadSharePoster() {
  const preview = $("sharePosterPreview");
  if (!preview || !preview.src) return;
  const a = document.createElement("a");
  a.href = preview.src;
  a.download = `YasiReading_打卡成就_${state.beijingDate || "today"}.png`;
  a.click();
  showToast("高清打卡分享图已保存，快去小红书/朋友圈打卡吧！");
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
          ${a.cn_hook ? `<div class="art-item-hook">${escapeHtml(a.cn_hook)}</div>` : ""}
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
    el.addEventListener("click", () => selectArticle(el.dataset.aid, true));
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
  const iconEl = $("timerIcon");
  if (!disp) return;
  disp.textContent = formatSec(state.timerSeconds);
  if (wpmEl) {
    if (state.timerSeconds >= 10 && art) {
      const wpm = Math.round((art.word_count / state.timerSeconds) * 60);
      wpmEl.textContent = `${wpm} WPM`;
      wpmEl.style.display = "inline";
    } else {
      wpmEl.textContent = "";
      wpmEl.style.display = "none";
    }
  }
  if (iconEl) {
    iconEl.textContent = state.timerRunning ? "⏸" : "⏱";
  }
  if (btn) {
    btn.classList.toggle("btn-active", state.timerRunning);
    btn.classList.toggle("btn-ghost", !state.timerRunning);
    btn.title = state.timerRunning ? "点击暂停计时" : state.timerSeconds > 0 ? "点击继续计时" : "点击开始阅读计时";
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
    topic_id: art.topic.id,
    mode: state.activeMode,
    word_count: art.word_count || 600,
    wpm,
    seconds: state.timerSeconds,
    date: state.beijingDate,
  };
  saveLocal(LS_READ, state.readArticles);
  updateTopStats();
  renderArticleList();
  renderDiscoveryView();
  checkAndCelebrateNewBadges();
  if (state.activeTab === "stats") renderInspector();
  const finishBtn = $("finishArticleBtn");
  if (finishBtn) finishBtn.textContent = wpm ? `已读 · ${wpm} WPM` : "已读";
  showToast(`${bandMsg}（+${art.word_count} 词）`);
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
  const liveEl = $("urbLiveStatus");
  const diffSel = $("diffLevelSelect");
  if (statusEl) statusEl.textContent = "正在智能改写降难中…";
  if (liveEl) {
    liveEl.style.display = "inline-flex";
    liveEl.textContent = "改写中…";
  }
  if (diffSel) diffSel.disabled = true;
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
    if (liveEl) liveEl.style.display = "none";
    if (diffSel) diffSel.value = state.activeLevel;
  } finally {
    state.adapting = false;
    if (diffSel) diffSel.disabled = false;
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
        <button class="para-icon-btn" data-audio-para="${idx}" title="从本段开始真人朗读磨耳朵">听</button>
        <button class="para-icon-btn" data-translate-para="${idx}" title="查看本段中文译文">译</button>
        <button class="para-icon-btn" data-dissect-para="${idx}" title="拆解本段长难句">析</button>
      </div>
      <div class="para-zh" id="paraZh_${idx}" style="display:none;"></div>
    </div>
  `;
}

// Common everyday/high-school words & basic connectors excluded from "高分表达" warmup
const BASIC_WARMUP_BLACKLIST = new Set([
  "material", "materials", "property", "properties", "technique", "techniques",
  "method", "methods", "process", "processes", "system", "systems", "factor", "factors",
  "feature", "features", "research", "study", "studies", "data", "energy", "technology",
  "environment", "problem", "problems", "result", "results", "effect", "effects",
  "change", "changes", "increase", "decrease", "develop", "development", "important",
  "significant", "different", "similar", "support", "provide", "include", "create",
  "produce", "improve", "reduce", "require", "suggest", "affect", "involve", "remain",
  "appear", "become", "combine", "measure", "replace", "prevent", "ensure", "enable",
  "manage", "exist", "occur", "claim", "argue", "prove", "global", "modern", "social",
  "public", "local", "national", "natural", "regular", "common", "major", "recent",
  "likely", "possible", "impossible", "available", "effective", "specific", "complex", "potential",
  "traditional", "cultural", "economic", "political", "medical", "scientific", "human",
  "society", "community", "history", "century", "decade", "region", "source", "impact",
  "evidence", "challenge", "solution", "benefit", "concept", "theory", "approach",
  "strategy", "structure", "function", "pattern", "behavior", "response", "capacity",
  "ability", "quality", "standard", "variety", "balance", "decline", "growth", "trend",
  "issue", "policy", "industry", "economy", "market", "project", "program", "network",
  "digital", "device", "surface", "species", "climate", "carbon", "planet", "health",
  "disease", "patient", "doctor", "brain", "memory", "student", "teacher", "school",
  "education", "language", "culture", "design", "building", "urban", "rural", "forest",
  "ocean", "science", "scientist", "expert", "worker", "company", "government", "country",
  "individual", "population", "generation", "temperature", "pressure", "level",
  "simple", "basic", "normal", "serious", "positive", "negative", "physical", "mental",
  "international", "current", "future", "early", "active", "strong", "reliable", "reliability",
  "popular", "ordinary", "familiar", "however", "moreover", "therefore", "although", "whereas",
  "while", "whether", "perhaps", "already", "within", "across", "among", "toward", "towards",
  "beyond", "throughout", "actually", "recently", "finally", "clearly", "simply", "nearly",
  "mainly", "mostly", "widely", "deeply", "highly", "strongly", "greatly", "easily", "directly",
  "completely", "especially", "generally", "basically", "certainly", "probably", "possibly",
  "obviously", "apparently", "gradually", "eventually", "immediately", "regularly", "normally",
  "usually", "frequently", "constantly", "currently", "previously", "originally", "naturally",
  "instead of", "break down", "according to", "such as", "in addition", "as well as",
  "due to", "lead to", "result in", "in order to", "based on", "focus on", "depend on",
  "deal with", "point out", "find out", "carry out", "turn out", "set up", "make up",
  "take place", "at least", "in fact", "for example", "because of", "rather than",
  "more than", "less than", "up to", "out of", "part of", "kind of", "sort of",
]);

function rankAdvancedVocab(vocabList) {
  const list = Array.isArray(vocabList) ? vocabList : [];
  const score = (v) => {
    const surf = String(v.surface || "").toLowerCase().trim();
    const hw = String(v.headword || "").toLowerCase().trim();
    const isBasic = BASIC_WARMUP_BLACKLIST.has(surf) || BASIC_WARMUP_BLACKLIST.has(hw);
    const words = surf.split(/\s+/).filter(Boolean);
    const isMulti = words.length >= 2;
    const isC1Phrase = isMulti && words.some((w) => w.length >= 7 && !BASIC_WARMUP_BLACKLIST.has(w));
    let s = 0;
    if (isBasic) s -= 80;
    if (v.is_mode_core) s += 36;
    if (isC1Phrase) s += 26;
    else if (isMulti) s -= 6;
    if (!isMulti && surf.length >= 11) s += 28;
    else if (!isMulti && surf.length >= 9) s += 20;
    else if (!isMulti && surf.length >= 7) s += 10;
    else if (!isMulti && surf.length <= 5) s -= 12;
    if (/(tion|sion|ment|ity|ous|ive|ize|ise|ate|ance|ence|ical|ology|graph|phile|cide|archy|pathy|morph|genic)$/.test(surf)) {
      s += 8;
    }
    if ((v.freq || 2) >= 3) s += 6;
    if (v.note && v.note.length > 6) s += 5;
    if ((v.count || 1) <= 2) s += 4;
    return s;
  };
  return [...list].sort((a, b) => score(b) - score(a));
}

function selectArticle(aid, switchToStudio = false) {
  stopFullArticleAudio(true);
  stopDiscoveryTeaser();
  hideSelectionPop();
  state.activeArticleId = aid;
  state.activeLevel = "original";
  state.vocabShowAll = false;
  state._scrollMilestone50 = false;
  resetTimer();
  hideWordPopup();

  const orig = getActiveArticle();
  if (!orig) return;

  // Apply dynamic jewel-tone palette matching this article's IELTS topic!
  applyDynamicTopicTheme(orig.topic.id);
  renderArticleList();
  renderSlimBriefBar();
  renderReaderView();
  if (switchToStudio) {
    setActiveView("studio");
    if (window.innerWidth <= 860) {
      setMobileView("reader");
    }
  }
}

function setMobileView(view) {
  if (view === "discovery") {
    state.mobileView = "discovery";
    setActiveView("discovery");
    document.querySelectorAll("#mobileTabbar .mob-tab").forEach((b) => {
      b.classList.toggle("active", b.dataset.mobView === "discovery");
    });
    return;
  }
  state.mobileView = view;
  setActiveView("studio");
  const ws = $("workspace");
  if (ws) ws.setAttribute("data-mobile-view", view);
  document.querySelectorAll("#mobileTabbar .mob-tab").forEach((b) => {
    b.classList.toggle("active", b.dataset.mobView === view);
  });
}

function renderReaderView() {
  const art = getDisplayArticle();
  if (!art) return;

  const prevRec = state.readArticles[art.id];
  const isDone = !!prevRec;
  const isAdapted = state.activeLevel !== "original";
  const friendlyMins = art.target_minutes || Math.max(2, Math.round((art.word_count || 600) / 150));

  const hasCover = !!art.cover_url;
  const coverCreditHtml = art.cover_credit
    ? art.cover_credit_url
      ? `<a class="hero-credit" href="${escapeHtml(art.cover_credit_url)}" target="_blank" rel="noopener">${escapeHtml(art.cover_credit)}</a>`
      : `<span class="hero-credit">${escapeHtml(art.cover_credit)}</span>`
    : "";

  // Pick 3 genuinely advanced C1/C2 words/phrases (excluding everyday basic words!)
  const rankedVocab = rankAdvancedVocab(art.vocab || []);
  const warmupWords = rankedVocab
    .filter((v) => {
      const s = String(v.surface || "").toLowerCase();
      const h = String(v.headword || "").toLowerCase();
      return !BASIC_WARMUP_BLACKLIST.has(s) && !BASIC_WARMUP_BLACKLIST.has(h);
    })
    .slice(0, 3);
  const rawHook = (art.cn_hook || "").trim();
  const readingQ = (art.reading_question || "").trim() || (/[?？]$/.test(rawHook) ? rawHook : "");

  const warmupHtml =
    readingQ || warmupWords.length
      ? `
      <div class="warmup-strip">
        ${
          readingQ
            ? `<div class="warmup-q-row"><span class="warmup-q-badge">带着问题读</span><span>${escapeHtml(readingQ)}</span></div>`
            : ""
        }
        ${
          warmupWords.length
            ? `<div class="warmup-left">
                <span class="warmup-lbl">本篇高分表达</span>
                ${warmupWords
                  .map((v, i) => {
                    const shortCn = String(v.cn || "").split(/[；;，,]/)[0].replace(/^[a-z./]+\s*/i, "").slice(0, 8);
                    return `<button class="warmup-pill w${i % 3}" data-warmup-word="${escapeHtml(v.surface)}" data-warmup-cid="${v.id || ""}" title="点击听真人发音与高分同义词">${escapeHtml(v.surface)}${shortCn ? " · " + escapeHtml(shortCn) : ""}</button>`;
                  })
                  .join("")}
              </div>`
            : ""
        }
      </div>
    `
      : "";

  $("readerInner").innerHTML = `
    <div class="paper-book-shell">
      <div class="reading-progress-track"><div class="reading-progress-fill" id="readingProgressFill"></div></div>

      <header class="article-hero ${hasCover ? "has-cover" : ""}" id="articleHeroBox">
        ${hasCover ? `<img class="hero-cover-img" id="heroCoverImg" src="${escapeHtml(art.cover_url)}" alt="${escapeHtml(art.topic.en)}" loading="eager" decoding="async" /><div class="hero-cover-scrim"></div>` : ""}
        <div class="article-kicker">
          <span class="hero-topic-tag">${escapeHtml(art.topic.name)}</span>
          <span class="hero-source-pill">${escapeHtml(art.source)}</span>
          <a href="${escapeHtml(art.url)}" target="_blank" rel="noopener">查看原文 ↗</a>
        </div>
        <h1 class="article-title">${escapeHtml(art.title)}</h1>
        ${art.cn_hook && art.cn_hook !== readingQ ? `<div class="article-cn-hook">${escapeHtml(art.cn_hook)}</div>` : ""}
        <div class="article-submeta">
          <span class="hero-chip">约 <strong>${friendlyMins}</strong> 分钟 · <strong>${art.word_count}</strong> 词</span>
          <span class="hero-chip"><strong>${escapeHtml(art.band)}</strong></span>
        </div>
        ${hasCover ? coverCreditHtml : ""}
      </header>

      ${warmupHtml}

      <!-- SINGLE-ROW APPLE MINIMALIST UNIFIED READER CONTROL BAR -->
      <div class="paper-controls-stack">
        <div class="unified-reader-bar">
          <div class="urb-left">
            <button class="btn btn-xs btn-topic" id="fullAudioPlayBtn" title="全文免费真人语音朗读">▶ 朗读</button>
            <button class="btn btn-xs btn-ghost" id="fullAudioStopBtn" style="display:none;">停止</button>
            <select class="urb-select" id="diffLevelSelect" title="AI 一键调节文章难度">
              <option value="original" ${state.activeLevel === "original" ? "selected" : ""}>原版</option>
              <option value="ielts65" ${state.activeLevel === "ielts65" ? "selected" : ""}>雅思6.5</option>
              <option value="highschool" ${state.activeLevel === "highschool" ? "selected" : ""}>高中</option>
              <option value="junior" ${state.activeLevel === "junior" ? "selected" : ""}>初中</option>
            </select>
            <button class="btn btn-xs btn-ghost urb-timer-btn" id="timerToggleBtn" title="点击开始 / 暂停阅读计时"><span id="timerIcon">⏱</span> <span id="timerDisplay">00:00</span></button>
            <span class="wpm-sub" id="wpmLive" style="display:none;"></span>
          </div>
          <div class="urb-right">
            <button class="btn btn-xs btn-ghost" id="readerSettingsBtn" title="语音主播、语速、字号与词汇标注设置">Aa</button>
            <button class="btn btn-xs ${state.focusMode ? "btn-active" : "btn-ghost"}" id="focusModeBtn" title="切换无干扰专注阅读模式">专注</button>
            <button class="btn btn-xs ${isDone ? "btn-active" : "btn-topic"}" id="finishArticleBtn" title="完成本篇精读打卡">
              ${isDone ? (prevRec.wpm ? `✓ ${prevRec.wpm}` : "✓ 已读") : "打卡"}
            </button>
          </div>
        </div>

        <div class="urb-live-status">
          <span id="fullAudioStatus" style="display:none;"></span>
          <span id="diffStatus" style="${isAdapted ? "" : "display:none;"}">${isAdapted ? `${escapeHtml(art.level_badge)} (${escapeHtml(art.cefr)}) · ${escapeHtml(art.engine || "智能降难")}` : ""}</span>
        </div>

        <!-- FLOATING GLASS READING PREFERENCES POPOVER -->
        <div class="reader-settings-pop" id="readerSettingsPop">
          <div class="rsp-row">
            <span>朗读主播</span>
            <select class="urb-select" id="audioVoiceSelect">
              <option value="uk_f" ${state.audioPref.voice === "uk_f" ? "selected" : ""}>英音女声 Sonia</option>
              <option value="uk_m" ${state.audioPref.voice === "uk_m" ? "selected" : ""}>英音男声 Ryan</option>
              <option value="us_f" ${state.audioPref.voice === "us_f" ? "selected" : ""}>美音女声 Aria</option>
            </select>
          </div>
          <div class="rsp-row">
            <span>朗读语速</span>
            <select class="urb-select" id="audioRateSelect">
              <option value="0.85" ${Number(state.audioPref.rate) === 0.85 ? "selected" : ""}>0.85x 慢速</option>
              <option value="1" ${Number(state.audioPref.rate) === 1 ? "selected" : ""}>1.0x 正常</option>
              <option value="1.2" ${Number(state.audioPref.rate) === 1.2 ? "selected" : ""}>1.2x 提速</option>
              <option value="1.4" ${Number(state.audioPref.rate) === 1.4 ? "selected" : ""}>1.4x 扫听</option>
            </select>
          </div>
          <div class="rsp-row">
            <span>正文字号</span>
            <div style="display:flex; gap:5px;">
              <button class="btn btn-xs btn-ghost" id="fontDecBtn">A-</button>
              <button class="btn btn-xs btn-ghost" id="fontIncBtn">A+</button>
            </div>
          </div>
          <div class="rsp-row">
            <span>点词自动发音</span>
            <button class="btn btn-xs ${state.autoSpeak ? "btn-active" : "btn-ghost"}" id="toggleSpeakBtn">${state.autoSpeak ? "已开启" : "已关闭"}</button>
          </div>
          <div class="rsp-row">
            <span>正文考点高亮</span>
            <button class="btn btn-xs ${state.highlightOn ? "btn-active" : "btn-ghost"}" id="toggleHlBtn">${state.highlightOn ? "已开启" : "已关闭"}</button>
          </div>
        </div>
      </div>

      <div class="article-sheet">
        <article class="article-body ${state.highlightOn ? "hl-on" : ""}" id="articleBody" style="font-size:${state.fontSize}px;">
          ${art.paragraphs.map((p, idx) => renderParagraphHTML(p, idx)).join("")}
          ${art.is_excerpt ? `<div class="excerpt-banner">已精选截取前 ${art.word_count} 词作为标准精读篇幅，可在 <a href="${escapeHtml(art.url)}" target="_blank" rel="noopener">原页面 ↗</a> 阅读完整全文。</div>` : ""}
        </article>
      </div>
    </div>

    <section class="quiz-card" id="quizCardSection"></section>

    <div class="finish-footer">
      <div>
        <div style="font-size:14.5px; font-weight:700; color:var(--text);">读完本篇了？看看你刚攻克的硬核指标</div>
        <div class="recap-medal-row">
          <span class="recap-medal">全文 ${art.word_count} 词</span>
          <span class="recap-medal">均句长 ${art.avg_sentence_len} 词</span>
          <span class="recap-medal">含 ${art.ielts_unique_vocab} 组${escapeHtml((state.modeInfo && state.modeInfo.vocab_tab_label) || "考点词")}</span>
          <span class="recap-medal">${art.complex_sentences.length} 句长难句已精拆</span>
        </div>
      </div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button class="btn btn-ghost" id="bottomBackDiscBtn">返回今日导览</button>
        <button class="btn btn-topic" id="bottomFinishBtn">完成并阅读下一篇</button>
      </div>
    </div>

    <footer class="site-mini-footer">
      <span>YasiReading (yasireading.com) · 每日免费外刊与英语精读训练营</span>
      <nav class="site-mini-links" aria-label="页脚导航">
        <a href="/waikan">免费外刊阅读</a>
        <a href="/english-reading">英语阅读练习</a>
        <a href="/synonyms">雅思阅读词库</a>
        <a href="/cet">四六级阅读</a>
        <a href="/kaoyan">考研英语阅读</a>
        <a href="/articles">传统文化文库</a>
        <a href="/guides">提分攻略</a>
        <a href="/about">关于本站</a>
        <a href="/privacy">隐私政策</a>
        <a href="/disclaimer">版权声明</a>
        <a href="/contact">联系我们</a>
      </nav>
    </footer>
  `;

  const rp = $("readerPane");
  rp.scrollTop = 0;
  const fillEl = $("readingProgressFill");
  if (fillEl) fillEl.style.width = "6%";
  rp.onscroll = () => {
    const f = $("readingProgressFill");
    if (!f) return;
    const maxS = Math.max(1, rp.scrollHeight - rp.clientHeight);
    const pct = Math.min(100, Math.max(6, Math.round((rp.scrollTop / maxS) * 100)));
    f.style.width = pct + "%";
    if (pct >= 55 && !state._scrollMilestone50 && !state.readArticles[art.id]) {
      state._scrollMilestone50 = true;
      showToast("已读过本篇一半进度，继续加油读完解锁打卡！");
    }
  };

  // Wire Pre-reading high-value expression pills (with exact clientX/clientY coords!)
  document.querySelectorAll("[data-warmup-word]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      openWordPopup(btn.dataset.warmupWord, btn.dataset.warmupCid || null, e.clientX, e.clientY);
    });
  });
  const bDiscBtn = $("bottomBackDiscBtn");
  if (bDiscBtn) bDiscBtn.addEventListener("click", () => setActiveView("discovery"));

  // Unified Settings Popover toggle
  const setBtn = $("readerSettingsBtn");
  const setPop = $("readerSettingsPop");
  if (setBtn && setPop) {
    setBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      setPop.classList.toggle("open");
      setBtn.classList.toggle("btn-active", setPop.classList.contains("open"));
    });
    setPop.addEventListener("click", (e) => e.stopPropagation());
    document.addEventListener("click", () => {
      if (setPop.classList.contains("open")) {
        setPop.classList.remove("open");
        setBtn.classList.remove("btn-active");
      }
    }, { once: false });
  }

  // Inline Difficulty Select
  const diffSel = $("diffLevelSelect");
  if (diffSel) {
    diffSel.addEventListener("change", (e) => {
      stopFullArticleAudio(true);
      const st = $("diffStatus");
      if (st) st.style.display = "inline";
      switchArticleDifficulty(e.target.value);
    });
  }

  const heroImgEl = $("heroCoverImg");
  if (heroImgEl) {
    const onCoverReady = () => heroImgEl.classList.add("loaded");
    if (heroImgEl.complete && heroImgEl.naturalWidth > 0) {
      onCoverReady();
    } else {
      heroImgEl.addEventListener("load", onCoverReady, { once: true });
      heroImgEl.addEventListener("error", () => {
        heroImgEl.style.display = "none";
        const box = $("articleHeroBox");
        if (box) box.classList.remove("has-cover");
      }, { once: true });
    }
  }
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
    $("toggleSpeakBtn").textContent = state.autoSpeak ? "已开启" : "已关闭";
    showToast(state.autoSpeak ? "已开启：点击单词自动发音" : "已关闭自动发音（仍可手动点喇叭发音）");
  });
  $("toggleHlBtn").addEventListener("click", () => {
    state.highlightOn = !state.highlightOn;
    $("articleBody").classList.toggle("hl-on", state.highlightOn);
    $("toggleHlBtn").className = `btn btn-xs ${state.highlightOn ? "btn-active" : "btn-ghost"}`;
    $("toggleHlBtn").textContent = state.highlightOn ? "已开启" : "已关闭";
  });
  $("focusModeBtn").addEventListener("click", () => {
    state.focusMode = !state.focusMode;
    $("workspace").classList.toggle("focus-mode", state.focusMode);
    document.body.classList.toggle("focus-active", state.focusMode);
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
    btn.addEventListener("click", () => {
      stopFullArticleAudio(true);
      switchArticleDifficulty(btn.dataset.diffLevel);
    });
  });

  $("fullAudioPlayBtn").addEventListener("click", toggleFullArticleAudio);
  $("fullAudioStopBtn").addEventListener("click", () => stopFullArticleAudio(false));
  $("audioVoiceSelect").addEventListener("change", (e) => {
    state.audioPref.voice = e.target.value;
    saveLocal(LS_AUDIO_PREF, state.audioPref);
    if (fullAudio.playing) playArticleFromParagraph(Math.max(0, fullAudio.paraIdx));
  });
  $("audioRateSelect").addEventListener("change", (e) => {
    state.audioPref.rate = Number(e.target.value) || 1.0;
    saveLocal(LS_AUDIO_PREF, state.audioPref);
    try { fullAudio.player.playbackRate = state.audioPref.rate; } catch {}
  });

  $("articleBody").addEventListener("click", (ev) => {
    const aBtn = ev.target.closest("[data-audio-para]");
    if (aBtn) {
      playArticleFromParagraph(Number(aBtn.dataset.audioPara));
      return;
    }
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

  $("articleBody").addEventListener("mouseup", handleArticleTextSelection);
  $("articleBody").addEventListener("touchend", () => setTimeout(handleArticleTextSelection, 60));

  renderQuizSection();

  const curatedCnt = Math.min(12, art.vocab.length);
  $("tabVocabCnt").textContent = state.vocabShowAll ? art.vocab.length : curatedCnt;
  $("tabSyntaxCnt").textContent = art.complex_sentences.length;
  renderInspector();
}

// ===== SELECTION PHRASE / SENTENCE TRANSLATE & SPEAK POPOVER =====
function hideSelectionPop() {
  const pop = $("selectionPop");
  if (pop) pop.classList.remove("show");
  const res = $("selResult");
  if (res) { res.style.display = "none"; res.textContent = ""; }
  state.selectedText = "";
}

function handleArticleTextSelection() {
  const sel = window.getSelection ? window.getSelection() : null;
  if (!sel || sel.isCollapsed) return;
  const txt = sel.toString().trim().replace(/\s+/g, " ");
  // Trigger only for phrases/sentences (>=2 words, 6..450 chars); single-word clicks use wordPopup!
  if (txt.length < 6 || txt.length > 450 || !txt.includes(" ")) return;
  const body = $("articleBody");
  if (!body || !body.contains(sel.anchorNode)) return;

  const rect = sel.getRangeAt(0).getBoundingClientRect();
  if (!rect || (rect.width === 0 && rect.height === 0)) return;

  state.selectedText = txt;
  hideWordPopup();
  const pop = $("selectionPop");
  const res = $("selResult");
  res.style.display = "none";
  res.textContent = "";
  const disBtn = $("selDissectBtn");
  if (disBtn) disBtn.style.display = txt.split(" ").length >= 8 ? "inline-flex" : "none";

  const left = Math.min(window.innerWidth - 360, Math.max(12, rect.left));
  const top = Math.max(60, rect.top - 52);
  pop.style.left = left + "px";
  pop.style.top = top + "px";
  pop.classList.add("show");
}

// ===== END-OF-ARTICLE INTERACTIVE EXAM QUIZ =====
function renderQuizSection() {
  const sec = $("quizCardSection");
  const art = getDisplayArticle();
  if (!sec || !art) return;
  const key = `${state.activeMode}:${art.id}`;
  const quiz = state.quizCache[key];

  if (!quiz) {
    sec.innerHTML = `
      <div class="quiz-head">
        <div>
          <div style="font-size:15px; font-weight:800; color:var(--text);">读懂测试 · 本篇真题风格小测验（4 题）</div>
          <div style="font-size:12.5px; color:var(--text-secondary); margin-top:3px;">
            按当前「${escapeHtml((state.modeInfo && state.modeInfo.name) || "雅思")}」考法出题，交卷即出中文解析并高亮定位原文依据句。
          </div>
        </div>
        <button class="btn btn-topic" id="loadQuizBtn">开始自测 (4 题)</button>
      </div>
    `;
    $("loadQuizBtn").addEventListener("click", loadArticleQuiz);
    return;
  }

  const qs = quiz.questions || [];
  const answers = state.quizAnswers[key] || {};
  const submitted = !!state.quizSubmitted[key];
  let correctCnt = 0;
  if (submitted) {
    qs.forEach((q, idx) => {
      if (answers[idx] === q.answer) correctCnt += 1;
    });
  }

  sec.innerHTML = `
    <div class="quiz-head">
      <div>
        <div style="font-size:15px; font-weight:800; color:var(--text);">
          本篇阅读理解小测验 ${submitted ? `· 得分 <span style="color:var(--emerald);">${correctCnt} / ${qs.length}</span>` : `(${qs.length} 题)`}
        </div>
        <div style="font-size:12px; color:var(--text-tertiary); margin-top:2px;">
          ${escapeHtml(quiz.engine || "智能考点命题")} · 做完点击交卷核对解析与原文定位
        </div>
      </div>
      ${
        submitted
          ? `<button class="btn btn-xs" id="retryQuizBtn">重做本篇测验</button>`
          : `<button class="btn btn-xs btn-topic" id="submitQuizBtn">提交交卷</button>`
      }
    </div>
    ${qs
      .map((q, qi) => {
        const picked = answers[qi];
        return `
        <div class="quiz-q">
          <span class="quiz-q-badge">第 ${qi + 1} 题 · ${escapeHtml(q.badge || "阅读理解")}</span>
          <div class="quiz-q-text">${escapeHtml(q.question)}</div>
          <div class="quiz-opts">
            ${q.options
              .map((opt, oi) => {
                let cls = "quiz-opt";
                if (submitted) {
                  if (oi === q.answer) cls += " correct";
                  else if (picked === oi) cls += " wrong";
                } else if (picked === oi) {
                  cls += " selected";
                }
                return `<button class="${cls}" data-quiz-q="${qi}" data-quiz-o="${oi}" ${submitted ? "disabled" : ""}>${escapeHtml(opt)}</button>`;
              })
              .join("")}
          </div>
          ${
            submitted
              ? `<div class="quiz-exp">
                  <div><strong>${picked === q.answer ? "回答正确" : "解析提示"}：</strong>${escapeHtml(q.explanation)}</div>
                  <div style="margin-top:6px;">
                    <button class="btn btn-xs btn-ghost" data-locate-para="${q.evidence_para}">定位原文第 ${Number(q.evidence_para) + 1} 段依据句 ↑</button>
                  </div>
                </div>`
              : ""
          }
        </div>`;
      })
      .join("")}
  `;

  if (!submitted) {
    sec.querySelectorAll("[data-quiz-q]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!state.quizAnswers[key]) state.quizAnswers[key] = {};
        state.quizAnswers[key][Number(btn.dataset.quizQ)] = Number(btn.dataset.quizO);
        renderQuizSection();
      });
    });
    const subBtn = $("submitQuizBtn");
    if (subBtn) {
      subBtn.addEventListener("click", () => {
        state.quizSubmitted[key] = true;
        renderQuizSection();
        let ok = 0;
        qs.forEach((q, idx) => { if ((state.quizAnswers[key] || {})[idx] === q.answer) ok++; });
        showToast(`测验交卷完成！答对 ${ok} / ${qs.length} 题`);
      });
    }
  } else {
    const rBtn = $("retryQuizBtn");
    if (rBtn) {
      rBtn.addEventListener("click", () => {
        state.quizAnswers[key] = {};
        state.quizSubmitted[key] = false;
        renderQuizSection();
      });
    }
    sec.querySelectorAll("[data-locate-para]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const pidx = Number(btn.dataset.locatePara);
        document.querySelectorAll(".para-wrap.is-evidence").forEach((el) => el.classList.remove("is-evidence"));
        const target = document.querySelector(`.para-wrap[data-pidx="${pidx}"]`);
        if (target) {
          target.classList.add("is-evidence");
          target.scrollIntoView({ behavior: "smooth", block: "center" });
          setTimeout(() => target.classList.remove("is-evidence"), 5000);
        }
      });
    });
  }
}

async function loadArticleQuiz() {
  const art = getDisplayArticle();
  if (!art) return;
  const key = `${state.activeMode}:${art.id}`;
  const btn = $("loadQuizBtn");
  if (btn) { btn.disabled = true; btn.textContent = "出题中…"; }
  try {
    const res = await fetch("/api/article-quiz", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        id: art.id,
        title: art.title,
        paragraphs: art.paragraphs.map((p) => p.raw),
        vocab: art.vocab || [],
        mode: state.activeMode,
      }),
    });
    const data = await res.json();
    if (data.error || !data.questions || !data.questions.length) {
      throw new Error(data.error || "暂未能生成测验题");
    }
    state.quizCache[key] = data;
    state.quizAnswers[key] = {};
    state.quizSubmitted[key] = false;
    renderQuizSection();
  } catch (e) {
    showToast("生成小测验失败：" + e.message);
    if (btn) { btn.disabled = false; btn.textContent = "重试自测"; }
  }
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
  const now = Date.now();
  const prev = state.savedVocab[key];
  state.savedVocab[key] = {
    word: item.word,
    cn: item.cn || "",
    phonetic: item.phonetic || "",
    synonyms: item.synonyms || "",
    note: item.note || "",
    mastered: prev ? !!prev.mastered : false,
    added_at: (prev && prev.added_at) || getBeijingParts().dateStr,
    review_stage: prev ? Number(prev.review_stage || 0) : 0,
    next_review_ts: prev && prev.next_review_ts ? prev.next_review_ts : now + 86400000,
  };
  saveLocal(LS_VOCAB, state.savedVocab);
  updateTopStats();
  updatePopupSaveBtn();
  if (state.activeTab === "vocab") renderInspector();
  showToast(`已收藏「${item.word}」到生词本（明天艾宾浩斯自动提醒复习）`);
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
    const hdrLabel = (state.modeInfo && state.modeInfo.vocab_tab_label) || "核心词";
    const ranked = rankAdvancedVocab(art.vocab || []);
    const totalCnt = ranked.length;
    const curatedLimit = 12;
    const shownList = state.vocabShowAll || totalCnt <= curatedLimit ? ranked : ranked.slice(0, curatedLimit);
    const hiddenCnt = Math.max(0, totalCnt - shownList.length);
    $("tabVocabCnt").textContent = state.vocabShowAll ? totalCnt : Math.min(curatedLimit, totalCnt);

    box.innerHTML = `
      <div class="panel-subbar">
        <span>${state.vocabShowAll ? `全部 <strong style="color:var(--topic-accent);">${totalCnt}</strong> 组${escapeHtml(hdrLabel)}` : `本篇精选 <strong style="color:var(--topic-accent);">${shownList.length}</strong> 组高分进阶词`}</span>
        <div style="display:flex; gap:5px; align-items:center;">
          ${totalCnt > curatedLimit ? `<button class="btn btn-xs btn-ghost" id="toggleVocabScopeBtn">${state.vocabShowAll ? "只看精选 12" : `全部 (${totalCnt})`}</button>` : ""}
          <button class="btn btn-xs ${state.quizBlur ? "btn-active" : ""}" id="toggleQuizBlurBtn">
            ${state.quizBlur ? "关闭遮挡" : "遮挡自测"}
          </button>
        </div>
      </div>
      <div class="${state.quizBlur ? "quiz-blur" : ""}">
        ${shownList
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
      ${
        hiddenCnt > 0
          ? `<button class="vocab-expand-btn" id="expandRestVocabBtn">展开本篇其余 ${hiddenCnt} 组基础 / 扩展考点词 ⌄</button>`
          : ""
      }
    `;
    const scopeBtn = $("toggleVocabScopeBtn");
    if (scopeBtn) {
      scopeBtn.addEventListener("click", () => {
        state.vocabShowAll = !state.vocabShowAll;
        renderInspector();
      });
    }
    const expBtn = $("expandRestVocabBtn");
    if (expBtn) {
      expBtn.addEventListener("click", () => {
        state.vocabShowAll = true;
        renderInspector();
      });
    }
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
    const m = computeReadingMetrics();
    const badges = computeBadges(m);
    const unlockedCnt = badges.filter((b) => b.ok).length;
    const doneList = Object.values(state.readArticles).reverse();
    const doneToday = state.articles.filter((a) => !!state.readArticles[a.id]).length;
    const pct = Math.round((doneToday / Math.max(state.articles.length, 1)) * 100);
    box.innerHTML = `
      <div class="card stats-hero-card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <span style="font-size:14.5px; font-weight:700;">阅读数据总览</span>
          <button class="btn btn-xs" id="openSharePosterBtn" style="background:rgba(255,255,255,0.22); color:#fff; border:1px solid rgba(255,255,255,0.35);">生成打卡图</button>
        </div>
        <div class="stats-kpi-grid">
          <div class="stats-kpi"><strong>${m.totalWords.toLocaleString()}</strong><span>累计阅读词数</span></div>
          <div class="stats-kpi"><strong>${m.todayWords.toLocaleString()}</strong><span>今日阅读词数</span></div>
          <div class="stats-kpi"><strong>${m.streakDays} 天</strong><span>连续打卡</span></div>
        </div>
        <div style="display:flex; justify-content:space-between; font-size:11.5px; margin-bottom:5px; color:rgba(255,255,255,0.9);">
          <span>今日精选进度</span><span>${doneToday} / 10 篇</span>
        </div>
        <div style="height:7px; background:rgba(255,255,255,0.22); border-radius:99px; overflow:hidden; margin-bottom:8px;">
          <div style="width:${pct}%; height:100%; background:#FFFFFF; border-radius:99px;"></div>
        </div>
        <div style="font-size:11px; color:rgba(255,255,255,0.82);">
          最近刷新：${escapeHtml(state.refreshedAt)} · 个人数据仅存本机
        </div>
      </div>

      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:baseline;">
          <span style="font-size:13px; font-weight:700; color:var(--text);">阅读字数目标</span>
          <span style="font-size:12px; font-weight:700; color:var(--topic-accent);">${m.totalWords.toLocaleString()} / ${m.wordGoal.toLocaleString()} 词 (${m.goalPct}%)</span>
        </div>
        <div style="height:8px; background:var(--well); border-radius:99px; overflow:hidden; margin:8px 0;">
          <div style="width:${m.goalPct}%; height:100%; background:var(--topic-grad); border-radius:99px; transition:width 0.3s ease;"></div>
        </div>
        <div style="font-size:11.5px; color:var(--text-secondary);">
          ${m.totalWords >= m.wordGoal ? "已达成当前阅读字数目标，解锁「目标达成」徽章！可设定更高目标继续挑战。" : `距离达成目标解锁「目标达成」徽章还差 <strong>${(m.wordGoal - m.totalWords).toLocaleString()}</strong> 词`}
        </div>
        <div class="goal-presets">
          ${[3000, 5000, 10000, 30000].map((g) => `<button class="goal-chip ${m.wordGoal === g ? "active" : ""}" data-goal-preset="${g}">${g >= 10000 ? g / 10000 + "万词" : g / 1000 + "千词"}</button>`).join("")}
        </div>
        <div class="goal-custom-row">
          <input id="customGoalInput" class="goal-input" type="number" min="500" step="500" placeholder="自定义字数目标（如 8000）" value="${m.wordGoal}" />
          <button class="btn btn-xs btn-topic" id="saveGoalBtn">设定</button>
        </div>
      </div>

      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:baseline;">
          <span style="font-size:13px; font-weight:700; color:var(--text);">成就徽章墙 (${unlockedCnt}/${badges.length})</span>
          <button class="btn btn-xs btn-ghost" id="shareBadgeBtn">晒成就图</button>
        </div>
        <div class="badge-grid">
          ${badges
            .map(
              (b) => `
              <div class="badge-tile ${b.ok ? "unlocked" : "locked"}" title="${escapeHtml(b.desc)}">
                <div class="badge-orb" style="background:${b.ok ? b.grad : "#94A3B8"};">${BADGE_SVG[b.icon] || BADGE_SVG.award}</div>
                <div class="badge-name">${escapeHtml(b.name)}</div>
                <div class="badge-sub">${b.ok ? "已解锁" : escapeHtml(b.progress)}</div>
              </div>
            `
            )
            .join("")}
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
            ? `<div style="font-size:12px; color:var(--text-tertiary);">读完文章后点击「完成打卡」，此处会累计你的阅读字数与语速。</div>`
            : doneList
                .slice(0, 15)
                .map(
                  (r) => `
                  <div style="padding:7px 0; border-top:1px solid var(--hairline); font-size:12px;">
                    <div style="font-weight:600; color:var(--text);">${escapeHtml(r.title)}</div>
                    <div style="color:var(--text-tertiary); margin-top:2px;">
                      ${escapeHtml(r.date)} · ${Number(r.word_count) || 620} 词 ${r.wpm ? `· <strong style="color:var(--topic-accent);">${r.wpm} WPM</strong>` : ""}
                    </div>
                  </div>
                `
                )
                .join("")
        }
      </div>
    `;

    $("openSharePosterBtn").addEventListener("click", openSharePosterModal);
    $("shareBadgeBtn").addEventListener("click", openSharePosterModal);
    box.querySelectorAll("[data-goal-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.wordGoal = Number(btn.dataset.goalPreset);
        saveLocal(LS_WORD_GOAL, state.wordGoal);
        checkAndCelebrateNewBadges();
        renderInspector();
        showToast(`已设定阅读目标：${state.wordGoal.toLocaleString()} 词`);
      });
    });
    $("saveGoalBtn").addEventListener("click", () => {
      const val = Math.max(500, Math.min(500000, parseInt($("customGoalInput").value, 10) || 5000));
      state.wordGoal = val;
      saveLocal(LS_WORD_GOAL, state.wordGoal);
      checkAndCelebrateNewBadges();
      renderInspector();
      showToast(`已设定自定义阅读目标：${val.toLocaleString()} 词`);
    });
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

// ===== VOCAB NOTEBOOK (EBBINGHAUS REVIEW + CROSS-DEVICE SYNC CODE) =====
const EBBINGHAUS_DAYS = [1, 3, 7, 15, 30];

function isWordDueForReview(item) {
  if (!item || item.mastered) return false;
  if (!item.next_review_ts) return true;
  return Date.now() >= Number(item.next_review_ts);
}

function advanceWordReview(word) {
  const key = word.toLowerCase();
  const item = state.savedVocab[key];
  if (!item) return;
  const stg = Math.min(EBBINGHAUS_DAYS.length - 1, Number(item.review_stage || 0) + 1);
  const days = EBBINGHAUS_DAYS[stg];
  item.review_stage = stg;
  item.next_review_ts = Date.now() + days * 86400000;
  if (stg >= EBBINGHAUS_DAYS.length - 1) item.mastered = true;
  saveLocal(LS_VOCAB, state.savedVocab);
  showToast(`已巩固「${item.word}」，艾宾浩斯计划 ${days} 天后再复习`);
}

function generateSyncCode() {
  const payload = {
    v: 1,
    vocab: state.savedVocab,
    read: state.readArticles,
    goal: state.wordGoal,
    meta: state.meta,
  };
  const jsonStr = JSON.stringify(payload);
  const bytes = new TextEncoder().encode(jsonStr);
  let bin = "";
  bytes.forEach((b) => { bin += String.fromCharCode(b); });
  return "YR1:" + btoa(bin);
}

function restoreFromSyncCode(rawCode) {
  const code = (rawCode || "").trim();
  if (!code.startsWith("YR1:")) {
    showToast("同步码格式无效（应以 YR1: 开头）");
    return false;
  }
  try {
    const bin = atob(code.slice(4));
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const data = JSON.parse(new TextDecoder().decode(bytes));
    if (data.vocab && typeof data.vocab === "object") {
      state.savedVocab = Object.assign({}, state.savedVocab, data.vocab);
      saveLocal(LS_VOCAB, state.savedVocab);
    }
    if (data.read && typeof data.read === "object") {
      state.readArticles = Object.assign({}, state.readArticles, data.read);
      saveLocal(LS_READ, state.readArticles);
    }
    if (data.goal) {
      state.wordGoal = Number(data.goal) || 5000;
      saveLocal(LS_WORD_GOAL, state.wordGoal);
    }
    if (data.meta && typeof data.meta === "object") {
      state.meta = {
        audio_finished: Math.max(Number((state.meta && state.meta.audio_finished) || 0), Number(data.meta.audio_finished || 0)),
        unlocked_badges: Array.from(new Set([...((state.meta && state.meta.unlocked_badges) || []), ...(data.meta.unlocked_badges || [])])),
      };
      saveLocal(LS_META, state.meta);
    }
    updateTopStats();
    renderArticleList();
    renderInspector();
    renderNotebook();
    showToast("同步成功！生词本、阅读字数与成就徽章已合并恢复");
    return true;
  } catch {
    showToast("同步码解析失败，请确认复制完整");
    return false;
  }
}

function openNotebook() {
  $("notebookBackdrop").classList.add("show");
  renderNotebook();
}
function closeNotebook() {
  $("notebookBackdrop").classList.remove("show");
}

function renderNotebook() {
  const body = $("notebookBody");
  const allList = Object.values(state.savedVocab).reverse();
  const dueList = allList.filter(isWordDueForReview);
  const masteredList = allList.filter((x) => x.mastered);

  const syncHtml = state.nbSyncOpen
    ? `<div class="sync-box">
        <div style="font-weight:700; color:var(--text);">跨设备同步码（免注册在手机/电脑间同步生词本与战绩）</div>
        <div style="margin-top:4px;">点「复制本机同步码」发到微信，在新设备粘贴并点「恢复合并」即可。</div>
        <textarea id="syncCodeArea" placeholder="在此粘贴另一台设备的 YR1:... 同步码">${escapeHtml(generateSyncCode())}</textarea>
        <div style="display:flex; gap:6px; justify-content:flex-end;">
          <button class="btn btn-xs btn-topic" id="copySyncBtn">复制本机同步码</button>
          <button class="btn btn-xs btn-active" id="applySyncBtn">粘贴并恢复合并</button>
        </div>
      </div>`
    : "";

  const filterBar = `
    <div class="nb-filter-row">
      <button class="goal-chip ${state.nbFilter === "all" ? "active" : ""}" data-nbf="all">全部 (${allList.length})</button>
      <button class="goal-chip ${state.nbFilter === "due" ? "active" : ""}" data-nbf="due">今日待复习 (${dueList.length})</button>
      <button class="goal-chip ${state.nbFilter === "mastered" ? "active" : ""}" data-nbf="mastered">已掌握 (${masteredList.length})</button>
    </div>
  `;

  const list = state.nbFilter === "due" ? dueList : state.nbFilter === "mastered" ? masteredList : allList;

  const bindSyncAndFilters = () => {
    body.querySelectorAll("[data-nbf]").forEach((b) => {
      b.addEventListener("click", () => {
        state.nbFilter = b.dataset.nbf;
        state.flashcardIdx = 0;
        renderNotebook();
      });
    });
    const cp = $("copySyncBtn");
    if (cp) {
      cp.addEventListener("click", async () => {
        const code = generateSyncCode();
        const ta = $("syncCodeArea");
        if (ta) ta.value = code;
        try {
          await navigator.clipboard.writeText(code);
          showToast("已复制同步码！微信发给另一台设备即可一键恢复");
        } catch {
          if (ta) { ta.select(); document.execCommand("copy"); }
          showToast("同步码已选中复制");
        }
      });
    }
    const ap = $("applySyncBtn");
    if (ap) {
      ap.addEventListener("click", () => {
        const ta = $("syncCodeArea");
        if (ta) restoreFromSyncCode(ta.value);
      });
    }
  };

  if (!list.length) {
    body.innerHTML = syncHtml + filterBar + `<div class="loading-state">${
      state.nbFilter === "due"
        ? "太棒了，今日艾宾浩斯待复习生词已全部清空！"
        : "当前分组暂无生词<br><br>阅读时点击任意单词即可一键收藏至此，支持跨设备同步码备份。"
    }</div>`;
    bindSyncAndFilters();
    return;
  }

  if (state.flashcardMode) {
    const idx = state.flashcardIdx % list.length;
    const item = list[idx];
    body.innerHTML = syncHtml + filterBar + `
      <div style="display:flex; justify-content:space-between; margin-bottom:10px; font-size:12px; color:var(--text-secondary);">
        <span>闪卡 ${idx + 1} / ${list.length}</span>
        <span>${item.mastered ? "已掌握" : `艾宾浩斯第 ${(item.review_stage || 0) + 1} 轮`}</span>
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
        <button class="btn btn-active" id="fcReview">记住了 (+复习周期)</button>
        <button class="btn btn-topic" id="fcNext">下一个</button>
      </div>
    `;
    bindSyncAndFilters();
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
    $("fcReview").addEventListener("click", () => {
      advanceWordReview(item.word);
      state.flashcardFlipped = false;
      renderNotebook();
    });
    return;
  }

  body.innerHTML = syncHtml + filterBar + list
    .map(
      (item) => {
        const due = isWordDueForReview(item);
        return `
      <div class="card" style="${item.mastered ? "opacity:0.55;" : ""}">
        <div class="v-top">
          <div>
            <span class="v-word" style="cursor:pointer;" data-nb-speak="${escapeHtml(item.word)}">${escapeHtml(item.word)}</span>
            <button class="speak-mini-btn" data-nb-speak="${escapeHtml(item.word)}" title="点击发音">${SPEAKER_SVG}</button>
            <span class="v-head-hint">${escapeHtml(item.phonetic || "")}</span>
            ${due ? `<span class="freq-badge freq-3">待复习</span>` : ""}
          </div>
          <div style="display:flex; gap:4px;">
            ${due ? `<button class="btn btn-xs btn-topic" data-nb-review="${escapeHtml(item.word)}">记住了</button>` : ""}
            <button class="btn btn-xs ${item.mastered ? "btn-active" : "btn-ghost"}" data-nb-master="${escapeHtml(item.word)}">
              ${item.mastered ? "已掌握" : "掌握"}
            </button>
            <button class="btn btn-xs btn-ghost" data-nb-del="${escapeHtml(item.word)}">删除</button>
          </div>
        </div>
        <div class="v-cn">${escapeHtml(item.cn || "")}</div>
        ${item.synonyms ? `<div class="v-syns">${escapeHtml(item.synonyms)}</div>` : ""}
      </div>
    `;
      }
    )
    .join("");

  bindSyncAndFilters();
  body.querySelectorAll("[data-nb-review]").forEach((b) => {
    b.addEventListener("click", () => {
      advanceWordReview(b.dataset.nbReview);
      renderNotebook();
    });
  });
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
  $("toggleSyncBtn").addEventListener("click", () => {
    state.nbSyncOpen = !state.nbSyncOpen;
    $("toggleSyncBtn").classList.toggle("btn-active", state.nbSyncOpen);
    renderNotebook();
  });
  $("toggleFlashcardBtn").addEventListener("click", () => {
    state.flashcardMode = !state.flashcardMode;
    state.flashcardFlipped = false;
    $("toggleFlashcardBtn").classList.toggle("btn-active", state.flashcardMode);
    renderNotebook();
  });
  $("exportVocabBtn").addEventListener("click", exportVocabMarkdown);

  // Mobile bottom tab bar
  document.querySelectorAll("#mobileTabbar .mob-tab").forEach((btn) => {
    btn.addEventListener("click", () => setMobileView(btn.dataset.mobView));
  });

  // Selection floating popover buttons
  $("selCloseBtn").addEventListener("click", hideSelectionPop);
  $("selTranslateBtn").addEventListener("click", async () => {
    const txt = state.selectedText;
    if (!txt) return;
    const box = $("selResult");
    box.style.display = "block";
    box.textContent = "正在翻译所选内容…";
    try {
      const res = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: txt }),
      });
      const data = await res.json();
      box.textContent = data.zh || "暂无译文";
    } catch {
      box.textContent = "翻译失败，请稍后重试";
    }
  });
  $("selSpeakBtn").addEventListener("click", async () => {
    const txt = state.selectedText;
    if (!txt) return;
    if (txt.length <= 55) {
      speakWord(txt);
    } else {
      try {
        showToast("正在播放所选句子真人朗读…");
        const url = await _fetchParaBlobUrl(txt, (state.audioPref && state.audioPref.voice) || "uk_f");
        const p = _getAudioPlayer();
        p.pause();
        p.src = url;
        p.play().catch(() => {});
      } catch {
        speakWord(txt);
      }
    }
  });
  $("selDissectBtn").addEventListener("click", () => {
    const txt = state.selectedText;
    if (!txt) return;
    hideSelectionPop();
    state.activeTab = "syntax";
    updateTabButtons();
    renderInspector();
    if (window.innerWidth <= 860) setMobileView("inspector");
    const ta = $("customSentInput");
    if (ta) {
      ta.value = txt;
      runCustomSentenceAnalysis();
    }
  });

  $("closePosterBtn").addEventListener("click", () => $("sharePosterBackdrop").classList.remove("show"));
  $("downloadPosterBtn").addEventListener("click", downloadSharePoster);
  $("sharePosterBackdrop").addEventListener("click", (e) => {
    if (e.target === $("sharePosterBackdrop")) $("sharePosterBackdrop").classList.remove("show");
  });

  $("wpClose").addEventListener("click", hideWordPopup);
  $("wpSaveBtn").addEventListener("click", () => {
    if (state.currentPopupData) saveWordToNotebook(state.currentPopupData);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      hideWordPopup();
      hideSelectionPop();
      closeNotebook();
      $("sharePosterBackdrop").classList.remove("show");
    }
  });

  document.querySelectorAll("#examModeSwitcher .mode-btn, #discoveryModeBar .dmode-btn").forEach((b) => {
    b.addEventListener("click", () => switchExamMode(b.dataset.mode));
  });

  // Top Floating Liquid Glass View Switcher (今日导览 | 精读工作台) & Slim Brief Strip
  document.querySelectorAll("[data-set-view]").forEach((b) => {
    b.addEventListener("click", () => setActiveView(b.dataset.setView));
  });
  const brandHomeBtn = $("brandHomeBtn");
  if (brandHomeBtn) brandHomeBtn.addEventListener("click", () => setActiveView("discovery"));
  const discEnterBtn = $("discEnterStudioBtn");
  if (discEnterBtn) discEnterBtn.addEventListener("click", () => setActiveView("studio"));
  const briefBackBtn = $("briefBackToDiscBtn");
  if (briefBackBtn) briefBackBtn.addEventListener("click", () => setActiveView("discovery"));
  const toggleBriefBtn = $("toggleSlimBriefBtn");
  if (toggleBriefBtn) {
    toggleBriefBtn.addEventListener("click", () => {
      state.slimBriefCollapsed = !state.slimBriefCollapsed;
      $("slimBriefWrap").classList.toggle("collapsed", state.slimBriefCollapsed);
      toggleBriefBtn.textContent = state.slimBriefCollapsed ? "展开导读 ⌄" : "收起 ⌃";
    });
  }

  // Respect ?view=studio query param; default to Discovery Hall!
  const initView = (new URLSearchParams(window.location.search).get("view") || "").toLowerCase();
  setActiveView(initView === "studio" ? "studio" : "discovery");

  state.activeMode = _detectInitialMode();
  updateModeSwitcherUI();

  startBeijingClock();
  await Promise.all([loadLexicon(state.activeMode), loadDailyArticles(state.activeMode)]);
});
