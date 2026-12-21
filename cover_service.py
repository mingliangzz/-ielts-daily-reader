# -*- coding: utf-8 -*-
"""
Editorial Magazine Cover Photo Engine for YasiReading (yasireading.com).

Multi-provider copyright-safe, zero-red, zero-repetition cover architecture:
  1. Curated Local Covers (/static/covers/<slug>.jpg):
     16 bespoke museum-grade Apple editorial covers for the Chinese Traditional Culture essays.
  2. Live Commercial-Safe Photography APIs (auto-selected in priority order):
     a) Unsplash Official API (env: UNSPLASH_ACCESS_KEY) — highest Apple editorial quality, RGB zero-red check
     b) Pixabay Official API  (env: PIXABAY_API_KEY)     — 4M+ commercial-free photos, 100 req/min
     c) Pexels Official API   (env: PEXELS_API_KEY)      — supported automatically if configured
     d) Openverse StockSnap CC0 API (ZERO API key required!) — free Creative Commons CC0 wide photos
  3. Verified Royalty-Free Pexels Editorial Pool (0ms fallback):
     50+ live-verified, landscape, non-red Pexels CDN photos across all 11 IELTS/CET/Kaoyan topics.
     Guarantees zero duplicate covers within any 10-article batch.
"""

import hashlib
import json
import os
import re
import threading
from urllib.parse import urlparse

import requests

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")
STATIC_COVERS_DIR = os.path.join(APP_DIR, "static", "covers")
HISTORY_PATH = os.path.join(DATA_DIR, "cover_history.json")
os.makedirs(DATA_DIR, exist_ok=True)

_COVER_LOCK = threading.RLock()
_HISTORY_MEM = None

# 16 bespoke local covers for the curated Chinese Traditional Culture articles
CURATED_CULTURE_SLUGS = {
    "solar-terms": "东方节气美学 · YasiReading",
    "porcelain": "景德镇青花瓷美学 · YasiReading",
    "tea-culture": "宋式青瓷茶道 · YasiReading",
    "gardens": "苏州古典园林 · YasiReading",
    "dunhuang": "敦煌莫高窟光影 · YasiReading",
    "calligraphy": "文房四宝水墨 · YasiReading",
    "embroidery": "馆藏丝绸刺绣 · Wikimedia Commons",
    "tcm": "东方本草典藏 · YasiReading",
    "spring-festival": "江南暖金灯火 · YasiReading",
    "opera": "昆曲水袖舞台 · YasiReading",
    "dujiangyan": "都江堰鱼嘴生态工程 · YasiReading",
    "characters": "青铜甲骨文明 · YasiReading",
    "bamboo": "东方翠竹晨光 · YasiReading",
    "folk-art": "非遗皮影光影 · YasiReading",
    "philosophy": "宋韵山水云海 · YasiReading",
    "guochao": "当代博物馆国潮美学 · YasiReading",
}

# Hand-crafted curiosity hooks & ultra-concise chip labels for all 16 Chinese Traditional Culture essays
CURATED_CULTURE_HOOKS = {
    "solar-terms": ("为什么两千年前的二十四节气，至今仍在指导现代生态生活？", "二十四节气"),
    "porcelain": ("为什么景德镇的钴蓝青花瓷历经千年依然改写着世界审美？", "景德镇青花瓷"),
    "tea-culture": ("一片东方树叶如何演化出风靡全球的慢生活与茶道哲学？", "中国茶道哲学"),
    "gardens": ("不用一颗铁钉、借景入窗：苏州古典园林藏着怎样的生态智慧？", "苏州古典园林"),
    "dunhuang": ("面对风沙侵蚀，数字扫描如何让敦煌莫高窟壁画跨越千年永生？", "数字敦煌壁画"),
    "calligraphy": ("在键盘与触屏时代，为什么练毛笔书法反而让现代人大脑更平静？", "中国书法笔墨"),
    "embroidery": ("一根丝线劈成六十四缕：年轻传承人如何把苏绣带向世界秀场？", "非遗苏绣技艺"),
    "tcm": ("从青蒿素诺奖到临床合作：中医药整体观如何与现代医学互补？", "中医药与科学"),
    "spring-festival": ("正式列入世界非遗：春节习俗为何能跨越国界连接全球共鸣？", "春节申遗习俗"),
    "opera": ("一桌二椅演尽千山万水：京剧与昆曲的写意美学为何迷倒年轻人？", "京剧昆曲美学"),
    "dujiangyan": ("2200 年前的都江堰，为何不筑大坝也能自动分洪排沙？", "都江堰无坝治水"),
    "characters": ("四大古文字为何唯独汉字延续三千年不断？从甲骨文读懂中华基因", "甲骨文与汉字"),
    "bamboo": ("生长极快又能固碳：东方翠竹为何成为替代塑料的未来绿色材料？", "竹子替代塑料"),
    "folk-art": ("电影发明前的古老动画：中国皮影戏与剪纸藏着怎样的民间魔力？", "皮影与剪纸艺术"),
    "philosophy": ("和而不同、顺势而为：两千年前的儒道智慧如何治愈现代焦虑？", "儒道东方哲思"),
    "guochao": ("博物馆盲盒与宋韵美学：Z世代如何用“国潮”重新讲述中国故事？", "博物馆与国潮"),
}

TOPIC_HOOK_FALLBACKS = {
    "tech": "前沿科技最新突破：一文看懂正在改变未来的关键技术趋势",
    "ecology": "地球气候与自然生态深度观察：揭秘鲜为人知的环境演变密码",
    "biology": "生命科学与自然界奇妙发现：颠覆直觉的生物演化新视角",
    "health": "前沿医学与大脑健康新研究：科学解析影响身心状态的关键机制",
    "history": "穿越时空的考古与文明解码：重新认识被历史尘封的惊人细节",
    "education": "思维、学习与认知科学洞察：看懂高效大脑背后的底层逻辑",
    "business": "全球商业与职场新风向：读懂经济变局与高效工作的核心规律",
    "urban": "现代城市、建筑与居住美学：探索更宜居未来空间的巧妙设计",
    "culture": "全球文化与艺术思潮精读：从深度外刊视角读懂当代审美演进",
    "agriculture": "未来农业、食物与生态循环：看人类如何更聪明地与自然共生",
    "cn_culture": "用英语讲好中国故事：深度精读东方传统文化与非遗当代新生",
}

# Verified landscape, zero-red, royalty-free Pexels CDN editorial photo pool (HTTP 200 & RGB checked)
VERIFIED_PEXELS_POOL = {
    "tech": [
        (1181675, "Christina Morillo"),
        (3861969, "ThisIsEngineering"),
        (373543, "Pixabay"),
        (1148820, "panumas nikhomkhai"),
        (325229, "Manuel Geissinger"),
    ],
    "ecology": [
        (417074, "James Wheeler"),
        (1001682, "Kellie Churchman"),
        (1287145, "Eberhard Grossgasteiger"),
        (2559941, "Roberto Nickson"),
        (3408744, "stein egil liland"),
    ],
    "biology": [
        (2280571, "Chokniti Khongchum"),
        (256262, "Pixabay"),
        (1072179, "Felix Mittermeier"),
        (807598, "Sohail Nachiti"),
    ],
    "health": [
        (356040, "Pixabay"),
        (1640777, "Ella Olsson"),
        (3825539, "RF._.studio"),
        (3938022, "Chokniti Khongchum"),
        (1051838, "Prasanth Inturi"),
    ],
    "history": [
        (2087391, "Nextvoyage"),
        (1603650, "Sudipta Mondal"),
        (262780, "Pixabay"),
        (2901209, "Aleksey Kuprikov"),
        (2166553, "Stijn Dijkstra"),
    ],
    "education": [
        (267885, "Pixabay"),
        (207692, "Pixabay"),
        (1370295, "Element5 Digital"),
        (256541, "Pixabay"),
    ],
    "business": [
        (3183150, "fauxels"),
        (3184291, "fauxels"),
        (1181406, "Christina Morillo"),
        (3182812, "fauxels"),
        (534216, "Pixabay"),
        (159888, "Pixabay"),
    ],
    "urban": [
        (374870, "Burst"),
        (466685, "Vlada Karpovich"),
        (1105766, "Tatiana Fet"),
        (325185, "Aleksandar Pasaric"),
        (302769, "Pixabay"),
        (1519088, "James Wheeler"),
    ],
    "culture": [
        (1839919, "Zaksheuskaya"),
        (164821, "Pixabay"),
        (102127, "Daian Gan"),
        (1266808, "Steve Johnson"),
    ],
    "agriculture": [
        (2132180, "Quang Nguyen Vinh"),
        (1595104, "Tom Fisk"),
        (440731, "Ákos Szabó"),
        (247599, "Pixabay"),
        (1112080, "Akil Mazumder"),
        (235725, "Pixabay"),
    ],
    "cn_culture": [
        (2846034, "Jianxiang Wu"),
        (1486577, "Zhang Kaiyv"),
        (2387873, "Sam Kolder"),
        (1440476, "Belle Co"),
    ],
}

# Topic-level clean photography query defaults (2-word & 1-word variants)
TOPIC_DEFAULT_QUERIES = {
    "tech": ["technology blue", "circuit science", "digital laboratory"],
    "ecology": ["glacier mountain", "misty forest", "blue ocean"],
    "biology": ["green leaf", "microscope science", "nature wildlife"],
    "health": ["medical laboratory", "morning wellness", "green tea"],
    "history": ["ancient temple", "stone architecture", "museum sculpture"],
    "education": ["university library", "books desk", "campus architecture"],
    "business": ["modern office", "city skyline", "workspace laptop"],
    "urban": ["city architecture", "urban bridge", "minimalist building"],
    "culture": ["art gallery", "concert violin", "ceramic pottery"],
    "agriculture": ["green farmland", "wheat sunrise", "botanical plants"],
    "cn_culture": ["asian mountain", "tea ceramic", "bamboo garden"],
}

# Visual concept dictionary: maps article title keywords -> vivid, photographic queries
VISUAL_KEYWORD_MAP = [
    (r"\b(space|mars|moon|star|galaxy|planet|nasa|telescope|astron|cosmos|orbit|asteroid|solar system)\b", "galaxy stars"),
    (r"\b(ocean|sea|marine|coral|whale|shark|reef|deep-sea|pacific|atlantic|arctic sea)\b", "ocean water"),
    (r"\b(glacier|ice|arctic|antarctica|permafrost|snow|polar)\b", "glacier snow"),
    (r"\b(climate|carbon|warming|emission|solar|wind turbine|renewable|clean energy|battery)\b", "wind turbine"),
    (r"\b(forest|tree|rainforest|amazon|wildfire|woodland|jungle|botanical)\b", "emerald forest"),
    (r"\b(bird|eagle|owl|penguin|migration|flock|wildlife|species|mammal|insect|bee|butterfly|dolphin|elephant)\b", "wildlife nature"),
    (r"\b(brain|neuro|memory|sleep|dream|mental|psychology|mind|cognition|alzheimer|dementia)\b", "blue abstract light"),
    (r"\b(dna|gene|genetic|cell|virus|bacteria|microbe|vaccine|medicine|hospital|clinical|drug|cancer)\b", "science laboratory"),
    (r"\b(ai|artificial intelligence|robot|algorithm|quantum|chip|semiconductor|computer|software|cyber|data)\b", "technology computer"),
    (r"\b(fossil|dinosaur|archaeolog|ancient|roman|egypt|greek|medieval|ruin|artifact|bronze|excavat)\b", "ancient ruins"),
    (r"\b(city|urban|skyscraper|housing|apartment|rent|mortgage|subway|rail|train|transport|bridge)\b", "city architecture"),
    (r"\b(work|career|office|remote|job|salary|interview|company|startup|economy|market|bank|inflation|finance)\b", "modern office"),
    (r"\b(school|university|college|student|teacher|campus|degree|exam|library|book|reading|literacy)\b", "library books"),
    (r"\b(travel|flight|airport|hotel|tourism|island|coast|mountain|journey|hiking|passport)\b", "coastal mountain"),
    (r"\b(farm|crop|soil|wheat|rice|harvest|food|diet|nutrition|coffee|tea|organic|seed)\b", "green agriculture"),
    (r"\b(art|museum|painting|music|opera|theater|cinema|film|design|fashion|ceramic|craft|pottery)\b", "art museum"),
    (r"\b(china|chinese|beijing|shanghai|hangzhou|suzhou|dunhuang|silk road|porcelain|bamboo|heritage|dynasty)\b", "mountain pavilion"),
]


def get_unsplash_access_key() -> str:
    return (os.environ.get("UNSPLASH_ACCESS_KEY") or "").strip()


def get_pixabay_api_key() -> str:
    return (os.environ.get("PIXABAY_API_KEY") or "").strip()


def get_pexels_api_key() -> str:
    return (os.environ.get("PEXELS_API_KEY") or "").strip()


def has_live_photo_api() -> bool:
    """True when the user has configured Unsplash, Pixabay, or Pexels API key in Render Environment."""
    return bool(get_unsplash_access_key() or get_pixabay_api_key() or get_pexels_api_key())


def _pexels_url(pid: int, width: int = 1080) -> str:
    return f"https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg?auto=compress&cs=tinysrgb&w={width}"


def _is_too_red(hex_color: str) -> bool:
    """Reject garish crimson/scarlet-dominant photos to uphold YasiReading's zero-red aesthetic."""
    if not hex_color or not isinstance(hex_color, str):
        return False
    h = hex_color.strip().lstrip("#")
    if len(h) != 6:
        return False
    try:
        r = int(h[0:2], 16)
        g = int(h[2:4], 16)
        b = int(h[4:6], 16)
    except ValueError:
        return False
    return r >= 150 and r > g * 1.42 and r > b * 1.42


def _load_history() -> dict:
    global _HISTORY_MEM
    with _COVER_LOCK:
        if _HISTORY_MEM is None:
            if os.path.exists(HISTORY_PATH):
                try:
                    with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                        _HISTORY_MEM = json.load(f)
                except Exception:
                    _HISTORY_MEM = {"used_ids": [], "title_cache": {}}
            else:
                _HISTORY_MEM = {"used_ids": [], "title_cache": {}}
        return _HISTORY_MEM


def _save_history():
    with _COVER_LOCK:
        if _HISTORY_MEM is None:
            return
        _HISTORY_MEM["used_ids"] = _HISTORY_MEM.get("used_ids", [])[-500:]
        tc = _HISTORY_MEM.get("title_cache", {})
        if len(tc) > 240:
            keys = list(tc.keys())[-200:]
            _HISTORY_MEM["title_cache"] = {k: tc[k] for k in keys}
        tmp = HISTORY_PATH + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_HISTORY_MEM, f, ensure_ascii=False)
            os.replace(tmp, HISTORY_PATH)
        except Exception:
            pass


def extract_visual_query(title: str, topic_id: str = "tech") -> str:
    """Turn an academic English headline into a clean, photographic search query."""
    tl = (title or "").lower()
    for pattern, query in VISUAL_KEYWORD_MAP:
        if re.search(pattern, tl):
            return query
    defaults = TOPIC_DEFAULT_QUERIES.get(topic_id, TOPIC_DEFAULT_QUERIES["tech"])
    idx = int(hashlib.md5(tl.encode("utf-8")).hexdigest()[:6], 16) % len(defaults)
    return defaults[idx]


def _search_unsplash_live(query: str, exclude_ids: set) -> dict:
    """Query Unsplash official API for Apple-grade landscape non-red editorial photography."""
    key = get_unsplash_access_key()
    if not key:
        return None
    try:
        r = requests.get(
            "https://api.unsplash.com/search/photos",
            headers={"Authorization": f"Client-ID {key}", "Accept-Version": "v1", "User-Agent": "YasiReading/2.0"},
            params={
                "query": query,
                "orientation": "landscape",
                "content_filter": "high",
                "per_page": 18,
            },
            timeout=6.5,
        )
        if not r.ok:
            return None
        photos = r.json().get("results") or []
    except Exception:
        return None

    for pass_fresh in (True, False):
        for p in photos:
            raw_id = str(p.get("id") or "")
            uid = f"un:{raw_id}"
            if not raw_id:
                continue
            if pass_fresh and uid in exclude_ids:
                continue
            if _is_too_red(p.get("color", "")):
                continue
            urls = p.get("urls") or {}
            raw_url = urls.get("raw") or urls.get("regular") or ""
            if not raw_url:
                continue
            if "images.unsplash.com" in raw_url and "w=" not in raw_url:
                sep = "&" if "?" in raw_url else "?"
                cover_url = f"{raw_url}{sep}auto=format&fit=crop&w=1080&q=80"
            else:
                cover_url = urls.get("regular") or raw_url
            user = p.get("user") or {}
            author = (user.get("name") or "Unsplash").strip()
            credit_url = (user.get("links") or {}).get("html") or "https://unsplash.com"
            if credit_url and "utm_source=" not in credit_url:
                sep = "&" if "?" in credit_url else "?"
                credit_url = f"{credit_url}{sep}utm_source=yasireading&utm_medium=referral"
            return {
                "cover_url": cover_url,
                "cover_credit": f"Photo · {author} / Unsplash",
                "cover_credit_url": credit_url,
                "cover_source": "unsplash_live",
                "cover_uid": uid,
            }
    return None


def _search_pixabay_live(query: str, exclude_ids: set) -> dict:
    """Query Pixabay official API (4M+ commercial-free photos, 100 req/min)."""
    key = get_pixabay_api_key()
    if not key:
        return None
    try:
        r = requests.get(
            "https://pixabay.com/api/",
            params={
                "key": key,
                "q": query,
                "image_type": "photo",
                "orientation": "horizontal",
                "safesearch": "true",
                "editors_choice": "false",
                "per_page": 20,
            },
            headers={"User-Agent": "YasiReading/2.0"},
            timeout=6.5,
        )
        if not r.ok:
            return None
        hits = r.json().get("hits") or []
    except Exception:
        return None

    for pass_fresh in (True, False):
        for h in hits:
            pid = h.get("id")
            if not pid:
                continue
            uid = f"pb:{pid}"
            if pass_fresh and uid in exclude_ids:
                continue
            tags_low = (h.get("tags") or "").lower()
            if any(w in tags_low for w in ("red rose", "blood", "crimson", "scarlet", "red heart")):
                continue
            url = h.get("webformatURL") or h.get("largeImageURL") or ""
            if not url:
                continue
            author = (h.get("user") or "Pixabay").strip()
            return {
                "cover_url": url,
                "cover_credit": f"Photo · {author} / Pixabay",
                "cover_credit_url": h.get("pageURL") or "https://pixabay.com",
                "cover_source": "pixabay_live",
                "cover_uid": uid,
            }
    return None


def _search_pexels_live(query: str, exclude_ids: set) -> dict:
    """Query Pexels official API for a non-red, landscape, previously unused cover photo."""
    api_key = get_pexels_api_key()
    if not api_key:
        return None
    try:
        r = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": api_key, "User-Agent": "YasiReading/2.0"},
            params={
                "query": query,
                "orientation": "landscape",
                "per_page": 18,
                "size": "medium",
            },
            timeout=6.5,
        )
        if not r.ok:
            return None
        photos = r.json().get("photos") or []
    except Exception:
        return None

    for pass_fresh in (True, False):
        for p in photos:
            pid = int(p.get("id") or 0)
            uid = f"px:{pid}"
            if not pid:
                continue
            if pass_fresh and (uid in exclude_ids or pid in exclude_ids):
                continue
            w = int(p.get("width") or 0)
            h = int(p.get("height") or 1)
            if pass_fresh and w < h * 1.15:
                continue
            if _is_too_red(p.get("avg_color", "")):
                continue
            src = p.get("src") or {}
            url = src.get("landscape") or src.get("large") or _pexels_url(pid, 1080)
            photographer = (p.get("photographer") or "Pexels").strip()
            return {
                "cover_url": url,
                "cover_credit": f"Photo · {photographer} / Pexels",
                "cover_credit_url": p.get("url") or "https://www.pexels.com",
                "cover_source": "pexels_live",
                "cover_uid": uid,
            }
    return None


def _search_openverse_cc0(query: str, exclude_ids: set) -> dict:
    """
    Zero-API-key live commercial-safe CC0 photography via WordPress Openverse (StockSnap source).
    Works out of the box without any account or API key!
    """
    q_short = (query or "").split()[0] if query else "nature"
    try:
        r = requests.get(
            "https://api.openverse.org/v1/images/",
            headers={"User-Agent": "YasiReading/2.0 (https://yasireading.com)"},
            params={
                "q": q_short,
                "license_type": "commercial",
                "aspect_ratio": "wide",
                "category": "photograph",
                "source": "stocksnap",
                "page_size": 14,
            },
            timeout=5.5,
        )
        if not r.ok:
            return None
        results = r.json().get("results") or []
    except Exception:
        return None

    for item in results:
        oid = str(item.get("id") or "")
        uid = f"ov:{oid}"
        if not oid or uid in exclude_ids:
            continue
        url = item.get("url") or item.get("thumbnail") or ""
        if not url or not url.startswith("https://"):
            continue
        title_low = (item.get("title") or "").lower()
        if any(w in title_low for w in ("red", "crimson", "blood", "rose", "scarlet")):
            continue
        creator = (item.get("creator") or "StockSnap").strip()
        return {
            "cover_url": url,
            "cover_credit": f"Photo · {creator} / Openverse CC0",
            "cover_credit_url": item.get("foreign_landing_url") or "https://openverse.org",
            "cover_source": "openverse_cc0",
            "cover_uid": uid,
        }
    return None


def _pick_from_verified_pool(title: str, topic_id: str, batch_used_urls: set) -> dict:
    """Pick a verified, non-red, landscape Pexels photo with zero duplication within a batch."""
    pool = list(VERIFIED_PEXELS_POOL.get(topic_id) or VERIFIED_PEXELS_POOL["tech"])
    seed = int(hashlib.md5((title or topic_id).encode("utf-8")).hexdigest()[:8], 16)
    n = len(pool)
    for offset in range(n):
        pid, author = pool[(seed + offset) % n]
        u = _pexels_url(pid, 1080)
        if u not in batch_used_urls:
            return {
                "cover_url": u,
                "cover_credit": f"Photo · {author} / Pexels",
                "cover_credit_url": f"https://www.pexels.com/photo/{pid}/",
                "cover_source": "pexels_pool",
            }

    for fallback_topic, fpool in VERIFIED_PEXELS_POOL.items():
        if fallback_topic == topic_id:
            continue
        for pid, author in fpool:
            u = _pexels_url(pid, 1080)
            if u not in batch_used_urls:
                return {
                    "cover_url": u,
                    "cover_credit": f"Photo · {author} / Pexels",
                    "cover_credit_url": f"https://www.pexels.com/photo/{pid}/",
                    "cover_source": "pexels_pool",
                }

    pid, author = pool[0]
    return {
        "cover_url": _pexels_url(pid, 1080),
        "cover_credit": f"Photo · {author} / Pexels",
        "cover_credit_url": f"https://www.pexels.com/photo/{pid}/",
        "cover_source": "pexels_pool",
    }


def get_curated_cover_for_slug(slug: str) -> dict:
    """Return local bespoke cover metadata for one of the 16 curated Chinese culture slugs."""
    s = (slug or "").strip().lower()
    if s in CURATED_CULTURE_SLUGS:
        fpath = os.path.join(STATIC_COVERS_DIR, f"{s}.jpg")
        if os.path.isfile(fpath):
            return {
                "cover_url": f"/static/covers/{s}.jpg",
                "cover_credit": CURATED_CULTURE_SLUGS[s],
                "cover_credit_url": "",
                "cover_source": "curated",
            }
    return None


def _extract_curated_slug(url: str) -> str:
    """Match both current `/article/<slug>` and legacy `/cet#<slug>` curated URLs."""
    u = (url or "").strip()
    if "yasireading.com/article/" in u:
        return urlparse(u).path.rstrip("/").rsplit("/", 1)[-1].lower()
    if "yasireading.com/cet#" in u:
        return urlparse(u).fragment.strip().lower()
    return ""


def resolve_cover_for_article(article: dict, batch_used_urls: set = None, allow_live_api: bool = True) -> dict:
    """Resolve the best copyright-safe, non-red editorial cover for a single article dict."""
    batch_used_urls = batch_used_urls if batch_used_urls is not None else set()
    url = article.get("url") or ""
    title = article.get("title") or ""
    topic_id = (article.get("topic") or {}).get("id") or "tech"

    # Tier 1: Bespoke local cover for the 16 curated Chinese Traditional Culture essays
    slug = _extract_curated_slug(url)
    if slug:
        curated = get_curated_cover_for_slug(slug)
        if curated:
            batch_used_urls.add(curated["cover_url"])
            return curated

    # Reuse cached cover for this exact article URL/title if already resolved earlier
    hkey = hashlib.md5(f"{url}|{title}".encode("utf-8")).hexdigest()[:14]
    hist = _load_history()
    cached = hist.get("title_cache", {}).get(hkey)
    if cached and cached.get("cover_url") and cached["cover_url"] not in batch_used_urls:
        if not (allow_live_api and has_live_photo_api() and cached.get("cover_source") == "pexels_pool"):
            batch_used_urls.add(cached["cover_url"])
            return dict(cached)

    # Tier 2: Live multi-provider search (Unsplash -> Pixabay -> Pexels -> zero-key Openverse CC0)
    if allow_live_api:
        query = extract_visual_query(title, topic_id)
        exclude_ids = set(hist.get("used_ids", []))
        live = None
        if get_unsplash_access_key():
            live = _search_unsplash_live(query, exclude_ids)
        if not live and get_pixabay_api_key():
            live = _search_pixabay_live(query, exclude_ids)
        if not live and get_pexels_api_key():
            live = _search_pexels_live(query, exclude_ids)
        if not live and not has_live_photo_api():
            # Zero-key live CC0 fallback during fresh article fetches!
            live = _search_openverse_cc0(query, exclude_ids)

        if live and live["cover_url"] not in batch_used_urls:
            uid = live.pop("cover_uid", "")
            with _COVER_LOCK:
                if uid:
                    hist.setdefault("used_ids", []).append(uid)
                hist.setdefault("title_cache", {})[hkey] = live
            batch_used_urls.add(live["cover_url"])
            return live

    # Tier 3: Curated verified royalty-free Pexels editorial pool (0ms, zero duplicates in batch)
    picked = _pick_from_verified_pool(title, topic_id, batch_used_urls)
    batch_used_urls.add(picked["cover_url"])
    return picked


def _translate_title_to_cn_hook(title: str, topic_id: str = "tech") -> str:
    """Fast, cached Chinese editorial summary hook for live English headlines (graceful offline fallback)."""
    clean = " ".join((title or "").strip().split())
    if not clean:
        return TOPIC_HOOK_FALLBACKS.get(topic_id, TOPIC_HOOK_FALLBACKS["tech"])
    hkey = hashlib.md5(clean.encode("utf-8")).hexdigest()[:12]
    hist = _load_history()
    cached = (hist.get("hook_cache") or {}).get(hkey)
    if cached:
        return cached

    zh = ""
    try:
        r = requests.get(
            "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": "en", "tl": "zh-CN", "dt": "t", "q": clean[:180]},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=2.8,
        )
        if r.ok:
            data = r.json()
            if isinstance(data, list) and data and isinstance(data[0], list):
                zh = "".join(seg[0] for seg in data[0] if isinstance(seg, list) and seg and seg[0]).strip()
    except Exception:
        zh = ""

    if zh and len(zh) >= 6:
        # Clean extra quotes/spaces and keep crisp magazine length
        zh = re.sub(r"\s+", " ", zh).strip(" \"'“”")
        if len(zh) > 42:
            zh = zh[:40].rstrip("，,、：:") + "…"
        with _COVER_LOCK:
            hc = hist.setdefault("hook_cache", {})
            if len(hc) > 350:
                keys = list(hc.keys())[-260:]
                hist["hook_cache"] = {k: hc[k] for k in keys}
            hist["hook_cache"][hkey] = zh
        return zh
    return TOPIC_HOOK_FALLBACKS.get(topic_id, TOPIC_HOOK_FALLBACKS["tech"])


def _compute_mood_tags(article: dict) -> list:
    """Derive human-friendly curiosity & reading-duration tags for Discovery Hall filtering."""
    tags = []
    wc = int(article.get("word_count") or 600)
    tmins = int(article.get("target_minutes") or 4)
    tid = (article.get("topic") or {}).get("id") or "tech"
    tl = (article.get("title") or "").lower()

    if wc <= 620 or tmins <= 3:
        tags.append("3分钟快读")
    if tid == "cn_culture" or "yasireading.com/article/" in (article.get("url") or ""):
        tags.append("东方文化")
    if tid == "tech" or any(k in tl for k in ("ai", "quantum", "chip", "robot", "space", "mars", "nasa", "algorithm")):
        tags.append("前沿科技")
    if any(k in tl for k in ("why", "how", "secret", "myth", "hidden", "surpris", "brain", "ancient", "without", "mystery", "discover", "new study")) or tid in ("biology", "ecology", "health", "history"):
        tags.append("颠覆认知")
    if tid in ("business", "urban", "education"):
        tags.append("职场与思维")
    if not tags:
        tags.append("精选外刊")
    return tags[:3]


def _make_short_cn_label(cn_hook: str, topic_name: str = "") -> str:
    """Create a 5-9 char chip label for the slim top '今日导读' strip."""
    s = re.sub(r"[？?！!。：:，,、\"“”]", " ", cn_hook or "").strip()
    parts = [p.strip() for p in s.split() if len(p.strip()) >= 3]
    if parts:
        # Prefer first concise clause without question filler
        cand = re.sub(r"^(为什么|为何|如何|怎样|面对)", "", parts[0]).strip()
        if len(cand) >= 4:
            return cand[:9]
    if s:
        return s.replace(" ", "")[:9]
    return (topic_name or "精选外刊").split("、")[0][:8]


def attach_covers_to_articles(articles: list, allow_live_api: bool = True) -> bool:
    """
    Ensure every article in `articles` has:
      - a unique, topic-matched cover_url & cover_credit
      - a Chinese curiosity hook (`cn_hook`), compact chip label (`short_cn_label`), and `mood_tags`
    Returns True if any article was updated (so caller can persist updated cache).
    """
    if not articles:
        return False
    changed = False
    batch_used = set()
    has_key = bool(allow_live_api and has_live_photo_api())

    for a in articles:
        existing_url = a.get("cover_url") or ""
        existing_src = a.get("cover_source") or ""
        slug = _extract_curated_slug(a.get("url") or "")
        is_curated_slug = bool(slug)
        needs_resolve = (
            not existing_url
            or existing_url in batch_used
            or (is_curated_slug and not existing_url.startswith("/static/covers/"))
            or (has_key and existing_src in ("pexels_pool", "openverse_cc0"))
        )
        if not needs_resolve:
            batch_used.add(existing_url)
        else:
            cov = resolve_cover_for_article(a, batch_used_urls=batch_used, allow_live_api=allow_live_api)
            a["cover_url"] = cov["cover_url"]
            a["cover_credit"] = cov.get("cover_credit", "")
            a["cover_credit_url"] = cov.get("cover_credit_url", "")
            a["cover_source"] = cov.get("cover_source", "pexels_pool")
            changed = True

        # Attach Chinese curiosity hook + compact chip label + mood tags for Discovery Hall
        if not a.get("cn_hook") or not a.get("short_cn_label") or not a.get("mood_tags"):
            if slug and slug in CURATED_CULTURE_HOOKS:
                hook, short_lbl = CURATED_CULTURE_HOOKS[slug]
            else:
                tid = (a.get("topic") or {}).get("id") or "tech"
                tname = (a.get("topic") or {}).get("name") or ""
                hook = a.get("cn_hook") or _translate_title_to_cn_hook(a.get("title", ""), tid)
                short_lbl = _make_short_cn_label(hook, tname)
            a["cn_hook"] = hook
            a["short_cn_label"] = short_lbl
            a["mood_tags"] = _compute_mood_tags(a)
            changed = True

    if changed:
        _save_history()
    return changed
