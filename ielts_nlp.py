# -*- coding: utf-8 -*-
"""
IELTS Reading NLP Engine:
1. Builds & loads the complete 702-cluster / 4,400+ term IELTS Reading Synonym Lexicon.
2. Scans live English articles to highlight IELTS core words & phrases, compute IELTS difficulty/overlap,
   and extract per-article high-frequency vocabulary & synonym replacement cards.
3. Automatically identifies & dissects IELTS-style Long & Complex Sentences (长难句拆解):
   - Sense-group chunking (意群断句)
   - Clause / logic / syntax structure annotation (从句与逻辑枢纽标注)
   - Core skeleton extraction (主干提炼)
"""

import json
import os
import re
import sys
from collections import Counter
from exam_modes import (
    CET_EXTRA_CLUSTERS,
    EXAM_MODES,
    IELTS_G_EXTRA_CLUSTERS,
    KAOYAN_EXTRA_CLUSTERS,
    normalize_mode,
)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(APP_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
LEXICON_PATH = os.path.join(DATA_DIR, "ielts_lexicon.json")

# Basic CEFR A1/A2 words excluded from inline highlighting so only genuine IELTS academic words stand out calmly
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "in", "on", "at", "to", "for", "of",
    "by", "with", "from", "up", "down", "out", "off", "over", "under", "as", "is",
    "are", "was", "were", "be", "been", "being", "am", "have", "has", "had", "do",
    "does", "did", "will", "would", "shall", "should", "can", "could", "may", "might",
    "must", "not", "no", "nor", "so", "than", "too", "very", "just", "now", "then",
    "it", "its", "this", "that", "these", "those", "he", "she", "they", "them", "we",
    "us", "you", "your", "i", "me", "my", "our", "their", "his", "her", "who", "whom",
    "whose", "which", "what", "where", "when", "why", "how", "all", "any", "both",
    "each", "few", "more", "most", "other", "some", "such", "only", "own", "same",
    "also", "into", "about", "after", "before", "between", "through", "during",
    "above", "below", "while", "still", "even", "well", "back", "way", "new", "old",
    "one", "two", "three", "first", "last", "long", "great", "little", "good", "bad",
    "big", "small", "high", "low", "many", "much", "get", "make", "go", "see", "know",
    "take", "come", "give", "use", "find", "found", "tell", "ask", "work", "works",
    "working", "worked", "seem", "feel", "try", "leave", "call", "keep", "let", "begin",
    "help", "helps", "helped", "show", "shows", "shown", "hear", "play", "plays",
    "played", "run", "move", "moved", "live", "living", "like", "part", "parts", "time",
    "times", "year", "years", "day", "days", "people", "man", "men", "woman", "women",
    "world", "life", "hand", "place", "places", "thing", "things", "end", "set", "put",
    "turn", "here", "there", "every", "another", "around", "without", "within", "against",
    "across", "near", "far", "less", "least", "next", "early", "earlier", "late", "later",
    "hard", "fast", "half", "true", "false", "real", "full", "free", "open", "close",
    "short", "clear", "need", "needs", "needed", "want", "wants", "look", "looks", "form",
    "forms", "area", "areas", "case", "cases", "fact", "facts", "plan", "plans", "cost",
    "costs", "rate", "rates", "risk", "risks", "role", "roles", "type", "types", "kind",
    "sort", "size", "step", "steps", "goal", "goals", "home", "city", "cities", "food",
    "water", "land", "air", "sea", "oil", "gas", "car", "cars", "bus", "war", "law",
    "laws", "art", "arts", "film", "films", "book", "books", "news", "job", "jobs", "pay",
    "cut", "drop", "fall", "rise", "grow", "grows", "growing", "grew", "grown", "stop",
    "hold", "pull", "push", "send", "pass", "mean", "means", "meant", "lack", "fail",
    "gain", "lose", "lost", "win", "top", "key", "main", "poor", "rich", "safe", "rare",
    "wild", "raw", "dry", "wet", "hot", "cold", "warm", "cool", "deep", "wide", "dark",
    "light",
    # Overly basic everyday words that create visual clutter when highlighted inline
    "study", "studies", "studied", "body", "bodies", "offer", "offers", "offered",
    "change", "changes", "changed", "changing", "effect", "effects", "regular",
    "regularly", "natural", "naturally", "follow", "follows", "followed", "following",
    "group", "groups", "adult", "adults", "journal", "society", "sport", "sports",
    "human", "humans", "child", "children", "school", "schools", "point", "points",
    "level", "levels", "power", "state", "states", "story", "stories", "number",
    "numbers", "result", "results", "reason", "reasons", "problem", "problems",
    "system", "systems", "process", "report", "reports", "research", "researcher",
    "researchers", "scientist", "scientists", "student", "students", "company",
    "companies", "country", "countries", "family", "families", "health", "history",
    "public", "private", "local", "global", "modern", "social", "simple", "common",
    "strong", "recent", "recently", "major", "minor", "single", "double", "likely",
    "different", "similar", "important", "possible", "available", "support", "supports",
    "provide", "provides", "provided", "include", "includes", "included", "including",
    "create", "creates", "created", "build", "builds", "built", "building", "increase",
    "increases", "increased", "increasing", "reduce", "reduces", "reduced", "develop",
    "develops", "developed", "control", "protect", "explain", "compare", "connect",
    "continue", "improve", "improves", "improved", "improvement", "improvements",
    "produce", "produces", "produced", "achieve", "require", "requires", "required",
    "consider", "believe", "suggest", "suggests", "suggested", "affect", "affects",
    "affected", "involve", "involves", "involved", "remain", "remains", "appear",
    "appears", "become", "becomes", "became", "experience", "experienced", "combine",
    "combined", "measure", "replace", "expect", "expected", "allow", "allows", "allowed",
    "avoid", "prevent", "ensure", "enable", "manage", "exist", "exists", "occur",
    "claim", "argue", "prove", "check", "test", "tests", "save", "spend", "share",
    "reach", "return", "raise", "bring", "carry", "enter", "serve", "apply", "focus",
    "force", "limit", "range", "scale", "stage", "value", "model", "image", "space",
    "earth", "plant", "plants", "animal", "animals", "music", "media", "trade", "price",
    "money", "house", "paper", "voice", "sense", "brain", "heart", "blood", "sleep",
    "sound", "field", "floor", "river", "ocean", "stone", "metal", "glass", "south",
    "north", "order", "class", "style", "title", "issue", "issues", "event", "events",
    "front", "total", "whole", "final", "basic", "wrong", "right", "quick", "quiet",
    "clean", "fresh", "smart", "happy", "ready", "alive", "young", "older", "third",
    "extra", "daily", "often", "never", "since", "until", "along", "among", "again",
    "quite", "maybe", "almost", "always", "behind", "beyond", "inside", "nearly",
    "really", "simply", "slowly", "easily", "highly", "widely", "mostly", "strength",
    "international", "national", "center", "centre", "special", "general", "million",
    "billion", "percent", "second", "minute", "period", "moment", "future", "present",
    "action", "record", "degree", "growth", "energy", "market", "policy", "region",
    "source", "detail", "factor", "nature", "matter", "method", "course", "design",
    "chance", "choice", "effort", "damage", "danger", "threat", "impact", "answer",
    "review", "expert", "worker", "member", "author", "reader", "leader", "doctor",
    "parent", "friend", "person", "planet", "island", "forest", "season", "winter",
    "summer", "spring", "weight", "muscle", "tissue", "normal", "severe", "useful",
    "helpful", "active", "direct", "actual", "certain", "various", "several", "entire",
    "middle", "single", "double", "annual", "former", "latter", "modern", "ancient",
}

# IELTS 10 Core Reading Topics with keyword detectors (for auto-classifying live web articles)
IELTS_TOPICS = [
    {
        "id": "cn_culture",
        "name": "中国传统文化与非遗",
        "en": "Chinese Culture & Heritage",
        "color": "#0F766E",
        "keywords": [
            "china", "chinese", "solar terms", "porcelain", "jingdezhen", "calligraphy",
            "embroidery", "dunhuang", "mogao", "silk road", "tea ceremony", "tea culture",
            "suzhou", "courtyard", "pavilion", "mortise", "acupuncture", "confucian", "taoist",
            "dynasty", "tang", "song", "ming", "qing", "intangible cultural heritage",
            "peking opera", "kunqu", "lunar", "spring festival", "lantern", "filial piety",
            "traditional chinese medicine", "tcm", "bamboo", "guochao", "hanfu", "celadon",
            "lacquerware", "scroll", "beijing", "hangzhou", "shanghai", "chengdu", "xi'an",
        ],
    },
    {
        "id": "ecology",
        "name": "生态、环境与气候",
        "en": "Ecology & Climate",
        "color": "#0F766E",
        "keywords": [
            "climate", "warming", "carbon", "emission", "emissions", "glacier", "arctic",
            "biodiversity", "ecosystem", "deforestation", "pollution", "plastic", "drought",
            "wildfire", "conservation", "habitat", "sustainability", "sustainable", "renewable",
            "greenhouse", "permafrost", "methane", "ozone", "recycling", "environmental",
            "reef", "coral", "weather", "flood", "extinction", "endangered",
        ],
    },
    {
        "id": "biology",
        "name": "动物、植物与演化",
        "en": "Biology & Evolution",
        "color": "#15803D",
        "keywords": [
            "species", "animal", "animals", "evolution", "evolutionary", "fossil", "dinosaur",
            "bird", "birds", "whale", "insect", "insects", "bee", "bees", "ant", "ants",
            "primate", "mammal", "predator", "prey", "plant", "plants", "tree", "trees",
            "forest", "gene", "genes", "genetic", "dna", "genome", "microbe", "bacteria",
            "fungus", "fungi", "migration", "wildlife", "botany", "organism", "cell", "cells",
            "octopus", "dolphin", "shark", "wolf", "butterfly", "pollination",
        ],
    },
    {
        "id": "tech",
        "name": "科技、AI与太空",
        "en": "Tech, AI & Space",
        "color": "#1D4ED8",
        "keywords": [
            "ai", "artificial intelligence", "algorithm", "robot", "robotics", "quantum",
            "computer", "computing", "software", "chip", "semiconductor", "automation",
            "space", "nasa", "mars", "moon", "satellite", "telescope", "planet", "galaxy",
            "astronomy", "universe", "asteroid", "black hole", "cyber", "digital", "internet",
            "battery", "laser", "nanotechnology", "innovation", "invention", "sensor",
            "machine learning", "neural", "data", "tech", "technology", "physics",
        ],
    },
    {
        "id": "health",
        "name": "医疗、大脑与心理",
        "en": "Health & Psychology",
        "color": "#BE123C",
        "keywords": [
            "brain", "mental", "psychology", "psychological", "memory", "sleep", "dream",
            "stress", "anxiety", "depression", "health", "medical", "medicine", "disease",
            "cancer", "virus", "vaccine", "immune", "drug", "therapy", "patient", "clinical",
            "doctor", "aging", "longevity", "diet", "nutrition", "obesity", "gut", "microbiome",
            "neuron", "cognitive", "emotion", "empathy", "consciousness", "addiction",
            "alzheimer", "dementia", "pain", "placebo", "sleep", "circadian",
        ],
    },
    {
        "id": "history",
        "name": "历史、考古与人类学",
        "en": "History & Archaeology",
        "color": "#92400E",
        "keywords": [
            "archaeology", "archaeological", "archaeologist", "ancient", "roman", "egypt",
            "egyptian", "greek", "medieval", "century", "artifact", "artefact", "excavation",
            "tomb", "burial", "civilization", "empire", "dynasty", "prehistoric", "neanderthal",
            "hominid", "ancestor", "skeleton", "skull", "ruins", "temple", "pyramid",
            "manuscript", "inscription", "stone age", "bronze age", "viking", "maya",
            "historical", "history", "museum", "heritage", "shipwreck", "bronze",
        ],
    },
    {
        "id": "education",
        "name": "教育、语言与儿童发展",
        "en": "Education & Language",
        "color": "#6D28D9",
        "keywords": [
            "education", "school", "schools", "university", "student", "students", "teacher",
            "learning", "language", "linguistic", "bilingual", "dialect", "vocabulary",
            "literacy", "reading", "writing", "child", "children", "infant", "toddler",
            "adolescent", "parenting", "classroom", "curriculum", "exam", "creativity",
            "intelligence", "iq", "speech", "accent", "grammar", "word", "words",
            "play", "pedagogy", "academic", "college",
        ],
    },
    {
        "id": "business",
        "name": "商业、经济与职场社会",
        "en": "Business & Economy",
        "color": "#0369A1",
        "keywords": [
            "economy", "economic", "market", "business", "company", "companies", "corporate",
            "workplace", "worker", "workers", "remote work", "productivity", "inflation",
            "recession", "trade", "finance", "financial", "consumer", "consumers", "wealth",
            "inequality", "poverty", "housing", "salary", "wage", "employment", "career",
            "entrepreneur", "startup", "industry", "supply chain", "management", "leadership",
            "tax", "policy", "economic", "retail", "advertising", "marketing", "cost",
        ],
    },
    {
        "id": "urban",
        "name": "建筑、城市与交通",
        "en": "Architecture & Cities",
        "color": "#4338CA",
        "keywords": [
            "architecture", "architect", "building", "buildings", "skyscraper", "city",
            "cities", "urban", "urbanization", "housing", "bridge", "tunnel", "railway",
            "train", "transit", "transport", "transportation", "traffic", "commute",
            "pedestrian", "bicycle", "concrete", "design", "infrastructure", "construction",
            "autonomous", "vehicle", "aviation", "flight", "airport", "planning",
            "neighborhood", "metropolis", "suburb",
        ],
    },
    {
        "id": "culture",
        "name": "艺术、音乐与文化传媒",
        "en": "Art, Music & Culture",
        "color": "#9D174D",
        "keywords": [
            "art", "artist", "painting", "sculpture", "music", "musical", "composer",
            "symphony", "concert", "film", "cinema", "movie", "theater", "theatre",
            "literature", "novel", "poetry", "author", "writer", "culture", "cultural",
            "media", "journalism", "newspaper", "photography", "museum", "gallery",
            "exhibition", "design", "fashion", "myth", "folklore", "aesthetic",
            "sound", "song", "orchestra", "portrait",
        ],
    },
    {
        "id": "agriculture",
        "name": "农业、海洋与能源地理",
        "en": "Agriculture, Ocean & Energy",
        "color": "#0E7490",
        "keywords": [
            "agriculture", "agricultural", "farming", "farm", "crop", "crops", "soil",
            "harvest", "food", "grain", "wheat", "rice", "livestock", "irrigation",
            "fertilizer", "pesticide", "ocean", "oceans", "marine", "deep sea", "seafloor",
            "fishery", "fishing", "tide", "current", "energy", "solar", "wind", "nuclear",
            "geothermal", "hydrogen", "power grid", "volcano", "earthquake", "geology",
            "tectonic", "mineral", "mining", "freshwater", "river", "aquifer",
        ],
    },
]

TOPIC_MAP = {t["id"]: t for t in IELTS_TOPICS}


def _clean_term(raw: str) -> str:
    """Extract clean canonical English word/phrase from lexicon entries."""
    s = raw.strip()
    # Remove parenthetical notes like (v.), (n.), (pl. millennia), (水培)
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"（[^）]*）", "", s)
    s = s.strip(" .;:?!\"'")
    return s.lower()


def _generate_inflections(word: str) -> set:
    """Generate common English inflections for single words so text matching hits tenses/plurals."""
    forms = {word}
    if " " in word or len(word) < 4 or not word.isalpha():
        return forms
    # Plural / 3rd person singular
    if word.endswith(("s", "x", "z", "ch", "sh")):
        forms.add(word + "es")
    elif word.endswith("y") and len(word) > 4 and word[-2] not in "aeiou":
        forms.add(word[:-1] + "ies")
        forms.add(word[:-1] + "ied")
        forms.add(word + "ing")
    else:
        forms.add(word + "s")
    # Past / participle / -ing
    if word.endswith("e") and not word.endswith("ee"):
        forms.add(word + "d")
        forms.add(word[:-1] + "ing")
        forms.add(word + "r")
    else:
        forms.add(word + "ed")
        forms.add(word + "ing")
    # Adverb / comparative
    if not word.endswith("ly"):
        forms.add(word + "ly")
    return forms


def ensure_lexicon() -> dict:
    """Build or load the compiled IELTS synonym lexicon JSON."""
    if os.path.exists(LEXICON_PATH):
        with open(LEXICON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    # Import directly from our verified 702-cluster synonym database
    syn_dir = os.path.abspath(os.path.join(APP_DIR, "..", "ielts-reading-synonyms"))
    if syn_dir not in sys.path:
        sys.path.insert(0, syn_dir)

    from data_part1 import PART1_SECTIONS
    from data_part2 import PART2_SECTIONS
    from data_part3 import PART3_SECTIONS
    from data_part4 import PART4_SECTIONS
    from data_part5 import PART5_SECTIONS

    clusters = []
    word_index = {}   # single lowercase surface form -> cluster_id
    phrase_index = {} # multi-word lowercase phrase -> cluster_id

    all_parts = [
        ("核心动词", PART1_SECTIONS),
        ("高频形副", PART2_SECTIONS),
        ("核心名词", PART3_SECTIONS),
        ("十大题材", PART4_SECTIONS),
        ("隐性替换", PART5_SECTIONS),
    ]

    cid = 0
    for part_name, sections in all_parts:
        for sec in sections:
            sec_title = sec["title"].split("(")[0].strip()
            for hw, cn, syns, freq, tag, note in sec["items"]:
                cid += 1
                # Skip numeric/arrow formula entries from direct single-word highlighting unless clean words
                cluster_obj = {
                    "id": cid,
                    "headword": hw,
                    "cn": cn,
                    "synonyms": syns,
                    "freq": freq,
                    "tag": tag,
                    "note": note,
                    "part": part_name,
                    "section": sec_title,
                }
                clusters.append(cluster_obj)

                # Collect candidate match terms from headword + synonyms
                raw_candidates = []
                for piece in re.split(r"[/↔,;]", hw):
                    raw_candidates.append(piece)
                for piece in re.split(r"[,;/]", syns):
                    raw_candidates.append(piece)

                for cand in raw_candidates:
                    term = _clean_term(cand)
                    if not term or any(ch.isdigit() for ch in term) or "=" in term or "..." in term:
                        continue
                    # Ignore entries with non-ASCII chars
                    if not all(ord(c) < 128 for c in term):
                        continue
                    words = term.split()
                    if len(words) == 1:
                        w = words[0]
                        if len(w) < 4 or w in STOPWORDS or not re.match(r"^[a-z-]+$", w):
                            continue
                        for form in _generate_inflections(w):
                            if form in STOPWORDS:
                                continue
                            # Prefer higher-frequency cluster or headword match
                            if form not in word_index:
                                word_index[form] = cid
                    elif 2 <= len(words) <= 4:
                        if all(re.match(r"^[a-z'-]+$", w) for w in words):
                            if term not in phrase_index and len(term) >= 7:
                                phrase_index[term] = cid

    lexicon = {
        "clusters": {str(c["id"]): c for c in clusters},
        "word_index": word_index,
        "phrase_index": phrase_index,
    }
    with open(LEXICON_PATH, "w", encoding="utf-8") as f:
        json.dump(lexicon, f, ensure_ascii=False)
    return lexicon


_LEXICON = None
_PHRASE_REGEX = None
_MODE_LEXICONS = {}


def get_lexicon():
    global _LEXICON, _PHRASE_REGEX
    if _LEXICON is None:
        _LEXICON = ensure_lexicon()
        # Sort phrases longest-first for greedy matching
        phrases = sorted(_LEXICON["phrase_index"].keys(), key=len, reverse=True)
        # Keep top meaningful academic phrases (skip ultra-generic ones)
        filtered = [p for p in phrases if p not in {"in the", "of the", "to the", "go up", "go down", "come down", "as well"}]
        _PHRASE_REGEX = re.compile(
            r"\b(" + "|".join(re.escape(p) for p in filtered) + r")\b",
            re.IGNORECASE,
        )
    return _LEXICON, _PHRASE_REGEX


def _compile_extra_clusters(extra_tuples: list, start_id: int, allow_stopwords: bool = False):
    clusters = {}
    word_index = {}
    phrase_index = {}
    cid = start_id
    for hw, cn, syns, freq, tag, note, part, sec in extra_tuples:
        cid += 1
        clusters[str(cid)] = {
            "id": cid,
            "headword": hw,
            "cn": cn,
            "synonyms": syns,
            "freq": freq,
            "tag": tag,
            "note": note,
            "part": part,
            "section": sec,
            "is_mode_core": True,
        }
        # Index headword forms first with high priority
        for piece in re.split(r"[/↔,;]", hw):
            term = _clean_term(piece)
            if not term or not all(ord(c) < 128 for c in term):
                continue
            words = term.split()
            if len(words) == 1:
                w = words[0]
                if len(w) < 3 or not re.match(r"^[a-z-]+$", w):
                    continue
                if not allow_stopwords and w in STOPWORDS:
                    continue
                for form in _generate_inflections(w):
                    if not allow_stopwords and form in STOPWORDS:
                        continue
                    word_index[form] = cid
            elif 2 <= len(words) <= 5 and all(re.match(r"^[a-z0-9'-]+$", w) for w in words):
                phrase_index[term] = cid
    return clusters, word_index, phrase_index


def get_mode_lexicon(mode: str = "ielts_a"):
    """Return (lexicon_dict, phrase_regex) tailored to the requested exam mode (cached in memory)."""
    m = normalize_mode(mode)
    base_lex, base_re = get_lexicon()
    if m == "ielts_a":
        return base_lex, base_re
    if m in _MODE_LEXICONS:
        return _MODE_LEXICONS[m]

    if m == "ielts_g":
        ex_c, ex_w, ex_p = _compile_extra_clusters(IELTS_G_EXTRA_CLUSTERS, 1000, allow_stopwords=False)
    elif m == "cet":
        ex_c, ex_w, ex_p = _compile_extra_clusters(CET_EXTRA_CLUSTERS, 2000, allow_stopwords=False)
    else:  # kaoyan (allow curated 熟词僻义 headwords!)
        ex_c, ex_w, ex_p = _compile_extra_clusters(KAOYAN_EXTRA_CLUSTERS, 3000, allow_stopwords=True)

    merged_clusters = dict(base_lex["clusters"])
    merged_clusters.update(ex_c)

    # Mode-specific terms OVERRIDE base index so mode-authentic tags & meanings show first!
    merged_widx = dict(base_lex["word_index"])
    merged_widx.update(ex_w)

    merged_pidx = dict(base_lex["phrase_index"])
    merged_pidx.update(ex_p)

    phrases = sorted(merged_pidx.keys(), key=len, reverse=True)
    filtered = [p for p in phrases if p not in {"in the", "of the", "to the", "go up", "go down", "come down", "as well"}]
    phrase_re = re.compile(r"\b(" + "|".join(re.escape(p) for p in filtered) + r")\b", re.IGNORECASE)

    merged_lex = {
        "clusters": merged_clusters,
        "word_index": merged_widx,
        "phrase_index": merged_pidx,
        "mode_only_clusters": ex_c,
    }
    _MODE_LEXICONS[m] = (merged_lex, phrase_re)
    return merged_lex, phrase_re


def classify_topic(title: str, text: str, source_hint: str = "") -> dict:
    """Classify an article into one of the 10 IELTS Reading topics."""
    combined = (title + " " + title + " " + source_hint + " " + text[:2500]).lower()
    scores = {}
    for t in IELTS_TOPICS:
        sc = 0
        for kw in t["keywords"]:
            if " " in kw:
                if kw in combined:
                    sc += 4
            else:
                hits = len(re.findall(r"\b" + re.escape(kw) + r"\b", combined))
                sc += min(hits, 5) * (2 if kw in title.lower() else 1)
        scores[t["id"]] = sc
    best_id = max(scores, key=scores.get)
    if scores[best_id] == 0:
        best_id = "tech"
    return TOPIC_MAP[best_id]


def split_sentences(text: str) -> list:
    """Split English prose into clean sentences, protecting common abbreviations."""
    protected = text
    abbrs = [
        "Dr.", "Mr.", "Mrs.", "Ms.", "Prof.", "St.", "vs.", "etc.", "e.g.", "i.e.",
        "U.S.", "U.K.", "U.N.", "Ph.D.", "Jan.", "Feb.", "Mar.", "Apr.", "Aug.",
        "Sept.", "Oct.", "Nov.", "Dec.", "al.", "No.", "Fig.", "Vol.", "p.", "pp.",
    ]
    for i, ab in enumerate(abbrs):
        protected = protected.replace(ab, f"__ABBR{i}__")
    # Protect decimals like 3.5
    protected = re.sub(r"(\d)\.(\d)", r"\1__DOT__\2", protected)

    raw_sents = re.split(r"(?<=[.!?])\s+(?=[A-Z\"“‘(])", protected)
    out = []
    for s in raw_sents:
        s = s.replace("__DOT__", ".")
        for i, ab in enumerate(abbrs):
            s = s.replace(f"__ABBR{i}__", ab)
        s = re.sub(r"\s+", " ", s).strip()
        if len(s) >= 20:
            out.append(s)
    return out


# ===== LONG & COMPLEX SENTENCE ANALYZER (长难句深度拆解) =====

SYNTAX_PATTERNS = [
    ("让步状语从句", r"\b(although|though|even though|even if|whereas|while|albeit|despite|in spite of|notwithstanding)\b",
     "提示转折/让步关系，雅思阅读答案常出现在让步后的主句中！"),
    ("因果逻辑结构", r"\b(because|since|owing to|due to|as a result of|consequently|therefore|thus|hence|thereby|leading to|resulting in)\b",
     "因果关系是填空题与判断题最高频考点，务必分清谁是因、谁是果。"),
    ("定语从句 (修饰限定)", r"(,\s*which\b|\bwhich\b|\bwhose\b|\bwhom\b|\bin which\b|\bby which\b|\bwhereby\b|\bthat\s+(?:is|are|was|were|has|have|had|can|could|may|might|will|would|[a-z]+ed|[a-z]+s)\b)",
     "用于修饰前面的先行词；速读时先跳过定语从句抓主干，再回看限定细节。"),
    ("插入语 / 同位语解释", r"(—[^—]{6,120}—|\s-\s[^-]{6,120}\s-\s|,\s*(?:known as|called|such as|including|especially|particularly|namely|a\s+[a-z]+\s+of|the\s+[a-z]+\s+of)[^,]{4,80},)",
     "双破折号或双逗号中间多为补充说明/同位语，阅读时可先整体括起跳过以防主谓断链！"),
    ("非谓语动词 (分词/不定式)", r"(,\s*[a-z]{4,}ing\b|,\s*(?:driven|caused|based|found|built|designed|known|made|born|located|compared|linked|associated|coupled|combined|followed|accompanied|surrounded)\b|\bhaving\s+[a-z]+ed\b)",
     "分词短语常作伴随状语、原因状语或后置定语，极大压缩句子信息密度。"),
    ("被动语态", r"\b(?:is|are|was|were|been|being|be)\s+(?:often|also|widely|largely|frequently|generally|commonly|increasingly|recently|previously|already|not|never)?\s*[a-z]{4,}(?:ed|en|wn|ht|lt)\b",
     "学术英语高频语态，题干常把原文被动句改写为主动句（或反之）进行同义替换。"),
    ("隐性否定 / 比较级考点", r"\b(hardly|barely|scarcely|rarely|seldom|fail to|lack of|devoid of|free from|rather than|instead of|more than|less than|far more|far less|unlike|contrary to|not only|no longer)\b",
     "T/F/NG 判断题高危信号词！注意比较双方与否定范围。"),
    ("条件 / 目的从句", r"\b(unless|provided that|assuming that|as long as|in order to|so as to|so that|whether)\b",
     "限定结论成立的前提条件或动作目的，选择题常考。"),
]


def chunk_sentence(sentence: str) -> str:
    """Insert sense-group slash markers (/) to train left-to-right chunk reading."""
    s = sentence
    # Add / after commas/semicolons/dashes (when not inside short lists)
    s = re.sub(r"([,;:])\s+", r"\1 / ", s)
    s = re.sub(r"\s+(—|--)\s*", r" / \1 ", s)
    # Add / before major clause/prepositional starters when preceded by enough words
    starters = (
        r"which|that|who|whose|where|when|while|whereas|although|though|because|since|"
        r"unless|whether|despite|however|therefore|including|especially|rather than|instead of|"
        r"according to|in order to|such as|as well as"
    )
    s = re.sub(rf"(?<!/ )\s+\b({starters})\b", r" / \1", s, flags=re.IGNORECASE)
    # Clean double slashes or leading slashes
    s = re.sub(r"(/\s*){2,}", "/ ", s)
    s = re.sub(r"^\s*/\s*", "", s)
    return s.strip()


def extract_skeleton(sentence: str) -> str:
    """Heuristic core skeleton extractor: strips parentheticals & leading/trailing subordinate modifiers."""
    s = sentence.strip()
    # 1. Remove parentheticals in (...) or —...—
    s = re.sub(r"\s*\([^)]{5,160}\)", "", s)
    s = re.sub(r"\s*—[^—]{5,160}—", "", s)
    # 2. If starts with leading adverbial/prepositional clause followed by comma, strip it
    lead_match = re.match(
        r"^(?:Although|Though|Even though|While|Whereas|Because|Since|When|After|Before|Despite|In spite of|According to|By|In|For|With|From|During|Over|Unlike|Given|Using|Based on|Following)\b[^,]{8,140},\s+",
        s,
        flags=re.IGNORECASE,
    )
    if lead_match and len(s) - len(lead_match.group(0)) > 25:
        s = s[lead_match.end():]
    # 3. Strip trailing non-restrictive relative/participial clause after comma if core remains long
    trail_match = re.search(
        r",\s+(?:which|who|where|while|whereas|meaning|suggesting|indicating|showing|making|leaving|creating|causing|leading|resulting|allowing|including|such as|especially)\b.*$",
        s,
        flags=re.IGNORECASE,
    )
    if trail_match and trail_match.start() >= 25:
        s = s[:trail_match.start()] + "."
    # Capitalize first letter cleanly
    s = re.sub(r"\s+", " ", s).strip()
    if s and s[0].islower():
        s = s[0].upper() + s[1:]
    if s and s[-1] not in ".!?":
        s += "."
    return s


def analyze_single_sentence(sentence: str) -> dict:
    """Produce a full structural breakdown of a single English sentence."""
    words = re.findall(r"[A-Za-z'-]+", sentence)
    word_count = len(words)
    features = []
    score = 0

    if 24 <= word_count <= 70:
        score += min(word_count - 15, 35)
    elif word_count > 70:
        score += 22
    else:
        score += max(0, word_count - 12)

    for label, pattern, tip in SYNTAX_PATTERNS:
        matches = list(re.finditer(pattern, sentence, flags=re.IGNORECASE))
        if matches:
            hits = []
            for m in matches[:3]:
                h = re.sub(r"\s+", " ", m.group(0)).strip(" ,")
                if h and h.lower() not in [x.lower() for x in hits]:
                    hits.append(h)
            if hits:
                features.append({
                    "type": label,
                    "triggers": hits,
                    "tip": tip,
                })
                score += 8

    # Check IELTS vocabulary density inside this sentence
    lex, _ = get_lexicon()
    widx = lex["word_index"]
    ielts_hits = []
    seen_cids = set()
    for w in words:
        wl = w.lower()
        if wl in widx:
            cid = str(widx[wl])
            if cid not in seen_cids:
                seen_cids.add(cid)
                c = lex["clusters"][cid]
                ielts_hits.append({
                    "word": w,
                    "headword": c["headword"],
                    "cn": c["cn"],
                    "synonyms": c["synonyms"],
                    "freq": c["freq"],
                })
                score += 3 if c["freq"] >= 3 else 1

    skeleton = extract_skeleton(sentence)
    chunked = chunk_sentence(sentence)

    return {
        "sentence": sentence,
        "word_count": word_count,
        "complexity_score": score,
        "chunked": chunked,
        "skeleton": skeleton,
        "features": features,
        "ielts_words": ielts_hits[:6],
    }


def analyze_article(title: str, paragraphs: list, source_hint: str = "", mode: str = "ielts_a") -> dict:
    """
    Full Exam Reading analysis of an article tailored to mode (ielts_a / ielts_g / cet / kaoyan):
    - Word count & estimated reading time based on mode target WPM
    - Topic classification (including Chinese Traditional Culture for CET-4/6)
    - Highlighted paragraphs with mode-tailored vocabulary cluster IDs
    - Top vocabulary & synonym/熟词僻义 cards for this article
    - Top 5 Long & Complex Sentences with full breakdown
    - Mode-appropriate difficulty badge
    """
    exam_mode = normalize_mode(mode)
    lex, phrase_re = get_mode_lexicon(exam_mode)
    widx = lex["word_index"]
    pidx = lex["phrase_index"]
    clusters = lex["clusters"]

    full_text = "\n\n".join(paragraphs)
    all_words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", full_text)
    word_count = len(all_words)

    topic = classify_topic(title, full_text, source_hint)
    # In non-CET modes, only classify as cn_culture if strongly China-heritage focused;
    # in CET mode, explicitly reward cn_culture classification when source_hint tags it
    if exam_mode == "cet" and "cn_culture" in source_hint.lower():
        topic = TOPIC_MAP["cn_culture"]

    # Scan paragraphs and annotate IELTS words/phrases
    matched_cluster_counts = Counter()
    matched_surface_by_cid = {}
    annotated_paragraphs = []

    token_re = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)?")

    for para in paragraphs:
        # First mark phrase spans
        spans = []
        for m in phrase_re.finditer(para):
            p_low = m.group(0).lower()
            cid = pidx.get(p_low)
            if cid:
                spans.append((m.start(), m.end(), cid, m.group(0)))

        # Then mark single words not overlapping with phrase spans
        for m in token_re.finditer(para):
            s, e = m.start(), m.end()
            if any(not (e <= ps or s >= pe) for ps, pe, _, _ in spans):
                continue
            w_low = m.group(0).lower()
            cid = widx.get(w_low)
            if cid:
                spans.append((s, e, cid, m.group(0)))

        spans.sort(key=lambda x: x[0])

        # Build structured token segments for safe frontend rendering
        segments = []
        cursor = 0
        for s, e, cid, surface in spans:
            if s > cursor:
                segments.append({"t": para[cursor:s]})
            c = clusters[str(cid)]
            matched_cluster_counts[cid] += 1
            if cid not in matched_surface_by_cid:
                matched_surface_by_cid[cid] = surface
            segments.append({
                "t": surface,
                "cid": cid,
                "f": c["freq"],
            })
            cursor = e
        if cursor < len(para):
            segments.append({"t": para[cursor:]})
        annotated_paragraphs.append({"raw": para, "segments": segments})

    # Build deduplicated article vocabulary deck (prioritize mode-specific core words, then freq & count)
    vocab_list = []
    for cid, count in matched_cluster_counts.items():
        c = clusters[str(cid)]
        vocab_list.append({
            "id": cid,
            "surface": matched_surface_by_cid[cid],
            "headword": c["headword"],
            "cn": c["cn"],
            "synonyms": c["synonyms"],
            "freq": c["freq"],
            "tag": c["tag"],
            "note": c["note"],
            "section": c["section"],
            "count": count,
            "is_mode_core": bool(c.get("is_mode_core")),
        })
    vocab_list.sort(key=lambda x: (not x["is_mode_core"], -x["freq"], -x["count"], x["headword"]))

    # Analyze all sentences and select top 5 complex IELTS sentences
    sents = split_sentences(full_text)
    analyzed_sents = [analyze_single_sentence(s) for s in sents if 18 <= len(s.split()) <= 85]
    analyzed_sents.sort(key=lambda x: -x["complexity_score"])
    # Pick top 5 distinct complex sentences
    top_complex = analyzed_sents[:5]

    # Compute exam difficulty & overlap metrics
    unique_ielts = len(vocab_list)
    total_ielts_tokens = sum(matched_cluster_counts.values())
    avg_sent_len = round(word_count / max(len(sents), 1), 1)
    # Overlap density per 100 words
    density = round((total_ielts_tokens / max(word_count, 1)) * 100, 1)
    raw_diff = (avg_sent_len - 14) * 0.08 + (density * 0.09) + (min(unique_ielts, 60) * 0.015)

    if exam_mode == "ielts_g":
        if word_count <= 580 and raw_diff < 1.7:
            band = "G类 S1-2 实用"
        elif raw_diff >= 1.9:
            band = "G类 S3 冲刺"
        else:
            band = "G类 7.0+ 精读"
    elif exam_mode == "cet":
        if topic["id"] == "cn_culture":
            band = "四六级 · 传统文化"
        elif raw_diff >= 1.75:
            band = "六级 CET-6"
        else:
            band = "四级 CET-4"
    elif exam_mode == "kaoyan":
        if raw_diff >= 1.9 or avg_sent_len >= 22.5:
            band = "考研英语一"
        else:
            band = "考研英语二"
    else:
        if raw_diff >= 2.2:
            band = "Band 8.0+"
        elif raw_diff >= 1.6:
            band = "Band 7.5"
        elif raw_diff >= 1.1:
            band = "Band 7.0"
        else:
            band = "Band 6.5"

    # Unified comfortable Chinese-learner reading pace (~150 WPM) so all pages show friendly, consistent durations
    target_minutes = max(2, round(word_count / 150))

    return {
        "mode": exam_mode,
        "topic": topic,
        "word_count": word_count,
        "sentence_count": len(sents),
        "avg_sentence_len": avg_sent_len,
        "ielts_unique_vocab": unique_ielts,
        "ielts_density": density,
        "band": band,
        "target_minutes": target_minutes,
        "paragraphs": annotated_paragraphs,
        "vocab": vocab_list,
        "complex_sentences": top_complex,
    }


if __name__ == "__main__":
    lex, _ = get_lexicon()
    print(
        f"Lexicon ready: {len(lex['clusters'])} clusters, "
        f"{len(lex['word_index'])} word forms, {len(lex['phrase_index'])} phrases."
    )
