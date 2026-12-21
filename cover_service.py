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
import time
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

# Hand-crafted (curiosity_hook, short_chip_label, reading_question) for all 16 Chinese Traditional Culture essays
CURATED_CULTURE_HOOKS = {
    "solar-terms": (
        "两千年前的二十四节气，为何至今仍在影响现代生活？",
        "二十四节气",
        "古人如何仅靠观测太阳与物候，就定出精准沿用两千年的二十四节气？",
    ),
    "porcelain": (
        "景德镇的钴蓝青花瓷，凭什么历经千年改写世界审美？",
        "景德镇青花瓷",
        "景德镇匠人如何靠高岭土与 1300℃ 窑火，让“china”成为瓷器的代名词？",
    ),
    "tea-culture": (
        "一片东方树叶，如何演化出风靡全球的慢生活与茶道？",
        "中国茶道哲学",
        "从炒青控温到“叩指谢茶”，中国茶道究竟藏着怎样的待客与身心哲学？",
    ),
    "gardens": (
        "不用一颗铁钉、借景入窗：苏州园林藏着什么建筑魔法？",
        "苏州古典园林",
        "苏州园林怎样用“借景”和无钉榫卯，在闹市小院里造出抗震又降温的山水？",
    ),
    "dunhuang": (
        "面对千年风沙侵蚀，数字扫描如何让敦煌壁画获得永生？",
        "数字敦煌壁画",
        "游客呼出的二氧化碳都在威胁壁画，“数字敦煌”如何平衡开放与永久保护？",
    ),
    "calligraphy": (
        "键盘与触屏时代，为什么练毛笔书法反而让大脑更平静？",
        "中国书法笔墨",
        "现代神经科学发现了什么证据，能解释为什么一笔一画写毛笔字能治愈焦虑？",
    ),
    "embroidery": (
        "一根丝线劈成六十四缕：年轻传承人如何把苏绣送上国际秀场？",
        "非遗苏绣技艺",
        "一度面临失传的手工刺绣，是如何通过乡村合作社重新打入巴黎时装周的？",
    ),
    "tcm": (
        "从青蒿素诺奖到临床合作：中医药整体观如何对话现代医学？",
        "中医药与科学",
        "屠呦呦从哪本四世纪古籍中获得灵感，又是如何用现代科学验证中草药价值的？",
    ),
    "spring-festival": (
        "正式列入世界非遗：春节习俗为何能跨越国界引发全球共鸣？",
        "春节申遗习俗",
        "从年夜饭的谐音寓意到年轻人穿马面裙逛庙会，春节习俗正在发生哪些新变化？",
    ),
    "opera": (
        "一桌二椅演尽千山万水：京剧与昆曲为何重新迷倒年轻人？",
        "京剧昆曲美学",
        "几乎空无一物的舞台上，戏曲演员如何仅凭一根马鞭与水袖让观众脑补出千山万水？",
    ),
    "dujiangyan": (
        "2200 年前的都江堰，为何不筑大坝也能自动分洪排沙？",
        "都江堰无坝治水",
        "李冰父子设计的“鱼嘴”为何能在旱季引水、汛期自动冲走八成泥沙？",
    ),
    "characters": (
        "四大古文字为何唯独汉字延续三千年不断？从甲骨文找答案",
        "甲骨文与汉字",
        "口音千差万别的南北地区，当年为何能靠同一套汉字保持三千年文化凝聚力？",
    ),
    "bamboo": (
        "生长极快又能固碳：竹子为何成为替代塑料的超级绿色材料？",
        "竹子替代塑料",
        "本质上是“巨型草本”的竹子，为何比普通木材更能固碳并做成风机叶片？",
    ),
    "folk-art": (
        "电影发明前的古老动画：中国皮影戏与剪纸藏着什么魔力？",
        "皮影与剪纸艺术",
        "一张驴皮如何经过数十把刻刀变成十一个关节灵活舞动的“古代电影主角”？",
    ),
    "philosophy": (
        "和而不同、顺势而为：儒道两家智慧如何回应现代职场焦虑？",
        "儒道东方哲思",
        "道家常被误解为“躺平”的“无为”，在现代心理学与管理学眼里究竟意味着什么？",
    ),
    "guochao": (
        "博物馆盲盒与宋韵美学：Z世代为何把“国潮”玩成了日常？",
        "博物馆与国潮",
        "现在的年轻消费者早已不买“贴标签式复古”的账，真正打动他们的国潮凭什么出圈？",
    ),
}

# Detect & automatically purge legacy generic marketing-style cliché strings from older caches
_CLICHE_HOOK_RE = re.compile(
    r"(深度观察|揭秘鲜为人知|一文看懂|最新突破|演变密码|新风向|底层逻辑|奇妙发现|"
    r"科学解析影响|惊人细节|当代审美演进|全球文化与艺术思潮|未来农业、食物与生态循环|"
    r"用英语讲好中国故事：深度精读|居住美学|探索更宜居|巧妙设计|文明解码|尘封的惊人|"
    r"关键技术趋势|深度透视|全景解读|全球商业与社会|未来生活与)"
)


def get_gemini_api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()


def has_llm_hook_api() -> bool:
    return bool(
        get_gemini_api_key()
        or (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
        or (os.environ.get("OPENAI_API_KEY") or "").strip()
    )


_LAST_GEMINI_STATUS = {"ok": None, "endpoint": "", "model": "", "detail": "not_called_yet", "ts": 0}


def get_hook_diagnostics() -> dict:
    """Safe diagnostics (never exposes full API keys) for /api/health?diag=1."""
    gk = get_gemini_api_key()
    return {
        "gemini_key_set": bool(gk),
        "gemini_key_prefix": (gk[:3] + "...") if len(gk) >= 3 else "",
        "unsplash_key_set": bool(get_unsplash_access_key()),
        "last_gemini": dict(_LAST_GEMINI_STATUS),
    }


def needs_live_enrichment(articles: list) -> bool:
    """True when any article still needs live Gemini hooks/questions or live photo upgrade."""
    if not articles:
        return False
    want_llm = has_llm_hook_api()
    want_photo = has_live_photo_api()
    for a in articles:
        slug = _extract_curated_slug(a.get("url") or "")
        if not slug:
            hsrc = a.get("hook_source") or ""
            hook = (a.get("cn_hook") or "").strip()
            if not hook or _is_cliche_hook(hook):
                return True
            if want_llm and hsrc not in ("gemini_llm", "llm"):
                return True
            if want_photo and (a.get("cover_source") or "") in ("pexels_pool", "openverse_cc0", ""):
                return True
    return False


def _is_cliche_hook(text: str) -> bool:
    return bool(text and _CLICHE_HOOK_RE.search(text))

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


def _extract_lead_snippet(article: dict) -> str:
    """Extract first 2-3 clean sentences from an article to give the LLM concrete context & quote material."""
    paras = article.get("paragraphs") or []
    chunks = []
    for p in paras[:3]:
        raw = p.get("raw", "") if isinstance(p, dict) else str(p)
        if raw and raw.strip():
            chunks.append(" ".join(raw.strip().split()))
        if sum(len(c) for c in chunks) >= 480:
            break
    first = " ".join(chunks) if chunks else (article.get("excerpt_summary") or "")
    return first[:480]


def _pick_local_golden_quote(article: dict) -> dict:
    """Pick a crisp, publication-worthy English sentence from the article when LLM quote isn't cached yet."""
    cs = article.get("complex_sentences") or []
    for item in cs:
        s = (item.get("sentence") or "").strip() if isinstance(item, dict) else ""
        wc = len(s.split())
        if 14 <= wc <= 34:
            pat = ""
            tags = item.get("tags") or []
            if tags:
                pat = f"高分结构：{' · '.join(str(t) for t in tags[:2])}"
            return {"en": s, "zh": "", "pattern": pat or "外刊原汁原味高分表达"}
    for p in (article.get("paragraphs") or [])[:4]:
        raw = p.get("raw", "") if isinstance(p, dict) else str(p)
        for s in re.split(r"(?<=[.!?])\s+", raw.strip()):
            wc = len(s.split())
            if 14 <= wc <= 32 and not s.startswith(("http", "Photo", "Image")):
                return {"en": s.strip(), "zh": "", "pattern": "外刊地道叙事句型"}
    return {}


def _call_llm_batch_hooks(items: list) -> dict:
    """
    Generate crisp, concrete, zero-cliché magazine Chinese curiosity hooks + short chip labels
    + '带着问题读' reading questions for a whole batch (up to 10 articles) in ONE single fast API call!
    Primary: Google Gemini Flash (GEMINI_API_KEY, free tier).
    Fallbacks: DeepSeek / OpenAI-compatible key if configured.
    Returns dict: { idx_str: {cn_hook, short_cn_label, reading_question} }
    """
    if not items:
        return {}

    payload_lines = []
    for it in items:
        payload_lines.append({
            "idx": it["idx"],
            "title": it["title"][:200],
            "lead": it["lead"][:420],
        })

    prompt = (
        "你是顶级中文外刊主编（类似《经济学人》商论 / 财新 / Apple News 编辑部）。\n"
        "请根据下面每篇英文外刊的【原标题】和【正文节选】，为每一篇精准撰写 4 个字段，输出严格 JSON 数组：\n"
        "1. `cn_hook`（15～24个汉字）：具体、有戏剧张力与信息量的中文标题钩子，必须写出具体主体、反常识冲突或关键发现；"
        "参考优秀范例：\n"
        "  - 原题: Doctors fear AI could hurt patients, but they're still training it -> 「医生明知 AI 可能害了病人，为何还在拼命喂数据训练它？」\n"
        "  - 原题: Goodbye plastic? Scientists grow a supermaterial that rivals metal -> 「告别塑料？科学家“种”出强度堪比金属的超级材料」\n"
        "  - 【严禁出现】深度观察、揭秘、一文看懂、最新突破、密码、前沿趋势、干货、带你了解、令人震惊 等一切营销号套话！\n"
        "2. `short_cn_label`（5～8个汉字）：具体事件短签，用于顶部导读胶囊（如：AI 医疗风险、种出金属级材料、墨西哥毒垃圾）。\n"
        "3. `reading_question`（18～32个汉字）：一句“带着问题读”的具体探索提问，引导读者立刻去正文找答案（如：科学家到底用了什么生物原料，才造出比金属还硬的环保材料？）。\n"
        "4. `golden_quote`（对象，包含 `en`, `zh`, `pattern`）：从【正文节选】里摘录 1 句最精彩、最值得英语写作积累的英文原句（14～30词，必须原句不篡改），配上优雅精准的中文译文 `zh`，以及 1 句极简高分写作仿写公式 `pattern`（12～22汉字，如：Not merely A, but B — 递进强调高分句型）。\n\n"
        "输出格式必须是纯 JSON 数组，每个元素包含 idx, cn_hook, short_cn_label, reading_question, golden_quote 五个键，不要任何 markdown 代码块或额外解释。\n"
        "输入文章列表：\n"
        + json.dumps(payload_lines, ensure_ascii=False)
    )

    raw_text = ""
    gemini_key = get_gemini_api_key()
    if gemini_key:
        # Support AIza... & AQ... on Google AI Studio (primary), with Vertex Express fallback only if AI Studio rejects auth (401/403)
        endpoints = [
            ("ai_studio", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
            ("vertex_express", "https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"),
        ]
        models = ("gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash")
        for ep_name, ep_tpl in endpoints:
            if raw_text:
                break
            auth_rejected = False
            for model in models:
                try:
                    gen_cfg = {
                        "temperature": 0.45,
                        "responseMimeType": "application/json",
                    }
                    if model == "gemini-2.5-flash":
                        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                    req_kwargs = {
                        "headers": {"Content-Type": "application/json"},
                        "json": {
                            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                            "generationConfig": gen_cfg,
                        },
                        "timeout": 12.0,
                    }
                    if ep_name == "vertex_express":
                        req_kwargs["params"] = {"key": gemini_key}
                    else:
                        req_kwargs["headers"]["x-goog-api-key"] = gemini_key
                    r = requests.post(ep_tpl.format(model=model), **req_kwargs)
                    if r.ok:
                        cands = (r.json().get("candidates") or [])
                        if cands:
                            parts = ((cands[0].get("content") or {}).get("parts") or [])
                            raw_text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
                            if raw_text:
                                _LAST_GEMINI_STATUS.update({
                                    "ok": True,
                                    "endpoint": ep_name,
                                    "model": model,
                                    "detail": f"ok ({len(raw_text)} chars)",
                                    "ts": int(time.time()),
                                })
                                break
                    else:
                        snippet = (r.text or "").replace("\n", " ")[:180]
                        last_err = f"{ep_name}/{model} HTTP {r.status_code}: {snippet}"
                        print(f"[hooks:gemini] {last_err}")
                        _LAST_GEMINI_STATUS.update({
                            "ok": False,
                            "endpoint": ep_name,
                            "model": model,
                            "detail": last_err,
                            "ts": int(time.time()),
                        })
                        if r.status_code in (401, 403):
                            auth_rejected = True
                            break
                except Exception as e:
                    last_err = f"{ep_name}/{model} {type(e).__name__}: {str(e)[:120]}"
                    print(f"[hooks:gemini] {last_err}")
                    _LAST_GEMINI_STATUS.update({
                        "ok": False,
                        "endpoint": ep_name,
                        "model": model,
                        "detail": last_err,
                        "ts": int(time.time()),
                    })
            if not auth_rejected:
                break  # Don't probe Vertex Express when AI Studio already accepted the key

    if not raw_text:
        ds_key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
        oa_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
        api_key = ds_key or oa_key
        if api_key:
            base = (
                "https://api.deepseek.com/v1/chat/completions"
                if ds_key
                else (os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions")
            )
            model = "deepseek-chat" if ds_key else os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
            try:
                r = requests.post(
                    base,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "temperature": 0.45,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=18.0,
                )
                if r.ok:
                    choices = r.json().get("choices") or []
                    if choices:
                        raw_text = ((choices[0].get("message") or {}).get("content") or "").strip()
            except Exception as e:
                print(f"[hooks:openai] err: {type(e).__name__}: {e}")

    if not raw_text:
        return {}

    # Robust JSON extraction (strip accidental ```json fences if present)
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.IGNORECASE)
    try:
        arr = json.loads(cleaned)
        if isinstance(arr, dict):
            arr = arr.get("items") or arr.get("articles") or list(arr.values())
        if not isinstance(arr, list):
            return {}
    except Exception:
        return {}

    out = {}
    for row in arr:
        if not isinstance(row, dict):
            continue
        idx = row.get("idx")
        hook = str(row.get("cn_hook") or "").strip().strip("「」\"'“”")
        short_lbl = str(row.get("short_cn_label") or "").strip().strip("「」\"'“”")
        rq = str(row.get("reading_question") or "").strip().strip("「」\"'“”")
        gq_raw = row.get("golden_quote")
        gq = None
        if isinstance(gq_raw, dict):
            gq_en = str(gq_raw.get("en") or "").strip().strip("\"'“”")
            gq_zh = str(gq_raw.get("zh") or "").strip().strip("\"'“”")
            gq_pat = str(gq_raw.get("pattern") or "").strip().strip("\"'“”")
            if len(gq_en) >= 30:
                gq = {"en": gq_en[:260], "zh": gq_zh[:160], "pattern": gq_pat[:48]}
        if idx is not None and hook and len(hook) >= 6 and not _is_cliche_hook(hook):
            entry = {
                "cn_hook": hook[:38],
                "short_cn_label": (short_lbl or _make_short_cn_label(hook))[:10],
                "reading_question": rq[:48],
                "hook_source": "gemini_llm" if gemini_key else "llm",
            }
            if gq:
                entry["golden_quote"] = gq
            out[int(idx)] = entry
    return out


def _translate_titles_batch_edge(titles: list) -> list:
    """Translate up to 12 English headlines in ONE fast Edge Translate POST (~0.4s total!)."""
    if not titles:
        return []
    try:
        r = requests.post(
            "https://edge.microsoft.com/translate/translatetext",
            params={"from": "en", "to": "zh-Hans"},
            json=[(" ".join((t or "").split()))[:200] for t in titles],
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if r.ok:
            arr = r.json()
            if isinstance(arr, list) and len(arr) == len(titles):
                out = []
                for item in arr:
                    tr = (item.get("translations") or [{}])[0].get("text", "").strip()
                    out.append(tr)
                return out
    except Exception:
        pass
    return [""] * len(titles)


def _translate_title_clean(title: str) -> str:
    """
    Zero-cliché fast faithful translation of the actual English headline.
    NEVER returns generic category templates — returns "" if all engines fail so UI shows real English title!
    """
    clean = " ".join((title or "").strip().split())
    if not clean:
        return ""
    hkey = hashlib.md5(clean.encode("utf-8")).hexdigest()[:12]
    hist = _load_history()
    cached = (hist.get("hook_cache") or {}).get(hkey)
    if isinstance(cached, str) and cached and not _is_cliche_hook(cached):
        return cached

    zh = ""
    # Engine 1: Microsoft Edge Translate (fast & reliable from cloud IPs)
    try:
        r0 = requests.post(
            "https://edge.microsoft.com/translate/translatetext",
            params={"from": "en", "to": "zh-Hans"},
            json=[clean[:200]],
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=3.0,
        )
        if r0.ok:
            arr0 = r0.json()
            if isinstance(arr0, list) and arr0 and arr0[0].get("translations"):
                zh = arr0[0]["translations"][0].get("text", "").strip()
    except Exception:
        zh = ""

    # Engine 2: Google Translate GTX
    if not zh or len(zh) < 5:
        try:
            r = requests.get(
                "https://translate.googleapis.com/translate_a/single",
                params={"client": "gtx", "sl": "en", "tl": "zh-CN", "dt": "t", "q": clean[:200]},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=3.0,
            )
            if r.ok:
                data = r.json()
                if isinstance(data, list) and data and isinstance(data[0], list):
                    zh = "".join(seg[0] for seg in data[0] if isinstance(seg, list) and seg and seg[0]).strip()
        except Exception:
            zh = ""

    # Engine 3: MyMemory free translation fallback
    if not zh or len(zh) < 5:
        try:
            r2 = requests.get(
                "https://api.mymemory.translated.net/get",
                params={"q": clean[:200], "langpair": "en|zh-CN"},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=3.0,
            )
            if r2.ok:
                cand = ((r2.json().get("responseData") or {}).get("translatedText") or "").strip()
                if cand and "MYMEMORY WARNING" not in cand.upper():
                    zh = cand
        except Exception:
            zh = ""

    if zh and len(zh) >= 5 and not _is_cliche_hook(zh):
        zh = re.sub(r"\s+", " ", zh).strip(" \"'“”")
        if len(zh) > 38:
            zh = zh[:36].rstrip("，,、：:") + "…"
        with _COVER_LOCK:
            hc = hist.setdefault("hook_cache", {})
            if len(hc) > 350:
                keys = list(hc.keys())[-260:]
                hist["hook_cache"] = {k: hc[k] for k in keys}
            hist["hook_cache"][hkey] = zh
        return zh
    return ""


def _compute_mood_tags(article: dict) -> list:
    """Derive human-friendly curiosity & reading-duration tags for Discovery Hall filtering."""
    tags = []
    wc = int(article.get("word_count") or 600)
    tmins = max(2, round(wc / 150))
    tid = (article.get("topic") or {}).get("id") or "tech"
    tl = (article.get("title") or "").lower()

    if wc <= 560 or tmins <= 3:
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
      - unified comfortable 150-WPM `target_minutes`
      - concrete, zero-cliché `cn_hook`, `short_cn_label`, `reading_question`, and `mood_tags`
        (via 1-shot Gemini Flash batch editorial generation -> dual-engine headline translation fallback)
    Returns True if any article was updated (so caller can persist updated cache).
    """
    if not articles:
        return False
    changed = False
    batch_used = set()
    has_photo_key = bool(allow_live_api and has_live_photo_api())
    has_llm = bool(allow_live_api and has_llm_hook_api())
    hist = _load_history()
    llm_cache = hist.setdefault("llm_hook_cache", {})

    llm_todo = []  # articles needing Gemini batch hook & reading_question generation

    for idx, a in enumerate(articles):
        # 1. Unify comfortable 150 WPM reading duration across all pages & cached batches
        wc = int(a.get("word_count") or 600)
        friendly_mins = max(2, round(wc / 150))
        if a.get("target_minutes") != friendly_mins:
            a["target_minutes"] = friendly_mins
            changed = True

        # 2. Cover photo resolution
        existing_url = a.get("cover_url") or ""
        existing_src = a.get("cover_source") or ""
        slug = _extract_curated_slug(a.get("url") or "")
        is_curated_slug = bool(slug)
        needs_cover = (
            not existing_url
            or existing_url in batch_used
            or (is_curated_slug and not existing_url.startswith("/static/covers/"))
            or (has_photo_key and existing_src in ("pexels_pool", "openverse_cc0"))
        )
        if not needs_cover:
            batch_used.add(existing_url)
        else:
            cov = resolve_cover_for_article(a, batch_used_urls=batch_used, allow_live_api=allow_live_api)
            a["cover_url"] = cov["cover_url"]
            a["cover_credit"] = cov.get("cover_credit", "")
            a["cover_credit_url"] = cov.get("cover_credit_url", "")
            a["cover_source"] = cov.get("cover_source", "pexels_pool")
            changed = True

        # 3. Editorial hook + reading_question resolution (PURGE any stale marketing clichés!)
        cur_hook = a.get("cn_hook") or ""
        cur_hsrc = a.get("hook_source") or ""
        if _is_cliche_hook(cur_hook):
            cur_hook = ""
            a["cn_hook"] = ""
            a["short_cn_label"] = ""
            a["hook_source"] = "pending"
            changed = True

        if slug and slug in CURATED_CULTURE_HOOKS:
            hook, short_lbl, rq = CURATED_CULTURE_HOOKS[slug]
            if a.get("cn_hook") != hook or a.get("reading_question") != rq:
                a["cn_hook"] = hook
                a["short_cn_label"] = short_lbl
                a["reading_question"] = rq
                a["hook_source"] = "curated"
                changed = True
        else:
            tkey = hashlib.md5((a.get("title") or "").strip().encode("utf-8")).hexdigest()[:12]
            cached_llm = llm_cache.get(tkey)
            if cached_llm and cached_llm.get("cn_hook") and not _is_cliche_hook(cached_llm["cn_hook"]):
                if a.get("cn_hook") != cached_llm["cn_hook"] or not a.get("reading_question") or (cached_llm.get("golden_quote") and not a.get("golden_quote")):
                    a["cn_hook"] = cached_llm["cn_hook"]
                    a["short_cn_label"] = cached_llm.get("short_cn_label") or _make_short_cn_label(cached_llm["cn_hook"])
                    a["reading_question"] = cached_llm.get("reading_question") or ""
                    if cached_llm.get("golden_quote"):
                        a["golden_quote"] = cached_llm["golden_quote"]
                    a["hook_source"] = cached_llm.get("hook_source", "gemini_llm")
                    changed = True
            else:
                needs_llm = (not cur_hook) or (has_llm and cur_hsrc not in ("gemini_llm", "llm"))
                if needs_llm:
                    llm_todo.append({
                        "idx": idx,
                        "tkey": tkey,
                        "title": a.get("title") or "",
                        "lead": _extract_lead_snippet(a),
                    })

        if not a.get("mood_tags"):
            a["mood_tags"] = _compute_mood_tags(a)
            changed = True

    # 4. Run ONE fast Gemini batch call (ONLY when allow_live_api=True; zero network calls when allow_live_api=False!)
    if allow_live_api and llm_todo:
        llm_results = _call_llm_batch_hooks(llm_todo) if has_llm else {}
        fallback_items = []
        for item in llm_todo:
            idx = item["idx"]
            a = articles[idx]
            res = llm_results.get(idx)
            if res:
                a["cn_hook"] = res["cn_hook"]
                a["short_cn_label"] = res["short_cn_label"]
                a["reading_question"] = res["reading_question"]
                if res.get("golden_quote"):
                    a["golden_quote"] = res["golden_quote"]
                a["hook_source"] = res["hook_source"]
                with _COVER_LOCK:
                    if len(llm_cache) > 360:
                        keys = list(llm_cache.keys())[-260:]
                        hist["llm_hook_cache"] = {k: llm_cache[k] for k in keys}
                    hist["llm_hook_cache"][item["tkey"]] = res
                changed = True
            elif not a.get("cn_hook"):
                fallback_items.append(item)

        # Fast 1-shot Edge Translate batch fallback (~0.4s for ALL remaining titles at once!)
        if fallback_items:
            batch_zhs = _translate_titles_batch_edge([it["title"] for it in fallback_items])
            for it, bzh in zip(fallback_items, batch_zhs):
                a = articles[it["idx"]]
                zh = bzh.strip(" \"'“”") if (bzh and len(bzh) >= 5 and not _is_cliche_hook(bzh)) else ""
                if not zh:
                    zh = _translate_title_clean(it["title"])
                if zh:
                    if len(zh) > 38:
                        zh = zh[:36].rstrip("，,、：:") + "…"
                    a["cn_hook"] = zh
                    a["short_cn_label"] = _make_short_cn_label(zh, (a.get("topic") or {}).get("name", ""))
                    a["hook_source"] = "translated"
                    changed = True
                else:
                    a["cn_hook"] = ""
                    a["short_cn_label"] = " ".join((a.get("title") or "").split()[:3])[:14]
                    a["hook_source"] = "pending"
                    changed = True
    elif not allow_live_api and llm_todo:
        # Instant cache-only lookup (0ms, zero network)
        hc = hist.get("hook_cache") or {}
        for item in llm_todo:
            a = articles[item["idx"]]
            if not a.get("cn_hook"):
                clean = " ".join((item["title"] or "").strip().split())
                hkey = hashlib.md5(clean.encode("utf-8")).hexdigest()[:12]
                cached_zh = hc.get(hkey)
                if isinstance(cached_zh, str) and cached_zh and not _is_cliche_hook(cached_zh):
                    a["cn_hook"] = cached_zh
                    a["short_cn_label"] = _make_short_cn_label(cached_zh, (a.get("topic") or {}).get("name", ""))
                    a["hook_source"] = "translated"
                    changed = True
                elif not a.get("short_cn_label"):
                    a["short_cn_label"] = " ".join(clean.split()[:3])[:14]
                    changed = True

    # Guarantee every article has a golden_quote (instant local fallback if not yet provided by Gemini)
    for a in articles:
        if not (isinstance(a.get("golden_quote"), dict) and a["golden_quote"].get("en")):
            gq_local = _pick_local_golden_quote(a)
            if gq_local:
                a["golden_quote"] = gq_local
                changed = True

    if changed:
        _save_history()
    return changed
