# -*- coding: utf-8 -*-
"""
IELTS Daily Reading Web Server (Beijing Time UTC+8 Auto-Refresh + Live Internet Articles).
Zero external web framework required (uses Python stdlib ThreadingHTTPServer).
"""

import asyncio
import concurrent.futures
import hashlib
import hmac
import json
import mimetypes
import os
import re
import threading
import time
from datetime import datetime, timedelta
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import requests

from article_fetcher import (
    BJ_TZ,
    beijing_now,
    beijing_today_str,
    fetch_curated_articles,
)
from ielts_nlp import (
    APP_DIR,
    DATA_DIR,
    IELTS_TOPICS,
    analyze_single_sentence,
    get_lexicon,
    get_mode_lexicon,
)
from exam_modes import (
    EXAM_MODES,
    VALID_MODES,
    normalize_mode,
)
from text_simplifier import adapt_article_difficulty
from quiz_generator import get_or_generate_quiz
from cover_service import (
    attach_covers_to_articles,
    get_hook_diagnostics,
    has_live_photo_api,
    has_llm_hook_api,
    needs_live_enrichment,
)
from site_pages import (
    adsense_head_tag,
    build_ssr_daily_digest,
    ga4_head_tag,
    get_adsense_client_id,
    get_ga_measurement_id,
    homepage_seo_jsonld,
    render_about_page,
    render_ads_txt,
    render_analytics_login_page,
    render_analytics_page,
    render_articles_index_page,
    render_cet_page,
    render_contact_page,
    render_disclaimer_page,
    render_english_reading_page,
    render_guides_page,
    render_ielts_g_page,
    render_kaoyan_page,
    render_privacy_page,
    render_robots_txt,
    render_sitemap_xml,
    render_standalone_article_page,
    render_synonyms_page,
    render_waikan_page,
)

STATIC_DIR = os.path.join(APP_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

DAILY_CACHE_PATH = os.path.join(DATA_DIR, "daily_cache.json")
USER_STATE_PATH = os.path.join(DATA_DIR, "user_state.json")
DICT_CACHE_PATH = os.path.join(DATA_DIR, "dict_cache.json")
TRANS_CACHE_PATH = os.path.join(DATA_DIR, "trans_cache.json")
TRAFFIC_STATS_PATH = os.path.join(DATA_DIR, "traffic_stats.json")
_STATS_DIRTY = 0

_LOCK = threading.RLock()
_REFRESHING_MODES = set()
_LAST_CRAWL_TS = {}  # mode -> unix timestamp of last manual crawl (cooldown guard)
_MAX_DAILY_BATCHES = 3
_REFRESH_COOLDOWN_SEC = 120
_TTS_CACHE = {}  # (word_lower, accent) -> bytes (LRU capped at 400)
_PARA_TTS_CACHE = {}  # (md5_hash, voice_id) -> bytes (LRU capped at 40 paragraphs, ~8MB max)
_PAGE_CACHE = {}  # (route, adsense_id) -> rendered HTML string (0% CPU repeated hits)

NEURAL_VOICES = {
    "uk_f": "en-GB-SoniaNeural",
    "uk_m": "en-GB-RyanNeural",
    "us_f": "en-US-AriaNeural",
}


def _split_tts_chunks(text: str, max_len: int = 175) -> list:
    """Split a paragraph into natural <=175-char chunks for fallback HTTP TTS engines."""
    sents = re.split(r"(?<=[.!?;:])\s+", text.strip())
    chunks = []
    cur = ""
    for s in sents:
        s = s.strip()
        if not s:
            continue
        if len(cur) + len(s) + 1 <= max_len:
            cur = (cur + " " + s).strip()
        else:
            if cur:
                chunks.append(cur)
            if len(s) <= max_len:
                cur = s
            else:
                # Split extra-long sentence on commas or spaces
                parts = re.split(r"(?<=,)\s+", s)
                sub = ""
                for p in parts:
                    if len(sub) + len(p) + 1 <= max_len:
                        sub = (sub + " " + p).strip()
                    else:
                        if sub:
                            chunks.append(sub)
                        while len(p) > max_len:
                            cut = p.rfind(" ", 0, max_len)
                            if cut < 40:
                                cut = max_len
                            chunks.append(p[:cut].strip())
                            p = p[cut:].strip()
                        sub = p
                cur = sub
    if cur:
        chunks.append(cur)
    return chunks


def synthesize_paragraph_audio(text: str, voice_key: str = "uk_f") -> bytes:
    """
    Free studio-quality human neural narration for an English paragraph (for full-article listening).
    Primary: Microsoft Neural Edge-TTS (en-GB-SoniaNeural / en-GB-RyanNeural / en-US-AriaNeural).
    Fallback: Chunked free Google/Youdao MP3 synthesis.
    Cached in bounded LRU RAM cache (max 40 paragraphs) for instant zero-CPU replay.
    """
    clean = " ".join((text or "").strip().split())
    if not clean:
        return b""
    clean = clean[:1600]
    vk = voice_key if voice_key in NEURAL_VOICES else "uk_f"
    voice_name = NEURAL_VOICES[vk]
    hkey = (hashlib.md5(clean.encode("utf-8")).hexdigest(), vk)

    with _LOCK:
        cached = _PARA_TTS_CACHE.get(hkey)
    if cached:
        return cached

    audio_bytes = b""

    # 1) Primary: Microsoft Edge Neural TTS (completely free, broadcast-quality human voice!)
    try:
        import edge_tts  # type: ignore

        async def _run_edge():
            comm = edge_tts.Communicate(clean, voice_name)
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    buf.extend(chunk["data"])
            return bytes(buf)

        audio_bytes = asyncio.run(_run_edge())
    except Exception as e:
        print(f"[tts-para] edge-tts fallback triggered ({type(e).__name__}: {e})")
        audio_bytes = b""

    # 2) Fallback: Seamless chunked Google Translate TTS / Youdao MP3
    if len(audio_bytes) < 1024:
        chunks = _split_tts_chunks(clean, max_len=175)
        tl = "en-US" if vk == "us_f" else "en-GB"
        yd_type = 2 if vk == "us_f" else 1
        buf = bytearray()
        for ch in chunks:
            got = b""
            try:
                r = requests.get(
                    "https://translate.google.com/translate_tts",
                    params={"ie": "UTF-8", "client": "tw-ob", "tl": tl, "q": ch},
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=8.0,
                )
                if r.ok and len(r.content) > 400:
                    got = r.content
            except Exception:
                pass
            if not got:
                try:
                    r2 = requests.get(
                        "https://dict.youdao.com/dictvoice",
                        params={"audio": ch, "type": yd_type},
                        headers={"User-Agent": "Mozilla/5.0"},
                        timeout=8.0,
                    )
                    if r2.ok and len(r2.content) > 400:
                        got = r2.content
                except Exception:
                    pass
            if got:
                buf.extend(got)
        if len(buf) > 1024:
            audio_bytes = bytes(buf)

    if len(audio_bytes) > 1024:
        with _LOCK:
            if len(_PARA_TTS_CACHE) >= 40:
                _PARA_TTS_CACHE.pop(next(iter(_PARA_TTS_CACHE)))
            _PARA_TTS_CACHE[hkey] = audio_bytes
    return audio_bytes


def _daily_cache_path(mode: str = "ielts_a") -> str:
    m = normalize_mode(mode)
    if m == "ielts_a":
        return DAILY_CACHE_PATH
    return os.path.join(DATA_DIR, f"daily_cache_{m}.json")


def _get_cached_page(route: str, builder):
    key = (route, get_adsense_client_id(), get_ga_measurement_id())
    html_str = _PAGE_CACHE.get(key)
    if html_str is None:
        html_str = builder()
        _PAGE_CACHE[key] = html_str
    return html_str


_TRAFFIC_MEM = None


def _get_analytics_secret() -> str:
    return (os.environ.get("ANALYTICS_KEY") or "").strip()


def _analytics_cookie_token(secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), b"yasireading_admin_v1", hashlib.sha256).hexdigest()


def _is_analytics_authorized(headers, qs: dict) -> bool:
    secret = _get_analytics_secret()
    if not secret:
        return False
    # Check query param ?key=...
    qkey = ((qs.get("key") or [""])[0]).strip()
    if qkey and hmac.compare_digest(qkey, secret):
        return True
    # Check HttpOnly cookie yr_admin
    raw_cookie = headers.get("Cookie", "")
    if raw_cookie:
        try:
            c = SimpleCookie()
            c.load(raw_cookie)
            if "yr_admin" in c:
                expected = _analytics_cookie_token(secret)
                if hmac.compare_digest(c["yr_admin"].value, expected):
                    return True
        except Exception:
            pass
    return False


def _get_traffic_stats() -> dict:
    global _TRAFFIC_MEM
    with _LOCK:
        if _TRAFFIC_MEM is None:
            _TRAFFIC_MEM = _load_json(TRAFFIC_STATS_PATH, {
                "total_pv": 0,
                "daily": {},
                "devices": {"mobile": 0, "desktop": 0},
                "modes": {},
                "pages": {},
            })
        return _TRAFFIC_MEM


def record_visit(page_path: str, ua: str = "", mode: str = ""):
    """Privacy-preserving traffic counter (no IP/cookies stored; skips bots & health monitors)."""
    global _STATS_DIRTY
    ual = (ua or "").lower()
    if any(b in ual for b in ("uptimerobot", "bot", "spider", "crawler", "headless", "curl")):
        return
    is_mobile = any(m in ual for m in ("iphone", "android", "mobile", "ipad", "micromessenger"))
    today = beijing_today_str()
    with _LOCK:
        st = _get_traffic_stats()
        if page_path:
            st["total_pv"] = int(st.get("total_pv", 0)) + 1
            st["daily"][today] = int(st["daily"].get(today, 0)) + 1
            dev_key = "mobile" if is_mobile else "desktop"
            st["devices"][dev_key] = int(st["devices"].get(dev_key, 0)) + 1
            st["pages"][page_path] = int(st["pages"].get(page_path, 0)) + 1
        if mode:
            st["modes"][mode] = int(st["modes"].get(mode, 0)) + 1
        _STATS_DIRTY += 1
        if _STATS_DIRTY >= 5:
            _STATS_DIRTY = 0
            try:
                _save_json(TRAFFIC_STATS_PATH, st)
            except Exception:
                pass


def fetch_tts_audio(word: str, accent: str = "uk") -> bytes:
    """Fetch studio-quality English pronunciation MP3 (British/American) with multi-source fallback."""
    clean = " ".join((word or "").strip().strip(".,;:!?\"'()[]—–-").split())
    if not clean or len(clean) > 80:
        return b""
    acc = "us" if accent == "us" else "uk"
    cache_key = (clean.lower(), acc)
    with _LOCK:
        cached = _TTS_CACHE.get(cache_key)
    if cached:
        return cached

    audio_bytes = b""
    # 1) Primary: Youdao human pronunciation MP3 (type=1 UK British IELTS, type=2 US American)
    try:
        r = requests.get(
            "https://dict.youdao.com/dictvoice",
            params={"audio": clean, "type": 2 if acc == "us" else 1},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6.0,
        )
        if r.ok and len(r.content) > 512 and ("audio" in r.headers.get("Content-Type", "").lower() or r.content[:3] == b"ID3" or r.content[:2] == b"\xff\xfb"):
            audio_bytes = r.content
    except Exception:
        pass

    # 2) Fallback: Google Translate TTS MP3
    if not audio_bytes:
        try:
            r2 = requests.get(
                "https://translate.google.com/translate_tts",
                params={"ie": "UTF-8", "client": "tw-ob", "tl": "en-US" if acc == "us" else "en-GB", "q": clean},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=6.0,
            )
            if r2.ok and len(r2.content) > 512:
                audio_bytes = r2.content
        except Exception:
            pass

    if audio_bytes:
        with _LOCK:
            if len(_TTS_CACHE) >= 400:
                _TTS_CACHE.pop(next(iter(_TTS_CACHE)))
            _TTS_CACHE[cache_key] = audio_bytes
    return audio_bytes


def _load_json(path: str, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default


def _save_json(path: str, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def get_user_state() -> dict:
    with _LOCK:
        st = _load_json(USER_STATE_PATH, {
            "read_articles": {},     # article_id -> {title, topic, wpm, seconds, date}
            "saved_vocab": {},       # word_lower -> {word, cn, phonetic, synonyms, note, mastered, added_at}
            "seen_urls": [],         # rolling history of up to 150 shown article URLs
            "daily_history": {},     # beijing_date -> count of completed articles
        })
        return st


def save_user_state(st: dict):
    with _LOCK:
        _save_json(USER_STATE_PATH, st)


def get_next_beijing_midnight_iso() -> str:
    now = beijing_now()
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return tomorrow.isoformat()


def _normalize_cache_batches(cache: dict) -> list:
    """Return list of batch dicts [{batch_num, refreshed_at, articles}, ...] backward-compatibly."""
    if not cache:
        return []
    batches = cache.get("batches")
    if isinstance(batches, list) and batches:
        return batches
    arts = cache.get("articles") or []
    if arts:
        return [{
            "batch_num": int(cache.get("batch_num", 1)),
            "refreshed_at": cache.get("refreshed_at", ""),
            "articles": arts,
        }]
    return []


def _select_batch_payload(cache: dict, requested_batch: int = 1) -> dict:
    """Pick the specific batch requested by this individual user without affecting other users."""
    batches = _normalize_cache_batches(cache)
    if not batches:
        return {
            "beijing_date": cache.get("beijing_date", beijing_today_str()) if cache else beijing_today_str(),
            "refreshed_at": cache.get("refreshed_at", "") if cache else "",
            "batch_num": 1,
            "total_batches": 0,
            "articles": [],
        }
    idx = max(0, min(len(batches) - 1, int(requested_batch or 1) - 1))
    chosen = batches[idx]
    return {
        "beijing_date": cache.get("beijing_date", beijing_today_str()),
        "refreshed_at": chosen.get("refreshed_at") or cache.get("refreshed_at", ""),
        "batch_num": idx + 1,
        "total_batches": len(batches),
        "articles": chosen.get("articles", []),
    }


_ENRICHING_KEYS = set()
_LAST_ENRICH_TS = {}
_ENRICH_COOLDOWN_SEC = 75


def _trigger_bg_enrichment(mode: str, batch_num: int) -> bool:
    """
    Upgrade cached articles with live Gemini hooks & Unsplash covers in a background daemon thread
    so GET /api/daily ALWAYS returns in <30ms and NEVER blocks on external APIs!
    """
    m = normalize_mode(mode)
    ekey = f"{m}:{int(batch_num or 1)}"
    now = time.time()
    with _LOCK:
        if ekey in _ENRICHING_KEYS:
            return True
        if now - _LAST_ENRICH_TS.get(ekey, 0) < _ENRICH_COOLDOWN_SEC:
            return False
        _ENRICHING_KEYS.add(ekey)
        _LAST_ENRICH_TS[ekey] = now

    def _worker():
        cpath = _daily_cache_path(m)
        try:
            with _LOCK:
                cache = _load_json(cpath, None)
            if not cache:
                return
            payload = _select_batch_payload(cache, batch_num)
            arts = payload.get("articles") or []
            if not arts:
                return
            if attach_covers_to_articles(arts, allow_live_api=True):
                with _LOCK:
                    _save_json(cpath, cache)
        except Exception as e:
            print(f"[enrich:{ekey}] warn: {e}")
        finally:
            with _LOCK:
                _ENRICHING_KEYS.discard(ekey)

    threading.Thread(target=_worker, daemon=True).start()
    return True


def get_daily_fast(mode: str = "ielts_a", batch: int = 1) -> tuple:
    """
    Stale-While-Revalidate: return this user's requested batch immediately (<30ms, ZERO network blocking!).
    Any live Gemini hooks, Unsplash upgrades, or midnight refreshes run purely in background threads.
    """
    m = normalize_mode(mode)
    today = beijing_today_str()
    cpath = _daily_cache_path(m)
    with _LOCK:
        cache = _load_json(cpath, None)
        already_refreshing = m in _REFRESHING_MODES

    batches = _normalize_cache_batches(cache)
    if batches and len(batches[0].get("articles", [])) >= 1:
        payload = _select_batch_payload(cache, batch)
        # Instant local-only pass (<5ms): normalize 150-WPM duration, purge clichés, apply cached hooks/covers
        try:
            if attach_covers_to_articles(payload["articles"], allow_live_api=False):
                with _LOCK:
                    _save_json(cpath, cache)
        except Exception as e:
            print(f"[covers:{m}] local backfill warn: {e}")

        enriching = False
        if needs_live_enrichment(payload["articles"]):
            enriching = _trigger_bg_enrichment(m, payload.get("batch_num", 1))

        needs_bg = (cache.get("beijing_date") != today) or (len(batches[0].get("articles", [])) < 6)
        if needs_bg and not already_refreshing:
            threading.Thread(
                target=refresh_daily_articles,
                kwargs={"force": True, "mode": m, "reset_day": (cache.get("beijing_date") != today)},
                daemon=True,
            ).start()
            return payload, True
        return payload, (already_refreshing or enriching)

    fresh = refresh_daily_articles(force=True, mode=m, reset_day=True)
    fresh_cache = fresh.get("_cache") if isinstance(fresh, dict) and "_cache" in fresh else fresh
    payload = _select_batch_payload(fresh_cache, 1)
    try:
        if attach_covers_to_articles(payload["articles"], allow_live_api=False):
            with _LOCK:
                _save_json(cpath, fresh_cache)
    except Exception as e:
        print(f"[covers:{m}] fresh local backfill warn: {e}")
    enriching = False
    if needs_live_enrichment(payload["articles"]):
        enriching = _trigger_bg_enrichment(m, payload.get("batch_num", 1))
    return payload, enriching


def refresh_daily_articles(
    force: bool = False,
    mode: str = "ielts_a",
    current_batch: int = 0,
    reset_day: bool = False,
) -> dict:
    """
    Multi-user isolated batch pool refresh:
    - Midnight / new Beijing day (`reset_day=True`): creates fresh Batch 1 for the new day.
    - User manual refresh (`reset_day=False`):
        1) If a next batch already exists in today's pool, return it instantly (<20ms) for THIS user only.
        2) Otherwise, if pool < _MAX_DAILY_BATCHES and cooldown passed, crawl & APPEND a new batch
           (NEVER overwriting existing batches so other visitors are 100% unaffected!).
        3) If pool is full (3 batches) or within cooldown, cycle cleanly through existing batches!
    """
    m = normalize_mode(mode)
    today = beijing_today_str()
    cpath = _daily_cache_path(m)

    with _LOCK:
        cache = _load_json(cpath, None)
        is_same_day = bool(cache and cache.get("beijing_date") == today)
        batches = _normalize_cache_batches(cache) if is_same_day else []

        # Manual user click: check if next batch ALREADY exists in pool -> 0ms switch, zero impact on others!
        if not reset_day and is_same_day and batches:
            if current_batch and current_batch < len(batches):
                return {"_cache": cache, "_selected_batch": current_batch + 1, "_note": "cached_next"}

            # Pool already at max daily batches (3 x 10 = 30 articles/day per mode) -> cycle cleanly
            if len(batches) >= _MAX_DAILY_BATCHES:
                next_b = (current_batch % len(batches)) + 1 if current_batch else 1
                return {"_cache": cache, "_selected_batch": next_b, "_note": "cycled_pool"}

            # Cooldown / concurrent crawl protection so Render Free tier can never be flooded
            now_ts = time.time()
            last_ts = _LAST_CRAWL_TS.get(m, 0)
            if m in _REFRESHING_MODES or (now_ts - last_ts < _REFRESH_COOLDOWN_SEC and len(batches) >= 1):
                wait_s = max(5, int(_REFRESH_COOLDOWN_SEC - (now_ts - last_ts)))
                next_b = (current_batch % len(batches)) + 1 if len(batches) > 1 else 1
                return {
                    "_cache": cache,
                    "_selected_batch": next_b,
                    "_note": f"cooldown:{wait_s}",
                }

        if not force and is_same_day and batches and len(batches[0].get("articles", [])) >= 6:
            return {"_cache": cache, "_selected_batch": 1, "_note": "already_fresh"}

        if m in _REFRESHING_MODES and cache and _normalize_cache_batches(cache):
            return {"_cache": cache, "_selected_batch": 1, "_note": "busy"}

        _REFRESHING_MODES.add(m)
        if not reset_day:
            _LAST_CRAWL_TS[m] = time.time()

    try:
        st = get_user_state()
        seen_key = "seen_urls" if m == "ielts_a" else f"seen_urls_{m}"
        seen_urls = set(st.get(seen_key, []))
        # Exclude URLs already in today's batches so each batch has brand-new articles!
        for b in batches:
            for a in b.get("articles", []):
                if a.get("url"):
                    seen_urls.add(a["url"])

        articles = fetch_curated_articles(target_count=10, exclude_urls=seen_urls, mode=m)
        if not articles:
            print(f"[refresh_daily_articles:{m}] Warning: 0 articles fetched; keeping existing cache.")
            if cache and _normalize_cache_batches(cache):
                return {"_cache": cache, "_selected_batch": 1, "_note": "fallback"}
            raise RuntimeError(f"Failed to fetch live articles for mode={m}.")

        now_str = beijing_now().strftime("%Y-%m-%d %H:%M:%S")
        with _LOCK:
            # Reload latest cache inside lock in case another batch updated
            latest_cache = _load_json(cpath, None)
            if not reset_day and latest_cache and latest_cache.get("beijing_date") == today:
                latest_batches = _normalize_cache_batches(latest_cache)
            else:
                latest_batches = []

            new_batch_num = len(latest_batches) + 1
            new_batch_obj = {
                "batch_num": new_batch_num,
                "refreshed_at": now_str,
                "articles": articles,
            }
            latest_batches.append(new_batch_obj)
            # Cap at _MAX_DAILY_BATCHES
            latest_batches = latest_batches[:_MAX_DAILY_BATCHES]

            new_cache = {
                "mode": m,
                "beijing_date": today,
                "refreshed_at": now_str,
                "batch_num": len(latest_batches),
                "articles": latest_batches[0]["articles"],  # Batch 1 stays stable for new visitors!
                "batches": latest_batches,
            }
            _save_json(cpath, new_cache)

            updated_seen = list(seen_urls)
            for a in articles:
                u = a.get("url")
                if u and u not in seen_urls:
                    updated_seen.append(u)
            st[seen_key] = updated_seen[-120:]
            save_user_state(st)
        return {"_cache": new_cache, "_selected_batch": len(latest_batches), "_note": "appended_fresh"}
    finally:
        with _LOCK:
            _REFRESHING_MODES.discard(m)


def lookup_word(word: str, mode: str = "ielts_a") -> dict:
    """Lookup any English word: mode-tailored lexicon + Youdao Chinese + Free Dictionary API phonetic/audio."""
    w_clean = word.strip().strip(".,;:!?\"'()[]—–-").lower()
    if not w_clean:
        return {"word": word, "error": "empty"}

    m = normalize_mode(mode)
    lex, _ = get_mode_lexicon(m)
    ielts_info = None
    cid = lex["word_index"].get(w_clean) or lex["phrase_index"].get(w_clean)
    if cid:
        ielts_info = lex["clusters"].get(str(cid))

    with _LOCK:
        dcache = _load_json(DICT_CACHE_PATH, {})
    if w_clean in dcache:
        res = dict(dcache[w_clean])
        res["ielts"] = ielts_info
        return res

    result = {
        "word": w_clean,
        "phonetic": "",
        "audio": "",
        "cn": "",
        "en_defs": [],
        "ielts": ielts_info,
    }

    # Fetch Youdao Chinese + Free Dictionary API phonetic/audio concurrently (fast <= 3.5s)
    def _fetch_youdao():
        try:
            r = requests.get(
                "https://dict.youdao.com/suggest",
                params={"num": 3, "ver": "3.0", "doctype": "json", "cache": "false", "le": "en", "q": w_clean},
                timeout=8.0,
            )
            if r.ok:
                entries = r.json().get("data", {}).get("entries", [])
                for ent in entries:
                    if ent.get("entry", "").lower() == w_clean:
                        return ent.get("explain", "")
                if entries:
                    return entries[0].get("explain", "")
        except Exception:
            pass
        return ""

    def _fetch_dictapi():
        phon, aud, defs = "", "", []
        try:
            r2 = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{w_clean}", timeout=8.0)
            if r2.ok:
                arr = r2.json()
                if isinstance(arr, list) and arr:
                    entry = arr[0]
                    phon = entry.get("phonetic") or ""
                    for ph in entry.get("phonetics", []):
                        if not phon and ph.get("text"):
                            phon = ph["text"]
                        if not aud and ph.get("audio"):
                            aud = ph["audio"]
                    for m in entry.get("meanings", [])[:2]:
                        pos = m.get("partOfSpeech", "")
                        for d in m.get("definitions", [])[:2]:
                            defs.append({"pos": pos, "def": d.get("definition", ""), "ex": d.get("example", "")})
        except Exception:
            pass
        return phon, aud, defs

    ex_lk = concurrent.futures.ThreadPoolExecutor(max_workers=2)
    try:
        f_yd = ex_lk.submit(_fetch_youdao)
        f_da = ex_lk.submit(_fetch_dictapi)
        try:
            result["cn"] = f_yd.result(timeout=8.5)
        except Exception:
            pass
        try:
            phon, aud, defs = f_da.result(timeout=8.5)
            result["phonetic"] = phon
            result["audio"] = aud
            result["en_defs"] = defs
        except Exception:
            pass
    finally:
        ex_lk.shutdown(wait=False, cancel_futures=True)

    if not result["cn"] and ielts_info:
        result["cn"] = ielts_info["cn"]

    with _LOCK:
        dcache = _load_json(DICT_CACHE_PATH, {})
        dcache[w_clean] = {k: v for k, v in result.items() if k != "ielts"}
        _save_json(DICT_CACHE_PATH, dcache)

    return result


def translate_en_to_zh(text: str) -> str:
    """Translate English sentence/paragraph to Chinese using Microsoft Edge Translate API with local cache."""
    clean = " ".join(text.strip().split())
    if not clean:
        return ""
    key = hashlib.md5(clean.encode("utf-8")).hexdigest()

    with _LOCK:
        tcache = _load_json(TRANS_CACHE_PATH, {})
    if key in tcache:
        return tcache[key]

    final_zh = ""
    # Primary: Microsoft Edge Translate API (fast, accurate, handles full paragraphs)
    try:
        r = requests.post(
            "https://edge.microsoft.com/translate/translatetext",
            params={"from": "en", "to": "zh-Hans"},
            json=[clean],
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        if r.ok:
            arr = r.json()
            if isinstance(arr, list) and arr and arr[0].get("translations"):
                final_zh = arr[0]["translations"][0].get("text", "").strip()
    except Exception:
        pass

    # Fallback: MyMemory API for short sentences
    if not final_zh and len(clean) <= 450:
        try:
            r2 = requests.get(
                "https://api.mymemory.translated.net/get",
                params={"q": clean, "langpair": "en|zh-CN"},
                timeout=6,
            )
            if r2.ok:
                t = r2.json().get("responseData", {}).get("translatedText", "")
                if t and "MYMEMORY WARNING" not in t.upper():
                    final_zh = t.strip()
        except Exception:
            pass

    if final_zh:
        with _LOCK:
            tcache = _load_json(TRANS_CACHE_PATH, {})
            tcache[key] = final_zh
            _save_json(TRANS_CACHE_PATH, tcache)
    return final_zh or "（暂时无法连接在线翻译接口，请稍后重试或参考长难句主干拆解）"


def _beijing_midnight_scheduler():
    """Daemon thread that auto-refreshes each mode SEQUENTIALLY after 00:00 Beijing Time (Render-friendly)."""
    while True:
        time.sleep(90)
        try:
            today = beijing_today_str()
            for m in VALID_MODES:
                cache = _load_json(_daily_cache_path(m), None)
                if not cache or cache.get("beijing_date") != today:
                    print(f"[Auto-Refresh] New Beijing day ({today}) for mode={m}, fetching 10 fresh articles...")
                    try:
                        refresh_daily_articles(force=True, mode=m, reset_day=True)
                        print(f"[Auto-Refresh] Completed mode={m} for {today}!")
                    except Exception as e:
                        print(f"[Auto-Refresh:{m}] Error: {e}")
                    time.sleep(8)  # Gentle stagger so Render Free tier CPU/RAM stays super low
        except Exception as e:
            print(f"[Auto-Refresh] Loop error: {e}")


class IELTSHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Compact server logs
        print(f"[{beijing_now().strftime('%H:%M:%S')}] {self.address_string()} - {fmt % args}")

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass

    def _send_text(self, text: str, content_type: str = "text/html; charset=utf-8", status: int = 200):
        body = text.encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "public, max-age=300")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/daily":
            try:
                m = normalize_mode((qs.get("mode") or ["ielts_a"])[0])
                record_visit("", self.headers.get("User-Agent", ""), mode=m)
                try:
                    req_batch = max(1, int((qs.get("batch") or ["1"])[0]))
                except Exception:
                    req_batch = 1
                batch_data, is_refreshing = get_daily_fast(mode=m, batch=req_batch)
                st = get_user_state()
                self._send_json({
                    "mode": m,
                    "mode_info": EXAM_MODES[m],
                    "all_modes": [EXAM_MODES[k] for k in VALID_MODES],
                    "beijing_date": batch_data["beijing_date"],
                    "beijing_now": beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
                    "refreshed_at": batch_data["refreshed_at"],
                    "next_refresh_iso": get_next_beijing_midnight_iso(),
                    "batch_num": batch_data.get("batch_num", 1),
                    "total_batches": batch_data.get("total_batches", 1),
                    "refreshing": is_refreshing,
                    "topics": IELTS_TOPICS,
                    "articles": batch_data["articles"],
                    "user_state": {
                        "read_articles": st.get("read_articles", {}),
                        "saved_vocab": st.get("saved_vocab", {}),
                        "daily_history": st.get("daily_history", {}),
                    },
                })
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if path == "/api/lexicon":
            m = normalize_mode((qs.get("mode") or ["ielts_a"])[0])
            lex, _ = get_mode_lexicon(m)
            self._send_json({"mode": m, "clusters": lex["clusters"]})
            return

        if path == "/api/lookup":
            w = (qs.get("word") or [""])[0]
            m = normalize_mode((qs.get("mode") or ["ielts_a"])[0])
            self._send_json(lookup_word(w, mode=m))
            return

        if path == "/api/tts":
            w = (qs.get("word") or [""])[0]
            acc = (qs.get("accent") or ["uk"])[0]
            mp3 = fetch_tts_audio(w, acc)
            if not mp3:
                self.send_error(404, "Audio not available")
                return
            try:
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(mp3)))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "public, max-age=604800")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(mp3)
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                pass
            return

        if path == "/api/health":
            resp = {"status": "ok", "beijing_now": beijing_now().strftime("%Y-%m-%d %H:%M:%S")}
            if (qs.get("diag") or [""])[0] in ("1", "true"):
                resp["diag"] = get_hook_diagnostics()
            self._send_json(resp)
            return

        if path == "/api/stats":
            if not _is_analytics_authorized(self.headers, qs):
                self._send_json({"error": "Unauthorized"}, status=403)
                return
            self._send_json(_get_traffic_stats())
            return

        if path == "/favicon.ico":
            ico_path = os.path.join(STATIC_DIR, "favicon.ico")
            if os.path.isfile(ico_path):
                with open(ico_path, "rb") as f:
                    ico_data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/x-icon")
                self.send_header("Content-Length", str(len(ico_data)))
                self.send_header("Cache-Control", "public, max-age=604800")
                self.end_headers()
                self.wfile.write(ico_data)
                return
            self.send_response(204)
            self.end_headers()
            return

        # SEO, AdSense & SSR Original Content Pages
        if path == "/robots.txt":
            self._send_text(render_robots_txt(), "text/plain; charset=utf-8")
            return
        if path == "/ads.txt":
            self._send_text(render_ads_txt(), "text/plain; charset=utf-8")
            return
        if path == "/sitemap.xml":
            self._send_text(render_sitemap_xml(), "application/xml; charset=utf-8")
            return
        if path in ("/analytics", "/analytics/"):
            secret = _get_analytics_secret()
            if (qs.get("logout") or [""])[0] == "1":
                self.send_response(302)
                self.send_header("Set-Cookie", "yr_admin=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
                self.send_header("Location", "/analytics")
                self.end_headers()
                return
            if not secret:
                self._send_text(render_analytics_login_page(configured=False), "text/html; charset=utf-8", status=403)
                return
            qkey = ((qs.get("key") or [""])[0]).strip()
            if qkey:
                if hmac.compare_digest(qkey, secret):
                    tok = _analytics_cookie_token(secret)
                    self.send_response(302)
                    self.send_header("Set-Cookie", f"yr_admin={tok}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax")
                    self.send_header("Location", "/analytics")
                    self.end_headers()
                    return
                self._send_text(render_analytics_login_page(configured=True, error_msg="密码不正确，请重试"), "text/html; charset=utf-8", status=403)
                return
            if not _is_analytics_authorized(self.headers, qs):
                self._send_text(render_analytics_login_page(configured=True), "text/html; charset=utf-8", status=401)
                return
            self._send_text(render_analytics_page(_get_traffic_stats()), "text/html; charset=utf-8")
            return
        if path in ("/waikan", "/waikan/"):
            record_visit("/waikan", self.headers.get("User-Agent", ""))
            cache_a = _load_json(_daily_cache_path("ielts_a"), None)
            sample_arts = _select_batch_payload(cache_a, 1).get("articles", []) if cache_a else []
            self._send_text(render_waikan_page(sample_arts), "text/html; charset=utf-8")
            return
        if path in ("/english-reading", "/english-reading/"):
            record_visit("/english-reading", self.headers.get("User-Agent", ""))
            self._send_text(_get_cached_page("/english-reading", render_english_reading_page), "text/html; charset=utf-8")
            return
        if path in ("/articles", "/articles/"):
            record_visit("/articles", self.headers.get("User-Agent", ""))
            self._send_text(_get_cached_page("/articles", render_articles_index_page), "text/html; charset=utf-8")
            return
        if path.startswith("/article/"):
            slug = path[len("/article/"):].strip("/")
            html_out = _get_cached_page(f"/article/{slug}", lambda: render_standalone_article_page(slug))
            if not html_out:
                self.send_error(404, "Article Not Found")
                return
            record_visit(f"/article/{slug}", self.headers.get("User-Agent", ""))
            self._send_text(html_out, "text/html; charset=utf-8")
            return
        if path in ("/synonyms", "/synonyms/"):
            record_visit("/synonyms", self.headers.get("User-Agent", ""))
            html_out = _get_cached_page("/synonyms", lambda: render_synonyms_page(get_lexicon()[0]))
            self._send_text(html_out, "text/html; charset=utf-8")
            return
        if path in ("/ielts-g", "/ielts-g/"):
            record_visit("/ielts-g", self.headers.get("User-Agent", ""))
            def _build_g():
                lex_g, _ = get_mode_lexicon("ielts_g")
                items = sorted(lex_g.get("mode_only_clusters", {}).values(), key=lambda c: int(c["id"]))
                return render_ielts_g_page(items)
            self._send_text(_get_cached_page("/ielts-g", _build_g), "text/html; charset=utf-8")
            return
        if path in ("/cet", "/cet/"):
            record_visit("/cet", self.headers.get("User-Agent", ""))
            def _build_cet():
                lex_c, _ = get_mode_lexicon("cet")
                items = sorted(lex_c.get("mode_only_clusters", {}).values(), key=lambda c: int(c["id"]))
                return render_cet_page(items)
            self._send_text(_get_cached_page("/cet", _build_cet), "text/html; charset=utf-8")
            return
        if path in ("/kaoyan", "/kaoyan/"):
            record_visit("/kaoyan", self.headers.get("User-Agent", ""))
            def _build_ky():
                lex_k, _ = get_mode_lexicon("kaoyan")
                items = sorted(lex_k.get("mode_only_clusters", {}).values(), key=lambda c: int(c["id"]))
                return render_kaoyan_page(items)
            self._send_text(_get_cached_page("/kaoyan", _build_ky), "text/html; charset=utf-8")
            return
        if path in ("/guides", "/guides/"):
            record_visit("/guides", self.headers.get("User-Agent", ""))
            self._send_text(_get_cached_page("/guides", render_guides_page), "text/html; charset=utf-8")
            return
        if path in ("/about", "/about/"):
            self._send_text(_get_cached_page("/about", render_about_page), "text/html; charset=utf-8")
            return
        if path in ("/privacy", "/privacy/"):
            self._send_text(_get_cached_page("/privacy", render_privacy_page), "text/html; charset=utf-8")
            return
        if path in ("/disclaimer", "/disclaimer/"):
            self._send_text(_get_cached_page("/disclaimer", render_disclaimer_page), "text/html; charset=utf-8")
            return
        if path in ("/contact", "/contact/"):
            self._send_text(_get_cached_page("/contact", render_contact_page), "text/html; charset=utf-8")
            return

        # Serve static files
        if path == "/" or path == "/index.html":
            rel = "index.html"
        elif path.startswith("/static/"):
            rel = path[len("/static/"):]
        else:
            rel = path.lstrip("/")

        safe_path = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if not safe_path.startswith(STATIC_DIR) or not os.path.isfile(safe_path):
            self.send_error(404, "Not Found")
            return

        ctype, _ = mimetypes.guess_type(safe_path)
        with open(safe_path, "rb") as f:
            data = f.read()
        if rel == "index.html":
            record_visit("/", self.headers.get("User-Agent", ""))
            cache_a = _load_json(_daily_cache_path("ielts_a"), None)
            ssr_arts = _select_batch_payload(cache_a, 1).get("articles", []) if cache_a else []
            html_str = (
                data.decode("utf-8")
                .replace("<!-- SEO_JSONLD -->", homepage_seo_jsonld())
                .replace("<!-- SSR_DAILY_DIGEST -->", build_ssr_daily_digest(ssr_arts))
                .replace("<!-- ADSENSE_HEAD -->", adsense_head_tag())
                .replace("<!-- GA4_HEAD -->", ga4_head_tag())
            )
            data = html_str.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", (ctype or "application/octet-stream") + ("; charset=utf-8" if (ctype or "").startswith("text/") or (ctype or "").endswith("javascript") else ""))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/analytics", "/analytics/"):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(max(0, length)).decode("utf-8", errors="ignore")
            form = parse_qs(raw)
            submitted = ((form.get("key") or [""])[0]).strip()
            secret = _get_analytics_secret()
            if not secret:
                self._send_text(render_analytics_login_page(configured=False), "text/html; charset=utf-8", status=403)
                return
            if submitted and hmac.compare_digest(submitted, secret):
                tok = _analytics_cookie_token(secret)
                self.send_response(302)
                self.send_header("Set-Cookie", f"yr_admin={tok}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax")
                self.send_header("Location", "/analytics")
                self.end_headers()
                return
            self._send_text(render_analytics_login_page(configured=True, error_msg="密码不正确，请核对 Render 中设置的 ANALYTICS_KEY"), "text/html; charset=utf-8", status=403)
            return

        try:
            body = self._read_json_body()
        except Exception:
            body = {}

        if path == "/api/refresh":
            try:
                qs_post = parse_qs(parsed.query)
                m = normalize_mode(body.get("mode") or (qs_post.get("mode") or ["ielts_a"])[0])
                try:
                    cur_batch = int(body.get("current_batch") or 1)
                except Exception:
                    cur_batch = 1
                res = refresh_daily_articles(force=True, mode=m, current_batch=cur_batch, reset_day=False)
                batch_data = _select_batch_payload(res["_cache"], res["_selected_batch"])
                try:
                    if attach_covers_to_articles(batch_data["articles"], allow_live_api=False):
                        with _LOCK:
                            _save_json(_daily_cache_path(m), res["_cache"])
                except Exception as e:
                    print(f"[covers:{m}] refresh local backfill warn: {e}")
                if needs_live_enrichment(batch_data["articles"]):
                    _trigger_bg_enrichment(m, batch_data.get("batch_num", 1))
                st = get_user_state()
                self._send_json({
                    "mode": m,
                    "mode_info": EXAM_MODES[m],
                    "all_modes": [EXAM_MODES[k] for k in VALID_MODES],
                    "beijing_date": batch_data["beijing_date"],
                    "beijing_now": beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
                    "refreshed_at": batch_data["refreshed_at"],
                    "next_refresh_iso": get_next_beijing_midnight_iso(),
                    "batch_num": batch_data.get("batch_num", 1),
                    "total_batches": batch_data.get("total_batches", 1),
                    "refresh_note": res.get("_note", ""),
                    "articles": batch_data["articles"],
                    "user_state": {
                        "read_articles": st.get("read_articles", {}),
                        "saved_vocab": st.get("saved_vocab", {}),
                        "daily_history": st.get("daily_history", {}),
                    },
                })
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if path == "/api/translate":
            text = body.get("text", "")
            zh = translate_en_to_zh(text)
            self._send_json({"zh": zh})
            return

        if path == "/api/tts-para":
            text = body.get("text", "")
            voice = body.get("voice", "uk_f")
            mp3 = synthesize_paragraph_audio(text, voice)
            if not mp3:
                self.send_error(503, "Paragraph audio temporarily unavailable")
                return
            try:
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(mp3)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(mp3)
            except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
                pass
            return

        if path == "/api/analyze-sentence":
            sent = body.get("sentence", "").strip()
            if not sent:
                self._send_json({"error": "empty sentence"}, status=400)
                return
            info = analyze_single_sentence(sent)
            info["zh"] = translate_en_to_zh(sent)
            self._send_json(info)
            return

        if path == "/api/adapt-difficulty":
            try:
                aid = str(body.get("id", ""))
                title = str(body.get("title", ""))
                paragraphs = body.get("paragraphs") or []
                level = str(body.get("level", "junior"))
                source = str(body.get("source", ""))
                if not paragraphs:
                    self._send_json({"error": "missing paragraphs"}, status=400)
                    return
                res = adapt_article_difficulty(aid, title, paragraphs, level, source)
                self._send_json(res)
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if path == "/api/article-quiz":
            try:
                aid = str(body.get("id", ""))
                title = str(body.get("title", ""))
                paragraphs = body.get("paragraphs") or []
                vocab = body.get("vocab") or []
                mode = str(body.get("mode", "ielts_a"))
                if not paragraphs:
                    self._send_json({"error": "missing paragraphs"}, status=400)
                    return
                res = get_or_generate_quiz(aid, title, paragraphs, vocab, mode)
                self._send_json(res)
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if path == "/api/progress/read":
            aid = body.get("id")
            if not aid:
                self._send_json({"error": "missing id"}, status=400)
                return
            st = get_user_state()
            today = beijing_today_str()
            already = aid in st["read_articles"]
            st["read_articles"][aid] = {
                "title": body.get("title", ""),
                "topic": body.get("topic", ""),
                "wpm": body.get("wpm", 0),
                "seconds": body.get("seconds", 0),
                "date": today,
            }
            if not already:
                st["daily_history"][today] = st["daily_history"].get(today, 0) + 1
            save_user_state(st)
            self._send_json({"ok": True, "read_articles": st["read_articles"], "daily_history": st["daily_history"]})
            return

        if path == "/api/vocab/save":
            word = (body.get("word") or "").strip().lower()
            if not word:
                self._send_json({"error": "missing word"}, status=400)
                return
            st = get_user_state()
            st["saved_vocab"][word] = {
                "word": body.get("word", word),
                "cn": body.get("cn", ""),
                "phonetic": body.get("phonetic", ""),
                "synonyms": body.get("synonyms", ""),
                "note": body.get("note", ""),
                "mastered": bool(body.get("mastered", False)),
                "added_at": beijing_now().strftime("%Y-%m-%d %H:%M"),
            }
            save_user_state(st)
            self._send_json({"ok": True, "saved_vocab": st["saved_vocab"]})
            return

        if path == "/api/vocab/delete":
            word = (body.get("word") or "").strip().lower()
            st = get_user_state()
            st["saved_vocab"].pop(word, None)
            save_user_state(st)
            self._send_json({"ok": True, "saved_vocab": st["saved_vocab"]})
            return

        if path == "/api/vocab/toggle-mastered":
            word = (body.get("word") or "").strip().lower()
            st = get_user_state()
            if word in st["saved_vocab"]:
                st["saved_vocab"][word]["mastered"] = not st["saved_vocab"][word].get("mastered", False)
                save_user_state(st)
            self._send_json({"ok": True, "saved_vocab": st["saved_vocab"]})
            return

        self.send_error(404, "Not Found")


def run_server(host="0.0.0.0", port=8765):
    # Preload IELTS lexicon on startup
    lex, _ = get_lexicon()
    print(f"Loaded IELTS Lexicon: {len(lex['clusters'])} clusters, {len(lex['word_index'])} forms.")

    # Start Beijing midnight auto-refresh daemon
    t = threading.Thread(target=_beijing_midnight_scheduler, daemon=True)
    t.start()

    server = ThreadingHTTPServer((host, port), IELTSHandler)
    print(f"IELTS Daily Reader running at http://{host}:{port}  (Beijing Time: {beijing_now().strftime('%Y-%m-%d %H:%M:%S')})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8765"))
    run_server(host=host, port=port)
