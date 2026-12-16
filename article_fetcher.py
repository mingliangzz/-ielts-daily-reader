# -*- coding: utf-8 -*-
"""
Live IELTS Article Fetcher & Daily Curator (Beijing Time UTC+8).
Fetches real, full-length academic & science articles from authoritative English RSS/Atom feeds,
extracts clean prose, runs IELTS NLP analysis, and curates 10 topic-diverse articles every day.
"""

import concurrent.futures
import hashlib
import html
import json
import os
import random
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from ielts_nlp import analyze_article, DATA_DIR

BJ_TZ = timezone(timedelta(hours=8))

HEADERS = {
    "User-Agent": "IELTSDailyReader/1.0 (Academic English Study Aggregator)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Authoritative English feeds closely matching IELTS Academic Reading style & topics
# Interleaved by domain so concurrent workers never slam a single host at once!
RSS_FEEDS = [
    {"name": "The Guardian · Science", "url": "https://www.theguardian.com/science/rss", "hint": "science biology physics space"},
    {"name": "BBC Science & Env", "url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "hint": "science climate nature space"},
    {"name": "ScienceDaily · Top Science", "url": "https://www.sciencedaily.com/rss/top/science.xml", "hint": "science technology research"},
    {"name": "Smithsonian Magazine", "url": "https://www.smithsonianmag.com/rss/latest_articles/", "hint": "history archaeology science nature culture"},
    {"name": "Aeon Essays", "url": "https://aeon.co/feed.rss", "hint": "psychology philosophy history culture society"},
    {"name": "Phys.org", "url": "https://phys.org/rss-feed/", "hint": "physics biology ecology technology"},
    {"name": "The Guardian · Environment", "url": "https://www.theguardian.com/environment/rss", "hint": "environment climate ecology biodiversity"},
    {"name": "ScienceDaily · Mind & Brain", "url": "https://www.sciencedaily.com/rss/mind_brain.xml", "hint": "brain psychology memory health"},
    {"name": "The Guardian · Education", "url": "https://www.theguardian.com/education/rss", "hint": "education school university learning language"},
    {"name": "ScienceDaily · Fossils & Ruins", "url": "https://www.sciencedaily.com/rss/fossils_ruins.xml", "hint": "archaeology fossil ancient history"},
    {"name": "The Guardian · Culture", "url": "https://www.theguardian.com/culture/rss", "hint": "art music film literature culture"},
    {"name": "The Guardian · Technology", "url": "https://www.theguardian.com/uk/technology/rss", "hint": "technology ai digital innovation"},
    {"name": "ScienceDaily · Plants & Animals", "url": "https://www.sciencedaily.com/rss/plants_animals.xml", "hint": "species animal plant biology evolution"},
]

# Strictly filter out geopolitics/wars/elections/crime/sports (never tested in IELTS Academic Reading)
NON_IELTS_TITLE_RE = re.compile(
    r"\b(ukraine|russia|russian|putin|gaza|israel|israeli|hamas|iran|hezbollah|nato|"
    r"trump|biden|starmer|macron|modi|xi jinping|election|voters|parliament|senate|"
    r"congress|prime minister|president|ceasefire|airstrike|missile|military strike|"
    r"warfare|troops|sanctions|diplomatic|diplomacy|geopolitics|foreign policy|regime|"
    r"protest|tiananmen|political|politics|conservative party|labour party|democrat|"
    r"republican|human rights|nobel peace|murder|shooting|arrested|jailed|police|"
    r"premier league|football|soccer|tennis|cricket|nba|nfl|box office|oscar|grammy|"
    r"review:|album review|tv review|obituary|horoscope|celebrity|kardashian|trusted partner)\b",
    re.IGNORECASE,
)

BAD_URL_PATTERNS = [
    "/video/", "/audio/", "/gallery/", "/pictures/", "/live/", "/podcast",
    "/crosswords/", "/quiz", "/interactive/", "youtube.com", "/cartoons/",
]

BOILERPLATE_RE = re.compile(
    r"^(sign up|subscribe|follow us|read more|related:|photograph:|illustration:|"
    r"credit:|story source:|journal reference:|materials provided by|"
    r"note: content may be edited|copyright|all rights reserved|advertisement|"
    r"click here|share this|comments|get the latest|support the guardian|"
    r"the conversation is funded|author disclosure|view all articles)",
    re.IGNORECASE,
)


def beijing_now() -> datetime:
    return datetime.now(BJ_TZ)


def beijing_today_str() -> str:
    return beijing_now().strftime("%Y-%m-%d")


def _strip_tags(text: str) -> str:
    if not text:
        return ""
    soup = BeautifulSoup(text, "lxml")
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


def _http_get(url: str, timeout=(10.0, 12.0), retries: int = 3):
    """Resilient GET with gentle retry for Windows proxy/TLS resets (WinError 10053 / SSLEOF)."""
    last_err = None
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
            if r.ok:
                return r
            last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = e
        if attempt < retries - 1:
            time.sleep(0.8 + random.random() * 0.6)
    if isinstance(last_err, Exception):
        raise last_err
    return None


def _parse_single_feed(feed: dict) -> list:
    """Fetch and parse one RSS or Atom feed into candidate metadata dicts."""
    items = []
    try:
        r = _http_get(feed["url"], timeout=(10.0, 12.0), retries=3)
        if r is None or not r.ok or len(r.content) < 200:
            return []
        root = ET.fromstring(r.content)
        tag_low = root.tag.lower()

        if "feed" in tag_low:
            # Atom feed (e.g., The Conversation)
            ns = ""
            if root.tag.startswith("{"):
                ns = root.tag.split("}")[0] + "}"
            for entry in root.findall(f"{ns}entry")[:12]:
                title_el = entry.find(f"{ns}title")
                title = html.unescape((title_el.text or "").strip()) if title_el is not None else ""
                link = ""
                for l_el in entry.findall(f"{ns}link"):
                    rel = l_el.attrib.get("rel", "alternate")
                    if rel == "alternate" and l_el.attrib.get("href"):
                        link = l_el.attrib["href"]
                        break
                pub_el = entry.find(f"{ns}published")
                if pub_el is None:
                    pub_el = entry.find(f"{ns}updated")
                pub = (pub_el.text or "")[:10] if pub_el is not None else ""
                sum_el = entry.find(f"{ns}summary")
                if sum_el is None:
                    sum_el = entry.find(f"{ns}content")
                summary = _strip_tags(sum_el.text or "") if sum_el is not None else ""
                if title and link:
                    items.append({
                        "title": title,
                        "url": link.strip(),
                        "source": feed["name"],
                        "hint": feed["hint"],
                        "published": pub,
                        "rss_summary": summary[:400],
                    })
        else:
            # Standard RSS 2.0
            for item in root.findall(".//item")[:14]:
                title = html.unescape((item.findtext("title") or "").strip())
                link = (item.findtext("link") or "").strip()
                pub = (item.findtext("pubDate") or "").strip()
                desc = _strip_tags(item.findtext("description") or "")
                # Also capture content:encoded if present (great fallback for full text!)
                content_encoded = ""
                for child in item:
                    if child.tag.lower().endswith("encoded") and child.text:
                        content_encoded = child.text
                        break
                if title and link:
                    items.append({
                        "title": title,
                        "url": link,
                        "source": feed["name"],
                        "hint": feed["hint"],
                        "published": pub[:22],
                        "rss_summary": desc[:400],
                        "rss_content_html": content_encoded,
                    })
    except Exception as e:
        print(f"[fetcher] parse_feed ERR ({feed['name']}): {type(e).__name__}: {e}")
        return []

    # Filter out non-article URLs & non-IELTS political/sports headlines
    clean = []
    for it in items:
        u_low = it["url"].lower()
        t_low = it["title"].lower()
        if any(bad in u_low for bad in BAD_URL_PATTERNS):
            continue
        if any(k in t_low for k in ["quiz:", "podcast:", "live:", "watch:", "in pictures", "crossword", "letters:"]):
            continue
        if NON_IELTS_TITLE_RE.search(it["title"]):
            continue
        clean.append(it)
    return clean


def _extract_paragraphs_from_html(html_text: str, url: str = "") -> list:
    """Extract clean article paragraphs from raw HTML."""
    soup = BeautifulSoup(html_text, "lxml")

    # Remove noise containers
    for tag in soup.select(
        "script, style, noscript, iframe, nav, header, footer, aside, form, button, "
        "figure, figcaption, .caption, .ad, .advertisement, .newsletter, .related, "
        ".share, .social, .comments, .author-bio, .references, .promo, .aside"
    ):
        tag.decompose()

    # Try domain/semantic article body selectors first
    selectors = [
        "div[itemprop='articleBody']",
        "#story_text",
        "#text",
        "div.article-body-commercial-selector",
        "div.content-body",
        "div[data-component='text-block']",
        "article .entry-content",
        "article .article-body",
        "div.article__body",
        "article",
        "main",
    ]

    container = None
    best_p_count = 0
    for sel in selectors:
        found = soup.select(sel)
        if not found:
            continue
        if sel == "div[data-component='text-block']":
            # BBC uses multiple text-block divs
            p_tags = []
            for blk in found:
                p_tags.extend(blk.find_all("p"))
            if len(p_tags) >= 5:
                container = p_tags
                break
        else:
            cand = max(found, key=lambda el: len(el.find_all("p")))
            cnt = len(cand.find_all("p"))
            if cnt > best_p_count:
                best_p_count = cnt
                container = cand
            if cnt >= 6:
                break

    if container is None:
        p_tags = soup.find_all("p")
    elif isinstance(container, list):
        p_tags = container
    else:
        p_tags = container.find_all("p")

    paragraphs = []
    seen = set()
    for p in p_tags:
        txt = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
        # Fix spacing before punctuation
        txt = re.sub(r"\s+([.,;:!?])", r"\1", txt)
        if len(txt) < 55:
            continue
        if BOILERPLATE_RE.match(txt):
            continue
        if "guardian" in txt.lower() and ("fund" in txt.lower() or "support us" in txt.lower()):
            continue
        if "sign up for" in txt.lower() and "newsletter" in txt.lower():
            continue
        if txt in seen:
            continue
        seen.add(txt)
        paragraphs.append(txt)

    return paragraphs


def _trim_to_ielts_length(paragraphs: list, max_words: int = 1150):
    """Trim super-long essays to ideal IELTS passage length (~750–1,150 words) at paragraph boundary."""
    selected = []
    total = 0
    excerpted = False
    for p in paragraphs:
        wc = len(p.split())
        if total + wc > max_words and total >= 550:
            excerpted = True
            break
        selected.append(p)
        total += wc
    return selected, excerpted


def _fetch_and_analyze_candidate(cand: dict):
    """Download full article, extract clean prose, and run IELTS NLP analysis."""
    paragraphs = []
    # Prefer live page fetch for complete prose (resilient retry)
    try:
        r = _http_get(cand["url"], timeout=(10.0, 12.0), retries=3)
        if r is not None and r.ok and len(r.text) > 1500:
            paragraphs = _extract_paragraphs_from_html(r.text, cand["url"])
    except Exception:
        paragraphs = []

    # Fallback to RSS content:encoded if live page blocked or sparse
    if sum(len(p.split()) for p in paragraphs) < 280 and cand.get("rss_content_html"):
        paragraphs = _extract_paragraphs_from_html(cand["rss_content_html"], cand["url"])

    total_words = sum(len(p.split()) for p in paragraphs)
    if total_words < 280 or len(paragraphs) < 4:
        return None

    paragraphs, is_excerpt = _trim_to_ielts_length(paragraphs, max_words=1150)

    analysis = analyze_article(cand["title"], paragraphs, cand.get("hint", ""))
    if analysis["word_count"] < 260:
        return None

    aid = hashlib.md5(cand["url"].encode("utf-8")).hexdigest()[:12]
    lead = paragraphs[0][:210].rstrip() + ("..." if len(paragraphs[0]) > 210 else "")

    return {
        "id": aid,
        "title": cand["title"],
        "url": cand["url"],
        "source": cand["source"],
        "domain": urlparse(cand["url"]).netloc.replace("www.", ""),
        "published": cand.get("published", ""),
        "excerpt_summary": cand.get("rss_summary") or lead,
        "is_excerpt": is_excerpt,
        **analysis,
    }


def fetch_curated_articles(target_count: int = 10, exclude_urls: set = None) -> list:
    """
    Fetch live articles from all RSS feeds in parallel, extract & analyze candidates,
    and select `target_count` high-IELTS-value, topic-diverse articles.
    """
    exclude_urls = set(exclude_urls or [])

    # On Linux cloud servers (HF Spaces / Render), direct datacenter network handles 6 workers cleanly (~8s refresh!)
    # On Windows desktop behind local proxy, keep 2 workers to prevent proxy WinError 10053 resets
    pool_workers = 6 if os.name != "nt" else 2

    # 1. Fetch 8 diverse RSS feeds
    t_start = time.time()
    all_candidates = []
    # Always sample 8 diverse feeds across Guardian, BBC, ScienceDaily, Smithsonian, Aeon, Phys.org
    selected_feeds = list(RSS_FEEDS[:6]) + random.sample(RSS_FEEDS[6:], min(2, len(RSS_FEEDS) - 6))
    ex_feeds = concurrent.futures.ThreadPoolExecutor(max_workers=pool_workers)
    try:
        futs = [ex_feeds.submit(_parse_single_feed, feed) for feed in selected_feeds]
        for fut in concurrent.futures.as_completed(futs, timeout=55.0):
            try:
                all_candidates.extend(fut.result())
            except Exception as e:
                print(f"[fetcher] feed err: {e}")
    except concurrent.futures.TimeoutError:
        print(f"[fetcher] Stage 1 timeout at {time.time()-t_start:.1f}s with {len(all_candidates)} candidates")
    finally:
        ex_feeds.shutdown(wait=False, cancel_futures=True)
    print(f"[fetcher] Stage 1 done in {time.time()-t_start:.1f}s: {len(all_candidates)} raw candidates")

    # Deduplicate by URL & exclude already seen
    seen_urls = set()
    fresh_pool = []
    backup_pool = []
    for c in all_candidates:
        u = c["url"]
        if u in seen_urls:
            continue
        seen_urls.add(u)
        if u in exclude_urls:
            backup_pool.append(c)
        else:
            fresh_pool.append(c)

    # Shuffle within each source to ensure freshness across manual refreshes, then interleave by source
    by_source = {}
    for c in fresh_pool:
        by_source.setdefault(c["source"], []).append(c)
    for lst in by_source.values():
        random.shuffle(lst)

    interleaved = []
    max_len = max((len(v) for v in by_source.values()), default=0)
    for i in range(max_len):
        sources = list(by_source.keys())
        random.shuffle(sources)
        for src in sources:
            if i < len(by_source[src]):
                interleaved.append(by_source[src][i])

    # If fresh pool is small (after many manual refreshes in one day), append shuffled backup pool
    if len(interleaved) < target_count * 2:
        random.shuffle(backup_pool)
        interleaved.extend(backup_pool)

    # 2. Fetch & analyze candidates
    t_s2 = time.time()
    batch = interleaved[:18]
    analyzed = []
    ex_art = concurrent.futures.ThreadPoolExecutor(max_workers=pool_workers)
    try:
        futs = [ex_art.submit(_fetch_and_analyze_candidate, c) for c in batch]
        for fut in concurrent.futures.as_completed(futs, timeout=75.0):
            try:
                res = fut.result()
                if res:
                    analyzed.append(res)
                    # Stop early once we have 12 strong candidates so refresh finishes promptly
                    if len(analyzed) >= max(target_count + 2, 12):
                        break
            except Exception as e:
                print(f"[fetcher] cand err: {e}")
    except concurrent.futures.TimeoutError:
        print(f"[fetcher] Stage 2 timeout at {time.time()-t_s2:.1f}s with {len(analyzed)} analyzed")
    finally:
        ex_art.shutdown(wait=False, cancel_futures=True)
    print(f"[fetcher] Stage 2 done in {time.time()-t_s2:.1f}s: {len(analyzed)} analyzed articles")

    # If still fewer than target_count, try next batch
    if len(analyzed) < target_count and len(interleaved) > 18:
        batch2 = interleaved[18:30]
        ex_art2 = concurrent.futures.ThreadPoolExecutor(max_workers=pool_workers)
        try:
            futs = [ex_art2.submit(_fetch_and_analyze_candidate, c) for c in batch2]
            for fut in concurrent.futures.as_completed(futs, timeout=45.0):
                try:
                    res = fut.result()
                    if res:
                        analyzed.append(res)
                        if len(analyzed) >= target_count + 2:
                            break
                except Exception:
                    pass
        except concurrent.futures.TimeoutError:
            pass
        finally:
            ex_art2.shutdown(wait=False, cancel_futures=True)

    # 3. Curate `target_count` articles maximizing IELTS topic diversity, source diversity & vocab richness
    # Score each candidate by IELTS value (ideal length 550-1150 words + high IELTS vocab count + complex sentences)
    def ielts_quality(a):
        len_bonus = 20 if 500 <= a["word_count"] <= 1150 else 8
        return (
            a["ielts_unique_vocab"] * 1.6
            + a["ielts_density"] * 2.0
            + len(a["complex_sentences"]) * 4
            + len_bonus
        )

    analyzed.sort(key=ielts_quality, reverse=True)

    selected = []
    used_topics = {}
    used_sources = {}

    # Pass 1: pick highest-quality article from distinct topics first (max 1 per topic, max 2 per source)
    for a in analyzed:
        if len(selected) >= target_count:
            break
        tid = a["topic"]["id"]
        src = a["source"].split("·")[0].strip()
        if used_topics.get(tid, 0) == 0 and used_sources.get(src, 0) < 3:
            selected.append(a)
            used_topics[tid] = 1
            used_sources[src] = used_sources.get(src, 0) + 1

    # Pass 2: fill remaining slots up to target_count (max 2 per topic)
    selected_ids = {a["id"] for a in selected}
    for a in analyzed:
        if len(selected) >= target_count:
            break
        if a["id"] in selected_ids:
            continue
        tid = a["topic"]["id"]
        if used_topics.get(tid, 0) < 2:
            selected.append(a)
            selected_ids.add(a["id"])
            used_topics[tid] = used_topics.get(tid, 0) + 1

    # Pass 3: fill any remaining slots regardless of topic
    for a in analyzed:
        if len(selected) >= target_count:
            break
        if a["id"] in selected_ids:
            continue
        selected.append(a)
        selected_ids.add(a["id"])

    return selected[:target_count]


if __name__ == "__main__":
    t0 = time.time()
    arts = fetch_curated_articles(target_count=10)
    print(f"Fetched {len(arts)} curated IELTS articles in {time.time() - t0:.1f}s:")
    for i, a in enumerate(arts, 1):
        print(
            f"  {i:02d}. [{a['topic']['name']}] ({a['band']}, {a['word_count']}w, "
            f"{a['ielts_unique_vocab']} IELTS vocab, {len(a['complex_sentences'])} complex sents) "
            f"{a['source']} — {a['title'][:65]}"
        )
