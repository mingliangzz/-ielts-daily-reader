# -*- coding: utf-8 -*-
"""
IELTS Daily Reading Web Server (Beijing Time UTC+8 Auto-Refresh + Live Internet Articles).
Zero external web framework required (uses Python stdlib ThreadingHTTPServer).
"""

import concurrent.futures
import hashlib
import json
import mimetypes
import os
import threading
import time
from datetime import datetime, timedelta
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
)
from text_simplifier import adapt_article_difficulty
from site_pages import (
    adsense_head_tag,
    render_about_page,
    render_ads_txt,
    render_contact_page,
    render_disclaimer_page,
    render_guides_page,
    render_privacy_page,
    render_robots_txt,
    render_sitemap_xml,
    render_synonyms_page,
)

STATIC_DIR = os.path.join(APP_DIR, "static")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

DAILY_CACHE_PATH = os.path.join(DATA_DIR, "daily_cache.json")
USER_STATE_PATH = os.path.join(DATA_DIR, "user_state.json")
DICT_CACHE_PATH = os.path.join(DATA_DIR, "dict_cache.json")
TRANS_CACHE_PATH = os.path.join(DATA_DIR, "trans_cache.json")

_LOCK = threading.RLock()
_REFRESHING = False
_TTS_CACHE = {}  # (word_lower, accent) -> bytes (LRU capped at 400)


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


def get_daily_fast() -> tuple:
    """
    Stale-While-Revalidate: return cached articles immediately (<50ms) so the page NEVER stalls.
    If the cache is from a previous Beijing day, trigger a background refresh thread automatically!
    """
    today = beijing_today_str()
    with _LOCK:
        cache = _load_json(DAILY_CACHE_PATH, None)
        already_refreshing = _REFRESHING

    if cache and len(cache.get("articles", [])) >= 6:
        if cache.get("beijing_date") != today and not already_refreshing:
            threading.Thread(target=refresh_daily_articles, kwargs={"force": True}, daemon=True).start()
            return cache, True
        return cache, already_refreshing

    # Only block if no cache exists at all (brand-new install)
    fresh = refresh_daily_articles(force=True)
    return fresh, False


def refresh_daily_articles(force: bool = False) -> dict:
    """Fetch 10 fresh curated IELTS articles and update daily_cache.json."""
    global _REFRESHING
    today = beijing_today_str()

    with _LOCK:
        cache = _load_json(DAILY_CACHE_PATH, None)
        if not force and cache and cache.get("beijing_date") == today and len(cache.get("articles", [])) >= 6:
            return cache
        if _REFRESHING:
            # Wait briefly if another thread is already refreshing
            pass
        _REFRESHING = True

    try:
        st = get_user_state()
        seen_urls = set(st.get("seen_urls", []))
        if force and cache:
            for a in cache.get("articles", []):
                if a.get("url"):
                    seen_urls.add(a["url"])

        articles = fetch_curated_articles(target_count=10, exclude_urls=seen_urls)
        if not articles:
            print("[refresh_daily_articles] Warning: fetch_curated_articles returned 0 articles; using cached fallback if available.")
            # Fallback to existing cache if network hiccupped
            if cache and cache.get("articles"):
                return cache
            raise RuntimeError("Failed to fetch live articles from internet feeds.")

        batch_num = 1
        if cache and cache.get("beijing_date") == today:
            batch_num = cache.get("batch_num", 1) + 1

        new_cache = {
            "beijing_date": today,
            "refreshed_at": beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
            "batch_num": batch_num,
            "articles": articles,
        }
        with _LOCK:
            _save_json(DAILY_CACHE_PATH, new_cache)
            # Update seen URLs rolling window (keep latest 120 so after many refreshes older feeds can cycle)
            updated_seen = list(seen_urls)
            for a in articles:
                u = a.get("url")
                if u and u not in seen_urls:
                    updated_seen.append(u)
            st["seen_urls"] = updated_seen[-120:]
            save_user_state(st)
        return new_cache
    finally:
        with _LOCK:
            _REFRESHING = False


def lookup_word(word: str) -> dict:
    """Lookup any English word: IELTS lexicon + Youdao Chinese + Free Dictionary API phonetic/audio."""
    w_clean = word.strip().strip(".,;:!?\"'()[]—–-").lower()
    if not w_clean:
        return {"word": word, "error": "empty"}

    lex, _ = get_lexicon()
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
    """Daemon thread that auto-refreshes daily articles right after 00:00 Beijing Time (UTC+8)."""
    while True:
        time.sleep(60)
        try:
            today = beijing_today_str()
            cache = _load_json(DAILY_CACHE_PATH, None)
            if not cache or cache.get("beijing_date") != today:
                print(f"[Auto-Refresh] New Beijing day detected ({today}), fetching 10 fresh IELTS articles...")
                refresh_daily_articles(force=True)
                print(f"[Auto-Refresh] Completed for {today}!")
        except Exception as e:
            print(f"[Auto-Refresh] Error: {e}")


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
                cache, is_refreshing = get_daily_fast()
                st = get_user_state()
                self._send_json({
                    "beijing_date": cache["beijing_date"],
                    "beijing_now": beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
                    "refreshed_at": cache["refreshed_at"],
                    "next_refresh_iso": get_next_beijing_midnight_iso(),
                    "batch_num": cache.get("batch_num", 1),
                    "refreshing": is_refreshing,
                    "topics": IELTS_TOPICS,
                    "articles": cache["articles"],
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
            lex, _ = get_lexicon()
            self._send_json({"clusters": lex["clusters"]})
            return

        if path == "/api/lookup":
            w = (qs.get("word") or [""])[0]
            self._send_json(lookup_word(w))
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
            self._send_json({"status": "ok", "beijing_now": beijing_now().strftime("%Y-%m-%d %H:%M:%S")})
            return

        if path == "/favicon.ico":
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
        if path in ("/synonyms", "/synonyms/"):
            lex, _ = get_lexicon()
            self._send_text(render_synonyms_page(lex), "text/html; charset=utf-8")
            return
        if path in ("/guides", "/guides/"):
            self._send_text(render_guides_page(), "text/html; charset=utf-8")
            return
        if path in ("/about", "/about/"):
            self._send_text(render_about_page(), "text/html; charset=utf-8")
            return
        if path in ("/privacy", "/privacy/"):
            self._send_text(render_privacy_page(), "text/html; charset=utf-8")
            return
        if path in ("/disclaimer", "/disclaimer/"):
            self._send_text(render_disclaimer_page(), "text/html; charset=utf-8")
            return
        if path in ("/contact", "/contact/"):
            self._send_text(render_contact_page(), "text/html; charset=utf-8")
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
            html_str = data.decode("utf-8").replace("<!-- ADSENSE_HEAD -->", adsense_head_tag())
            data = html_str.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", (ctype or "application/octet-stream") + ("; charset=utf-8" if (ctype or "").startswith("text/") or (ctype or "").endswith("javascript") else ""))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception:
            body = {}

        if path == "/api/refresh":
            try:
                cache = refresh_daily_articles(force=True)
                st = get_user_state()
                self._send_json({
                    "beijing_date": cache["beijing_date"],
                    "beijing_now": beijing_now().strftime("%Y-%m-%d %H:%M:%S"),
                    "refreshed_at": cache["refreshed_at"],
                    "next_refresh_iso": get_next_beijing_midnight_iso(),
                    "batch_num": cache.get("batch_num", 1),
                    "articles": cache["articles"],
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
