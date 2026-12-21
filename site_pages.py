# -*- coding: utf-8 -*-
"""
Server-Side Rendered (SSR) original educational & compliance pages for YasiReading (yasireading.com).
Designed in the exact vivid, luminous, zero-red Apple editorial aesthetic for SEO & Google AdSense readiness.
"""

import html
import json
import os
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from exam_modes import CET_CHINA_CULTURE_ARTICLES
from ielts_nlp import analyze_article
from cover_service import get_curated_cover_for_slug

BJ_TZ = timezone(timedelta(hours=8))
SITE_DOMAIN = os.environ.get("SITE_DOMAIN", "https://yasireading.com").rstrip("/")
CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL", "qingdaomingliang@gmail.com")


def get_adsense_client_id() -> str:
    """Return configured Google AdSense client ID (e.g. 'ca-pub-1234567890123456') if set."""
    val = (os.environ.get("ADSENSE_CLIENT_ID") or "").strip()
    if val.lower().startswith("client="):
        val = val[7:].strip()
    if val and not val.startswith("ca-"):
        if val.startswith("pub-"):
            val = "ca-" + val
    return val


def adsense_head_tag() -> str:
    cid = get_adsense_client_id()
    if not cid:
        return "<!-- Google AdSense script will auto-inject here once ADSENSE_CLIENT_ID is set -->"
    safe = html.escape(cid, quote=True)
    return (
        f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={safe}" '
        f'crossorigin="anonymous"></script>'
    )


def get_ga_measurement_id() -> str:
    return (os.environ.get("GA_MEASUREMENT_ID") or "").strip()


def ga4_head_tag() -> str:
    gid = get_ga_measurement_id()
    if not gid:
        return "<!-- Optional GA4 tag auto-injects here when GA_MEASUREMENT_ID is set -->"
    safe = html.escape(gid, quote=True)
    return (
        f'<script async src="https://www.googletagmanager.com/gtag/js?id={safe}"></script>'
        f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
        f"gtag('js',new Date());gtag('config','{safe}');</script>"
    )


def render_robots_txt() -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        "Disallow: /analytics\n"
        f"Sitemap: {SITE_DOMAIN}/sitemap.xml\n"
    )


def render_ads_txt() -> str:
    cid = get_adsense_client_id()
    if cid:
        pub = cid[3:] if cid.startswith("ca-") else cid
        return f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n"
    return "# Configure ADSENSE_CLIENT_ID (e.g. ca-pub-xxxxxxxxxxxxxxxx) to auto-generate ads.txt\n"


def build_jsonld_script(obj) -> str:
    """Safely serialize Schema.org JSON-LD for Google Rich Results."""
    raw = json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>'


def homepage_seo_jsonld() -> str:
    """Structured data for homepage targeting 雅思, 雅思阅读, 四六级阅读, 考研英语阅读, 英语阅读, 外刊阅读."""
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "YasiReading 每日外刊精读与英语阅读训练营",
                "alternateName": ["YasiReading", "雅思阅读每日外刊", "免费外刊阅读网"],
                "url": f"{SITE_DOMAIN}/",
                "inLanguage": ["zh-CN", "en"],
                "description": "面向雅思阅读、大学四六级阅读、考研英语阅读与日常英语外刊阅读的免费在线精读平台，每日北京时间00:00自动更新10篇权威英文外刊，内置702组剑桥雅思同义词替换、真人朗读、4档难度调节与长难句拆解。",
            },
            {
                "@type": "WebApplication",
                "name": "YasiReading 免费英语外刊精读工作台",
                "url": f"{SITE_DOMAIN}/",
                "applicationCategory": "EducationalApplication",
                "operatingSystem": "Web",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CNY"},
                "featureList": [
                    "每日北京时间00:00自动更新10篇雅思/四六级/考研同源外刊阅读",
                    "702组剑桥雅思4-20阅读同义词替换与四六级/考研熟词僻义自动高亮",
                    "免费全文真人神经网络英音/美音朗读与任意单词点击发音",
                    "4档文章难度调节（外刊原版/雅思6.5/高中/初中）",
                    "Top 5 英语长难句主干提炼、意群断句与文末真题阅读理解自测",
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": "有没有免费的英语外刊阅读网站可以练雅思阅读、四六级阅读和考研英语阅读？",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "YasiReading（yasireading.com）是一款完全免费、免登录的在线英语外刊阅读与精读平台。网站按雅思A类阅读、雅思G类阅读、大学四六级阅读（含80%中国传统文化英语专题）与考研英语阅读四大频道，每日北京时间00:00自动更新10篇权威外刊，内置点词英音发音、全文真人朗读、4档难度调节和长难句拆解。",
                        },
                    },
                    {
                        "@type": "Question",
                        "name": "基础一般读不懂英文外刊怎么办？",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "在 YasiReading 精读任意外刊时，可以一键将文章难度从「外刊原版」调节为「雅思6.5」「高中」甚至「初中」难度，同时开篇会剧透本篇3个核心拦路词，支持点击单词即听真人发音与查看中文释义，循序渐进提升英语阅读速度。",
                        },
                    },
                    {
                        "@type": "Question",
                        "name": "雅思阅读同义词替换、四六级传统文化和考研熟词僻义怎么一起背？",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "平台内置702组剑桥雅思4-20同义词替换词典、四六级中国传统文化高频词库与考研英语熟词僻义总表。阅读外刊时系统会自动高亮对应考试的核心考点词，并可一键收藏进支持艾宾浩斯遗忘曲线复习的个人生词本。",
                        },
                    },
                ],
            },
        ],
    }
    return build_jsonld_script(graph)


def build_ssr_daily_digest(articles: list) -> str:
    """Server-rendered semantic list of today's curated titles for Googlebot indexing inside <noscript>."""
    if not articles:
        return ""
    lis = []
    for a in articles[:10]:
        t = html.escape(a.get("title") or "")
        hook = html.escape(a.get("cn_hook") or "")
        src = html.escape(a.get("source") or "")
        topic = html.escape((a.get("topic") or {}).get("name") or "")
        if t:
            lis.append(f"<li><strong>{t}</strong>（{topic} · {src}）{(' — ' + hook) if hook else ''}</li>")
    if not lis:
        return ""
    return "<h2>今日精选 10 篇免费英文外刊阅读目录</h2><ul>" + "".join(lis) + "</ul>"


def render_sitemap_xml() -> str:
    today = datetime.now(BJ_TZ).strftime("%Y-%m-%d")
    urls = [
        ("/", "daily", "1.0"),
        ("/waikan", "daily", "0.98"),
        ("/english-reading", "weekly", "0.96"),
        ("/synonyms", "weekly", "0.96"),
        ("/cet", "weekly", "0.96"),
        ("/kaoyan", "weekly", "0.96"),
        ("/ielts-g", "weekly", "0.92"),
        ("/articles", "weekly", "0.95"),
        ("/guides", "weekly", "0.92"),
        ("/about", "monthly", "0.70"),
        ("/privacy", "monthly", "0.60"),
        ("/disclaimer", "monthly", "0.60"),
        ("/contact", "monthly", "0.60"),
    ]
    for a in CET_CHINA_CULTURE_ARTICLES:
        slug = a["url"].rsplit("/", 1)[-1]
        urls.append((f"/article/{slug}", "monthly", "0.88"))
    items = []
    for path, freq, prio in urls:
        loc = f"{SITE_DOMAIN}{path}"
        items.append(
            f"  <url>\n"
            f"    <loc>{html.escape(loc)}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            f"  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(items)
        + "\n</urlset>\n"
    )


_SHARED_CSS = """
:root {
  --bg-mesh: linear-gradient(135deg, #EEF2FF 0%, #F8FAFC 46%, #ECFEFF 100%);
  --surface: #FFFFFF;
  --well: #F1F5F9;
  --hairline: rgba(15, 23, 42, 0.09);
  --text: #0F172A;
  --text-sec: #475569;
  --text-muted: #64748B;
  --accent: #2563EB;
  --accent-grad: linear-gradient(135deg, #1D4ED8 0%, #2563EB 52%, #06B6D4 100%);
  --emerald: #059669;
  --emerald-soft: rgba(5, 150, 105, 0.12);
  --violet: #7C3AED;
  --violet-soft: rgba(124, 58, 237, 0.12);
  --amber: #B45309;
  --amber-soft: rgba(245, 158, 11, 0.14);
  --topbar-bg: linear-gradient(100deg, #0F172A 0%, #1E293B 50%, #1E1B4B 100%);
  --font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "PingFang SC", "Segoe UI", "Microsoft YaHei", sans-serif;
  --font-serif: "New York", "Iowan Old Style", Georgia, "Songti SC", "Microsoft YaHei", serif;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  font-family: var(--font-sans);
  background: var(--bg-mesh);
  color: var(--text);
  -webkit-font-smoothing: antialiased;
  min-height: 100vh;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }

.sp-topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  background: var(--topbar-bg);
  color: #F8FAFC;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  padding: 0 24px;
  height: 58px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.sp-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #FFFFFF;
  font-weight: 800;
  font-size: 16px;
  letter-spacing: -0.02em;
  text-decoration: none !important;
}
.sp-logo-img {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  object-fit: cover;
  display: block;
  flex-shrink: 0;
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.35), 0 0 0 1px rgba(255, 255, 255, 0.14);
}
.sp-nav {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.sp-nav a {
  color: #CBD5E1;
  font-size: 13.5px;
  font-weight: 600;
  padding: 7px 14px;
  border-radius: 999px;
  transition: all 0.16s ease;
  text-decoration: none;
}
.sp-nav a:hover {
  color: #FFFFFF;
  background: rgba(255, 255, 255, 0.1);
}
.sp-nav a.active {
  color: #FFFFFF;
  background: linear-gradient(135deg, #2563EB 0%, #06B6D4 100%);
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
}

.sp-wrap {
  max-width: 1060px;
  margin: 0 auto;
  padding: 28px 20px 64px;
}
.sp-hero {
  border-radius: 22px;
  padding: 34px 36px;
  color: #FFFFFF;
  background: var(--accent-grad);
  box-shadow: 0 18px 42px rgba(29, 78, 216, 0.22);
  margin-bottom: 24px;
  position: relative;
  overflow: hidden;
}
.sp-hero.emerald {
  background: linear-gradient(135deg, #047857 0%, #0D9488 52%, #06B6D4 100%);
  box-shadow: 0 18px 42px rgba(13, 148, 136, 0.22);
}
.sp-hero.violet {
  background: linear-gradient(135deg, #4338CA 0%, #6366F1 52%, #0EA5E9 100%);
  box-shadow: 0 18px 42px rgba(79, 70, 229, 0.22);
}
.sp-hero-kicker {
  display: inline-block;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.04em;
  padding: 4px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.18);
  margin-bottom: 12px;
}
.sp-hero h1 {
  margin: 0 0 10px;
  font-size: 30px;
  line-height: 1.25;
  letter-spacing: -0.02em;
}
.sp-hero p {
  margin: 0;
  font-size: 15px;
  line-height: 1.7;
  color: rgba(255, 255, 255, 0.92);
  max-width: 780px;
}
.sp-hero.has-cover {
  min-height: 256px;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
}
.sp-hero-cover-img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  z-index: 0;
}
.sp-hero-cover-scrim {
  position: absolute;
  inset: 0;
  z-index: 1;
  background: linear-gradient(108deg, rgba(6, 44, 38, 0.90) 0%, rgba(15, 118, 110, 0.62) 52%, rgba(2, 132, 199, 0.24) 100%);
}
.sp-hero > *:not(.sp-hero-cover-img):not(.sp-hero-cover-scrim) {
  position: relative;
  z-index: 2;
}
.sp-art-card {
  background: #FFFFFF;
  border: 1px solid var(--hairline);
  border-radius: 16px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
  transition: transform 0.16s ease, box-shadow 0.16s ease, border-color 0.16s ease;
}
.sp-art-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 12px 28px rgba(15, 23, 42, 0.10);
  border-color: rgba(13, 148, 136, 0.35);
}
.sp-art-thumb {
  width: 100%;
  aspect-ratio: 2 / 1;
  object-fit: cover;
  display: block;
  background: linear-gradient(135deg, #047857 0%, #0D9488 55%, #0284C7 100%);
}
.sp-art-body {
  padding: 16px 18px 18px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  flex: 1;
  gap: 10px;
}

.sp-card {
  background: var(--surface);
  border: 1px solid var(--hairline);
  border-radius: 18px;
  padding: 26px 30px;
  box-shadow: 0 8px 26px rgba(15, 23, 42, 0.05);
  margin-bottom: 20px;
}
.sp-card h2 {
  margin: 0 0 12px;
  font-size: 20px;
  color: var(--text);
  letter-spacing: -0.015em;
}
.sp-card h3 {
  margin: 20px 0 8px;
  font-size: 16.5px;
  color: #1E3A8A;
}
.sp-card p, .sp-card li {
  font-size: 15px;
  line-height: 1.8;
  color: var(--text-sec);
}
.sp-card ul, .sp-card ol {
  padding-left: 22px;
  margin: 8px 0 14px;
}
.sp-grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 16px;
}
.sp-pill-box {
  background: var(--well);
  border: 1px solid var(--hairline);
  border-radius: 14px;
  padding: 16px 18px;
}
.sp-pill-box > strong {
  display: block;
  color: var(--text);
  font-size: 15px;
  margin-bottom: 6px;
}
.sp-table {
  width: 100%;
  border-collapse: collapse;
  margin: 12px 0;
  font-size: 14px;
}
.sp-table th, .sp-table td {
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid var(--hairline);
}
.sp-table th {
  background: #F8FAFC;
  color: var(--text);
  font-weight: 700;
}

/* Synonym Dictionary Controls & Cards */
.syn-controls {
  position: sticky;
  top: 66px;
  z-index: 20;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(14px);
  border: 1px solid var(--hairline);
  border-radius: 16px;
  padding: 14px 16px;
  margin-bottom: 20px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.syn-search-row {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}
.syn-search {
  flex: 1;
  min-width: 220px;
  padding: 10px 14px;
  border-radius: 11px;
  border: 1px solid rgba(15, 23, 42, 0.14);
  font-size: 14.5px;
  outline: none;
  background: #FFFFFF;
}
.syn-search:focus {
  border-color: #2563EB;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
}
.syn-count {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-muted);
}
.syn-parts {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.syn-part-btn {
  border: 1px solid var(--hairline);
  background: var(--well);
  color: var(--text-sec);
  font-size: 13px;
  font-weight: 600;
  padding: 6px 13px;
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.syn-part-btn:hover { background: #E2E8F0; color: var(--text); }
.syn-part-btn.active {
  background: linear-gradient(135deg, #2563EB, #06B6D4);
  color: #FFFFFF;
  border-color: transparent;
}
.syn-sec-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin: 26px 0 12px;
  padding-bottom: 8px;
  border-bottom: 2px solid rgba(37, 99, 235, 0.18);
}
.syn-sec-head h2 {
  margin: 0;
  font-size: 18px;
  color: #0F172A;
}
.syn-sec-part {
  font-size: 12px;
  font-weight: 700;
  color: #2563EB;
  background: rgba(37, 99, 235, 0.1);
  padding: 3px 10px;
  border-radius: 999px;
}
.syn-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
  gap: 12px;
}
.syn-item {
  background: #FFFFFF;
  border: 1px solid var(--hairline);
  border-radius: 14px;
  padding: 14px 16px;
  box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
  transition: transform 0.14s ease, border-color 0.14s ease;
}
.syn-item:hover {
  transform: translateY(-1px);
  border-color: rgba(37, 99, 235, 0.35);
}
.syn-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.syn-hw {
  font-size: 16px;
  font-weight: 800;
  color: #1D4ED8;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.syn-hw:hover { color: #0284C7; }
.syn-tag {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--emerald-soft);
  color: var(--emerald);
  white-space: nowrap;
}
.syn-tag.hot {
  background: var(--amber-soft);
  color: var(--amber);
}
.syn-cn {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 6px;
}
.syn-list {
  font-size: 13.5px;
  line-height: 1.6;
  color: var(--text-sec);
  background: #F8FAFC;
  border-radius: 9px;
  padding: 7px 10px;
  border-left: 3px solid #0EA5E9;
}
.syn-note {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-muted);
}

.sp-footer {
  margin-top: 42px;
  padding-top: 22px;
  border-top: 1px solid var(--hairline);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
  color: var(--text-muted);
}
.sp-footer-links {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}
.sp-footer-links a {
  color: var(--text-sec);
  font-weight: 500;
}
.sp-footer-links a:hover { color: var(--accent); }

@media (max-width: 720px) {
  .sp-topbar { padding: 0 12px; height: auto; min-height: 56px; flex-wrap: wrap; padding-top: 8px; padding-bottom: 8px; }
  .sp-hero { padding: 24px 20px; }
  .sp-hero h1 { font-size: 23px; }
  .sp-card { padding: 20px 18px; }
}
"""


def _render_shell(
    title: str,
    description: str,
    canonical_path: str,
    active_nav: str,
    body_html: str,
    extra_script: str = "",
    og_image: str = "",
    extra_head: str = "",
) -> str:
    canonical = f"{SITE_DOMAIN}{canonical_path}"
    og_img_tag = (
        f'\n  <meta property="og:image" content="{html.escape(og_image, quote=True)}" />'
        if og_image
        else ""
    )
    nav_items = [
        ("/", "每日精读", "home"),
        ("/waikan", "外刊阅读", "waikan"),
        ("/english-reading", "英语阅读", "english_reading"),
        ("/synonyms", "雅思阅读词库", "synonyms"),
        ("/cet", "四六级阅读", "cet"),
        ("/kaoyan", "考研英语阅读", "kaoyan"),
        ("/articles", "传统文化精选", "articles"),
        ("/guides", "攻略", "guides"),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{label}</a>'
        for href, label, key in nav_items
    )
    year = datetime.now(BJ_TZ).year
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}" />
  <link rel="canonical" href="{html.escape(canonical, quote=True)}" />
  <meta property="og:title" content="{html.escape(title, quote=True)}" />
  <meta property="og:description" content="{html.escape(description, quote=True)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{html.escape(canonical, quote=True)}" />{og_img_tag}
  <link rel="icon" href="/favicon.ico" sizes="any" />
  <link rel="icon" type="image/png" sizes="32x32" href="/static/favicon-32.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="/static/apple-touch-icon.png" />
  {adsense_head_tag()}
  {ga4_head_tag()}
  {extra_head}
  <style>{_SHARED_CSS}</style>
</head>
<body>
  <header class="sp-topbar">
    <a class="sp-brand" href="/">
      <img class="sp-logo-img" src="/static/brand-icon.png" alt="YasiReading" />
      <span>YasiReading</span>
    </a>
    <nav class="sp-nav" aria-label="主导航">
      {nav_html}
    </nav>
  </header>

  <main class="sp-wrap">
    {body_html}

    <footer class="sp-footer">
      <div>© {year} YasiReading (yasireading.com) · 雅思每日精选外刊精读与真题同义词库</div>
      <div class="sp-footer-links">
        <a href="/">每日 10 篇外刊精读</a>
        <a href="/waikan">免费外刊阅读网站</a>
        <a href="/english-reading">英语阅读在线练习</a>
        <a href="/synonyms">雅思阅读同义词库</a>
        <a href="/ielts-g">雅思G类阅读词库</a>
        <a href="/cet">四六级阅读与传统文化</a>
        <a href="/kaoyan">考研英语阅读熟词僻义</a>
        <a href="/articles">中国传统文化英文精读</a>
        <a href="/guides">阅读提分攻略</a>
        <a href="/about">关于本站</a>
        <a href="/privacy">隐私政策</a>
        <a href="/disclaimer">版权来源</a>
        <a href="/contact">联系我们</a>
      </div>
    </footer>
  </main>
  {extra_script}
</body>
</html>"""


def render_synonyms_page(lexicon: dict) -> str:
    """Render full searchable 702-cluster IELTS Reading Synonym Dictionary (SSR for SEO + AdSense)."""
    clusters_dict = lexicon.get("clusters", {})
    clusters = sorted(clusters_dict.values(), key=lambda c: int(c.get("id", 0)))

    parts_seen = OrderedDict()
    grouped = OrderedDict()
    for c in clusters:
        part = c.get("part") or "核心词汇"
        sec = c.get("section") or "高频替换"
        parts_seen[part] = parts_seen.get(part, 0) + 1
        key = (part, sec)
        grouped.setdefault(key, []).append(c)

    part_btns = ['<button class="syn-part-btn active" data-part="ALL">全部 (' + str(len(clusters)) + '组)</button>']
    for p, cnt in parts_seen.items():
        part_btns.append(
            f'<button class="syn-part-btn" data-part="{html.escape(p, quote=True)}">{html.escape(p)} ({cnt})</button>'
        )

    sections_html = []
    for (part, sec), items in grouped.items():
        cards = []
        for c in items:
            hw = c.get("headword", "")
            cn = c.get("cn", "")
            syns = c.get("synonyms", "")
            tag = c.get("tag", "")
            note = c.get("note", "")
            freq = int(c.get("freq", 2))
            is_hot = freq >= 3
            search_blob = f"{hw} {cn} {syns} {note} {part} {sec}".lower()
            cards.append(
                f'<article class="syn-item" data-part="{html.escape(part, quote=True)}" data-q="{html.escape(search_blob, quote=True)}">'
                f'  <div class="syn-top">'
                f'    <span class="syn-hw" data-speak="{html.escape(hw, quote=True)}" title="点击朗读发音">🔊 {html.escape(hw)}</span>'
                f'    <span class="syn-tag {"hot" if is_hot else ""}">{html.escape(tag or ("高频必考" if is_hot else "常考替换"))}</span>'
                f'  </div>'
                f'  <div class="syn-cn">{html.escape(cn)}</div>'
                f'  <div class="syn-list">{html.escape(syns)}</div>'
                + (f'  <div class="syn-note">考点提示：{html.escape(note)}</div>' if note else "")
                + "</article>"
            )
        sections_html.append(
            f'<section class="syn-section" data-part="{html.escape(part, quote=True)}">'
            f'  <div class="syn-sec-head">'
            f'    <h2>{html.escape(sec)}</h2>'
            f'    <span class="syn-sec-part">{html.escape(part)} · {len(items)} 组</span>'
            f'  </div>'
            f'  <div class="syn-grid">{"".join(cards)}</div>'
            f'</section>'
        )

    body = f"""
    <section class="sp-hero">
      <span class="sp-hero-kicker">剑桥雅思 4–20 真题 · 机经高频同义替换原创总库</span>
      <h1>雅思阅读同义词替换全集（{len(clusters)} 组完整版）</h1>
      <p>雅思阅读 80% 的得分关键在于识别「题干词」与「原文词」的同义替换（Paraphrasing）。本词库按高频词性与 10 大真题话题系统分类，共收录 {len(clusters)} 组核心词簇、4,300+ 学术替换表达，支持中英文实时检索与点击发音，助你彻底告别做题定位慢、同义转换卡壳。</p>
    </section>

    <div class="syn-controls">
      <div class="syn-search-row">
        <input id="synSearch" class="syn-search" type="search" placeholder="输入任意英文词或中文释义快速定位，例如：accelerate / 减少 / 原因 / mitigate…" />
        <span class="syn-count" id="synCount">当前显示 {len(clusters)} 组词簇</span>
      </div>
      <div class="syn-parts" id="synParts">
        {"".join(part_btns)}
      </div>
    </div>

    <div id="synCatalog">
      {"".join(sections_html)}
    </div>
    """

    script = """
    <script>
    (function(){
      const input = document.getElementById('synSearch');
      const countEl = document.getElementById('synCount');
      const btns = Array.from(document.querySelectorAll('.syn-part-btn'));
      const sections = Array.from(document.querySelectorAll('.syn-section'));
      const items = Array.from(document.querySelectorAll('.syn-item'));
      let curPart = 'ALL';

      function applyFilter() {
        const q = (input.value || '').trim().toLowerCase();
        let shown = 0;
        sections.forEach(sec => {
          const secPart = sec.dataset.part;
          const partOk = (curPart === 'ALL' || secPart === curPart);
          if (!partOk) { sec.style.display = 'none'; return; }
          let secVisible = 0;
          sec.querySelectorAll('.syn-item').forEach(el => {
            const match = !q || el.dataset.q.includes(q);
            el.style.display = match ? '' : 'none';
            if (match) { secVisible++; shown++; }
          });
          sec.style.display = secVisible > 0 ? '' : 'none';
        });
        countEl.textContent = '当前显示 ' + shown + ' 组词簇';
      }

      input.addEventListener('input', applyFilter);
      btns.forEach(btn => {
        btn.addEventListener('click', () => {
          curPart = btn.dataset.part;
          btns.forEach(b => b.classList.toggle('active', b === btn));
          applyFilter();
        });
      });

      const synAudio = new Audio();
      document.getElementById('synCatalog').addEventListener('click', (e) => {
        const hw = e.target.closest('[data-speak]');
        if (!hw) return;
        const raw = hw.dataset.speak.replace(/\\(.*?\\)/g, '').split('/')[0].trim();
        if (!raw) return;
        const fallbackTTS = () => {
          if (!('speechSynthesis' in window)) return;
          const u = new SpeechSynthesisUtterance(raw);
          u.lang = 'en-GB';
          u.rate = 0.94;
          window.speechSynthesis.speak(u);
        };
        synAudio.pause();
        synAudio.currentTime = 0;
        synAudio.onerror = fallbackTTS;
        synAudio.src = '/api/tts?word=' + encodeURIComponent(raw) + '&accent=uk';
        const p = synAudio.play();
        if (p && p.catch) p.catch(fallbackTTS);
      });
    })();
    </script>
    """
    faq_ld = build_jsonld_script({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "雅思阅读同义词替换有多少组？怎么背最有效？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "YasiReading 收录了剑桥雅思 4-20 真题与机经最高频的 702 组雅思阅读同义词替换词簇（4300+ 学术表达）。建议先按高频动作、趋势变化、因果逻辑等模块刷一遍，再在首页每日 10 篇雅思同源外刊中结合真语境点击发音与遮挡自测。",
                },
            },
            {
                "@type": "Question",
                "name": "雅思阅读做不完、速度慢怎么提速？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "雅思阅读 7.5 分要求达到 200-240 WPM 扫读节奏。每天坚持精读 1-2 篇同源外刊，使用本平台的意群斜杠断句和主干提炼训练长难句抓主干能力，并开启计时器记录 WPM 提速曲线。",
                },
            },
        ],
    })
    return _render_shell(
        title="雅思阅读同义词替换全集（702组剑桥雅思4-20真题词库）— YasiReading",
        description="雅思阅读7.5+必备：完整收录剑桥雅思4-20真题与机经高频702组雅思阅读同义词替换、4300+学术表达，支持中英文实时检索与真人英音发音，配合每日雅思外刊精读免费提分。",
        canonical_path="/synonyms",
        active_nav="synonyms",
        body_html=body,
        extra_script=script,
        extra_head=faq_ld,
    )


def render_guides_page() -> str:
    body = """
    <section class="sp-hero emerald">
      <span class="sp-hero-kicker">YasiReading 原创备考方法论 · 提分实战指南</span>
      <h1>雅思阅读 7.5+ 提速精读与长难句破局指南</h1>
      <p>为什么背了很多单词，做雅思阅读依然读不完、选不对？核心瓶颈在于三件事：<strong>有效阅读语速（WPM）不够</strong>、<strong>遇到 35 词以上的学术长难句回读卡壳</strong>，以及<strong>对同义替换不够敏感</strong>。本文提供一套可直接落地的 30 天精读训练法。</p>
    </section>

    <article class="sp-card">
      <h2>一、雅思阅读语速（WPM）基准与 60 分钟时间分配</h2>
      <p>雅思学术类阅读（Academic Reading）共 3 篇文章、总字数约 2,500–2,800 词，需在 60 分钟内完成阅读、定位、同义转换与 40 道题填涂。建议在 <a href="/">YasiReading 每日精读页面</a> 开启内置计时器，持续追踪自己的真实 WPM（Words Per Minute）：</p>
      <table class="sp-table">
        <thead>
          <tr><th>目标分数</th><th>有效精读语速</th><th>三篇时间建议（P1 / P2 / P3）</th><th>核心训练重点</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>6.5 分基准</strong></td><td>160–200 WPM</td><td>17 分钟 / 20 分钟 / 23 分钟</td><td>消灭基础高频词卡壳，稳拿 P1 填空与判断题</td></tr>
          <tr><td><strong>7.5 分黄金线</strong></td><td>200–240 WPM</td><td>15 分钟 / 20 分钟 / 25 分钟</td><td>熟练掌握 702 组同义替换，一眼抓出长难句主谓宾</td></tr>
          <tr><td><strong>8.5+ 高分冲刺</strong></td><td>240+ WPM</td><td>13 分钟 / 18 分钟 / 24 分钟 + 5 分钟复查</td><td>快速识别作者隐含态度、反证逻辑与段落信息配对</td></tr>
        </tbody>
      </table>
    </article>

    <article class="sp-card">
      <h2>二、雅思阅读 5 大高频长难句结构拆解心法</h2>
      <p>考官喜欢在出题句中故意拉长主语和谓语的距离，制造阅读障碍。掌握「先找主干、再切意群」的 5 步法，读长句不再从头回读：</p>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>1. 双逗号插入语 / 同位语隔断</strong>
          <p style="margin:0;">结构：<code>主语 , [解释/同位语] , 谓语动词</code>。<br/>技巧：第一遍扫读直接跳过双逗号中间的补充信息，先把主语和谓语连起来读懂核心动作，若题目考细节再回看括号/逗号内部。</p>
        </div>
        <div class="sp-pill-box">
          <strong>2. 非谓语动词（-ing / -ed）后置定语与状语</strong>
          <p style="margin:0;">结构：<code>名词 + conducted / triggered / facing ...</code>。<br/>技巧：看到动词过去分词（-ed）紧跟名词且没有 be 动词，切勿误当成主句谓语！它是修饰前面名词的定语，真正的主句谓语还在后面。</p>
        </div>
        <div class="sp-pill-box">
          <strong>3. 多重定语从句与介词 + which</strong>
          <p style="margin:0;">结构：<code>... in which / by which / whereby ...</code>。<br/>技巧：遇到 <code>which / that / whereby</code> 在脑中自动画斜杠 <code>/</code> 顺译为「在这里 / 通过这种方式」，避免把整个从句倒着翻成中文导致大脑内存溢出。</p>
        </div>
        <div class="sp-pill-box">
          <strong>4. 让步转折结构（Although / While / Whereas）</strong>
          <p style="margin:0;">结构：<code>While A..., B...</code>。<br/>技巧：雅思判断题与选择题最高频考点！让步从句（A）往往是旧观点或次要事实，主句（B）才是作者真正强调的结论或反转。</p>
        </div>
      </div>
      <h3>实战例句意群断句演示</h3>
      <p style="background:#F8FAFC; padding:14px 16px; border-radius:12px; border-left:4px solid #2563EB; font-family:var(--font-serif); color:#0F172A;">
        <strong>原句：</strong>Researchers studying coastal ecosystems / have found that rising ocean temperatures, / combined with agricultural runoff, / significantly accelerate the degradation / of coral reefs worldwide.<br/>
        <strong>主干提取：</strong>Researchers have found that rising ocean temperatures accelerate the degradation of coral reefs.<br/>
        <strong>雅思同义替换考点：</strong><code>significantly accelerate</code> → <code>speed up dramatically</code>；<code>degradation</code> → <code>deterioration / decline</code>。
      </p>
    </article>

    <article class="sp-card">
      <h2>三、四大高频题型避坑与秒杀策略</h2>
      <ul>
        <li><strong>True / False / Not Given（判断题）：</strong>严格区分 <code>FALSE</code>（原文与题干存在明确逻辑矛盾，如“增加 vs 减少”、“唯一原因 vs 部分原因”）与 <code>NOT GIVEN</code>（原文未提及比较关系、未提及因果关系或完全无相关信息），切忌代入常识脑补。</li>
        <li><strong>List of Headings（段落标题配对）：</strong>优先精读每段的<strong>首句、第二句（转折句）与尾句</strong>，尤其留意 <code>However / Yet / In contrast / Surprisingly</code> 之后的观点反转，80% 的段落主旨藏在这里。</li>
        <li><strong>Summary / 填空题：</strong>动笔回原文定位前，先根据空格前后的介词、冠词和动词<strong>预判词性（名词单复数 / 形容词 / 动词）</strong>，再盯住原文的同义替换词（如题干 <code>lack of</code> 对应原文 <code>shortage / scarcity</code>）。</li>
        <li><strong>Matching Information（段落信息匹配）：</strong>属于乱序高难题，建议放在本篇最后做——做完其他顺序题后你已通读全文，再回头做段落匹配命中率与速度都会翻倍。</li>
      </ul>
    </article>

    <article class="sp-card">
      <h2>四、30 天 YasiReading 每日精读打卡路线图</h2>
      <ol>
        <li><strong>第 1–10 天（筑基期 · 降难顺读）：</strong>每天打开 <a href="/">每日 10 篇外刊</a> 精选 2–3 篇。若原文生词过多，先切换到<strong>「高中」或「雅思 6.5」难度挡位</strong>顺畅读完大意，再切回「原版」对照精读，顺手把生词加入个人生词本。</li>
        <li><strong>第 11–20 天（提速期 · 同义替换敏感度）：</strong>开启右侧「同义词」面板的遮挡自测模式，每篇精读完花 3 分钟过一遍文章命中的雅思考点词，配合 <a href="/synonyms">702 组同义词典</a> 按话题集中背诵。</li>
        <li><strong>第 21–30 天（冲刺期 · 限时与长难句）：</strong>每篇文章严格开启计时器，目标将精读语速稳定推升至 <strong>210+ WPM</strong>；每天精拆右侧自动提取的 5 句 Top 长难句，做到看到复杂学术句不再回头重读。</li>
      </ol>
    </article>
    """
    return _render_shell(
        title="雅思阅读7.5+提速精读与长难句拆解指南 — YasiReading",
        description="系统讲解雅思阅读WPM语速标准、5大长难句主干拆解技巧、T/F/NG与段落标题配对策略，以及30天外刊精读提分训练计划。",
        canonical_path="/guides",
        active_nav="guides",
        body_html=body,
    )


def render_about_page() -> str:
    body = f"""
    <section class="sp-hero violet">
      <span class="sp-hero-kicker">ABOUT YASIREADING · 关于本站</span>
      <h1>打造更纯粹、更高效的雅思每日外刊精读工具</h1>
      <p>YasiReading（yasireading.com）是一个面向雅思及学术英语学习者的免费在线精读平台。我们致力于将权威国际科学人文外刊、剑桥真题高频同义词库与智能长难句拆解融为一体，让备考者每天打开浏览器即可沉浸式练阅读、提语速。</p>
    </section>

    <article class="sp-card">
      <h2>我们解决什么问题？</h2>
      <p>许多雅思考生在刷完剑桥真题后，常常面临「没有贴合真题话题的新鲜阅读素材」、「直接读外刊生词太多容易劝退」、「读完一遍不知道考官会从哪句话出同义替换」三大痛点。YasiReading 围绕真实雅思考试规律，构建了五大核心能力：</p>
      <ul>
        <li><strong>每日北京时间 00:00 自动更新 10 篇外刊：</strong>精选覆盖自然生态、前沿科技、医疗心理、历史考古、教育语言、艺术文化、商业经济等 10 大雅思阅读高频话题的学术英文文章。</li>
        <li><strong>702 组雅思真题同义词自动高亮与词典：</strong>内置源自剑桥雅思 4–20 真题与机经的 702 组同义词簇，在文章正文中自动识别考点词，并提供完整的 <a href="/synonyms">在线同义词替换词典</a> 供系统背诵。</li>
        <li><strong>一键点击发音与 4 档难度阶梯：</strong>支持点击任意英文单词即刻朗读与中英释义查询；针对不同基础学习者提供「原版 / 雅思 6.5 / 高中 / 初中」四档可读性改写，循序渐进过渡到外刊原版。</li>
        <li><strong>Top 5 长难句智能拆解与 WPM 语速计时：</strong>自动提取每篇最难的 5 句学术长难句，标注主干、从句结构与意群断句，并结合计时器量化你的真实阅读语速。</li>
        <li><strong>极简零打扰与隐私优先设计：</strong>无需强制注册登录，您的生词本、阅读打卡记录与语速战绩均安全保存在您自己的浏览器本地，开箱即用。</li>
      </ul>
    </article>

    <article class="sp-card">
      <h2>联系与反馈</h2>
      <p>本站由独立英语学习工具开发者持续维护与优化。如果您在使用过程中发现词库释义勘误、功能建议，或有任何合作与版权相关事宜，欢迎随时发送邮件至：<a href="mailto:{html.escape(CONTACT_EMAIL)}">{html.escape(CONTACT_EMAIL)}</a>，或访问 <a href="/contact">联系我们页面</a>。</p>
    </article>
    """
    return _render_shell(
        title="关于我们 — YasiReading 雅思每日精读训练营",
        description="了解 YasiReading（yasireading.com）的产品理念：每日自动更新10篇雅思话题权威外刊、702组剑桥真题同义词高亮、长难句拆解与4档难度调节。",
        canonical_path="/about",
        active_nav="about",
        body_html=body,
    )


def render_privacy_page() -> str:
    today = datetime.now(BJ_TZ).strftime("%Y年%m月%d日")
    body = f"""
    <section class="sp-hero">
      <span class="sp-hero-kicker">PRIVACY POLICY · 隐私保护承诺</span>
      <h1>隐私政策（Privacy Policy）</h1>
      <p>最后更新日期：{today} · 适用域名：yasireading.com。我们高度重视您的个人隐私与数据安全，请在使用本站前仔细阅读本政策。</p>
    </section>

    <article class="sp-card">
      <h2>1. 我们收集的信息与本地存储机制</h2>
      <p>YasiReading 无需您注册账号或提交姓名、手机号、身份证号等敏感个人信息即可免费使用全部精读功能。</p>
      <ul>
        <li><strong>浏览器本地存储（localStorage）：</strong>您的「我的生词本」、阅读完成记录、WPM 语速统计、字号与视觉主题偏好仅保存在您当前设备的浏览器本地，不会上传或与其他用户共享。您可以随时通过浏览器清除站点数据将其彻底删除。</li>
        <li><strong>标准访问日志：</strong>为保障服务器稳定运行、防范恶意爬虫与统计基础访问健康度，服务器可能会记录匿名的常规技术信息（如访问时间、请求路径、浏览器类型与状态码）。</li>
      </ul>

      <h2>2. Cookie 与 Google AdSense 第三方广告服务声明</h2>
      <p>为了维持本站的免费运营、服务器维护与内容持续更新，本站可能会接入 <strong>Google AdSense</strong> 等第三方广告服务商展示相关广告：</p>
      <ul>
        <li>第三方供应商（包括 Google）会使用 Cookie 根据您此前对本网站或其他网站的访问记录来投放广告。</li>
        <li>Google 使用广告 Cookie 可使其自身及其合作伙伴根据您对本网站和/或互联网上其他网站的访问情况向您投放个性化广告。</li>
        <li><strong>如何选择退出个性化广告：</strong>您可以随时访问 <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener noreferrer">Google 广告设置（Ads Settings）</a> 选择停用个性化广告，也可以访问 <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener noreferrer">www.aboutads.info</a> 管理第三方供应商用于个性化广告的 Cookie。</li>
        <li>有关 Google 如何在合作伙伴网站上使用数据的更多详情，请参阅 <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener noreferrer">Google 隐私权和条款</a>。</li>
      </ul>

      <h2>3. 第三方外部链接与词典接口</h2>
      <p>本站每日精选文章均附带指向原始权威外刊网站的外部链接（如 The Guardian、ScienceDaily、Smithsonian Magazine、BBC、Aeon、Phys.org 等），并提供在线单词查询与翻译功能。当您点击外部链接跳转至第三方网站时，将适用对应第三方网站的隐私政策，本站无法控制第三方网站的内容与隐私实践。</p>

      <h2>4. 政策更新与联系方式</h2>
      <p>我们可能会随业务调整或法律法规变化适时修订本隐私政策，修订后的版本将在本页面公布并即时生效。如您对本隐私政策有任何疑问，请通过邮箱联系我们：<a href="mailto:{html.escape(CONTACT_EMAIL)}">{html.escape(CONTACT_EMAIL)}</a>。</p>
    </article>
    """
    return _render_shell(
        title="隐私政策（Privacy Policy）— YasiReading",
        description="YasiReading（yasireading.com）隐私政策，说明本地存储机制、Cookie 使用方式以及 Google AdSense 第三方广告隐私条款与退订途径。",
        canonical_path="/privacy",
        active_nav="about",
        body_html=body,
    )


def render_disclaimer_page() -> str:
    body = f"""
    <section class="sp-hero emerald">
      <span class="sp-hero-kicker">COPYRIGHT &amp; EDITORIAL SOURCES · 版权声明</span>
      <h1>版权与外刊来源声明</h1>
      <p>YasiReading 严格尊重国际媒体与内容创作者的知识产权，所有学习素材均注明出处并提供原文直达链接。</p>
    </section>

    <article class="sp-card">
      <h2>1. 外刊文章来源与版权归属</h2>
      <p>本站「每日精选 10 篇」模块通过公开的 RSS / Atom 订阅源，自动化筛选与雅思学术阅读话题高度吻合的科普、文化、自然与社科类文章节选，来源包括但不限于：</p>
      <ul>
        <li><strong>The Guardian</strong>（英国《卫报》科学、环境、文化与科技板块）</li>
        <li><strong>ScienceDaily</strong>（国际前沿科学研究速递）</li>
        <li><strong>Smithsonian Magazine</strong>（史密森尼学会历史、自然与人文杂志）</li>
        <li><strong>BBC Science &amp; Environment</strong>（BBC 科学、自然与健康频道）</li>
        <li><strong>Aeon Essays</strong>（深度哲学、心理学与社会科学随笔）</li>
        <li><strong>Phys.org</strong>（物理、地球科学、生物学与工程前沿资讯）</li>
      </ul>
      <p>所有外刊原文的著作权均完整归属于原作者及对应出版机构。本站仅截取适配雅思单篇精读训练长度的节选用于<strong>英语教学与学习辅助（Fair Use / 教育研究用途）</strong>，并在每篇文章顶部与文末清晰标明媒体来源及「查看原文 ↗」直达链接，鼓励读者支持并订阅原刊。</p>

      <h2>2. 本站原创内容版权</h2>
      <p>除上述标明来源的外刊原文节选外，本站自主研发与整理的以下内容均属 YasiReading 原创作品，受相关知识产权法律保护：</p>
      <ul>
        <li>702 组雅思阅读真题高频同义词替换词库与考点注释（<a href="/synonyms">/synonyms</a>）</li>
        <li>雅思阅读提速精读方法论与长难句剖析指南（<a href="/guides">/guides</a>）</li>
        <li>文章自动化考点标注算法、长难句主干拆解引擎及 4 档难度教学改写功能</li>
      </ul>

      <h2>3. 版权通知与快速下架通道（DMCA / Takedown）</h2>
      <p>如果您是任何内容的合法版权方，认为本站展示的某篇节选侵犯了您的合法权益，请发送邮件至 <a href="mailto:{html.escape(CONTACT_EMAIL)}">{html.escape(CONTACT_EMAIL)}</a> 并附上对应链接与权属说明，我们将在收到通知后的 <strong>24 小时内</strong> 核实并立即移除相关内容。</p>
    </article>
    """
    return _render_shell(
        title="版权与外刊来源声明 — YasiReading",
        description="YasiReading（yasireading.com）外刊来源说明、原创词库与方法论版权声明，以及版权方快速联系通道。",
        canonical_path="/disclaimer",
        active_nav="about",
        body_html=body,
    )


def render_contact_page() -> str:
    body = f"""
    <section class="sp-hero violet">
      <span class="sp-hero-kicker">CONTACT US · 联系与合作</span>
      <h1>联系我们</h1>
      <p>无论是词库纠错、功能许愿、使用咨询，还是留学备考内容合作，我们都非常欢迎您的来信。</p>
    </section>

    <article class="sp-card">
      <h2>官方联系邮箱</h2>
      <p style="font-size:17px;">
        <strong>电子邮件：</strong>
        <a href="mailto:{html.escape(CONTACT_EMAIL)}" style="font-weight:700;">{html.escape(CONTACT_EMAIL)}</a>
      </p>
      <p>我们通常会在 <strong>1–2 个工作日内</strong> 回复您的邮件。</p>

      <h3>欢迎来信沟通的事项</h3>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>学习反馈与功能建议</strong>
          <p style="margin:0;">希望增加新的雅思话题外刊源、词库勘误或新的精读辅助工具？欢迎直接告诉我们。</p>
        </div>
        <div class="sp-pill-box">
          <strong>版权与内容合规联系</strong>
          <p style="margin:0;">如涉及外刊引用、数据来源标注或任何版权下架请求，请邮件注明「版权联系」，我们将优先在 24 小时内处理。</p>
        </div>
        <div class="sp-pill-box">
          <strong>教育机构与友链合作</strong>
          <p style="margin:0;">欢迎优质英语学习博客、雅思备考社群、留学工具与我们交流互助或洽谈赞助合作。</p>
        </div>
        <div class="sp-pill-box">
          <strong>快速回到学习</strong>
          <p style="margin:0;">前往 <a href="/">今日 10 篇外刊精读</a> 或 <a href="/synonyms">702 组同义词词典</a> 继续今日打卡。</p>
        </div>
      </div>
    </article>
    """
    return _render_shell(
        title="联系我们 — YasiReading",
        description="联系 YasiReading（yasireading.com）团队：获取学习支持、提交功能建议、词库勘误、版权通知或商务合作。",
        canonical_path="/contact",
        active_nav="about",
        body_html=body,
    )


def _render_exam_catalog_page(
    clusters_list: list,
    title: str,
    description: str,
    canonical_path: str,
    active_nav: str,
    hero_class: str,
    kicker: str,
    h1: str,
    lead: str,
    search_placeholder: str,
    strategy_html: str,
) -> str:
    parts_seen = OrderedDict()
    grouped = OrderedDict()
    for c in clusters_list:
        part = c.get("part") or "核心词库"
        sec = c.get("section") or "高频表达"
        parts_seen[part] = parts_seen.get(part, 0) + 1
        grouped.setdefault((part, sec), []).append(c)

    part_btns = [f'<button class="syn-part-btn active" data-part="ALL">全部 ({len(clusters_list)}组)</button>']
    for p, cnt in parts_seen.items():
        part_btns.append(
            f'<button class="syn-part-btn" data-part="{html.escape(p, quote=True)}">{html.escape(p)} ({cnt})</button>'
        )

    sections_html = []
    for (part, sec), items in grouped.items():
        cards = []
        for c in items:
            hw = c.get("headword", "")
            cn = c.get("cn", "")
            syns = c.get("synonyms", "")
            tag = c.get("tag", "")
            note = c.get("note", "")
            freq = int(c.get("freq", 2))
            is_hot = freq >= 3
            search_blob = f"{hw} {cn} {syns} {note} {part} {sec} {tag}".lower()
            cards.append(
                f'<article class="syn-item" data-part="{html.escape(part, quote=True)}" data-q="{html.escape(search_blob, quote=True)}">'
                f'  <div class="syn-top">'
                f'    <span class="syn-hw" data-speak="{html.escape(hw, quote=True)}" title="点击播放真人英音">🔊 {html.escape(hw)}</span>'
                f'    <span class="syn-tag {"hot" if is_hot else ""}">{html.escape(tag or "核心高频")}</span>'
                f'  </div>'
                f'  <div class="syn-cn">{html.escape(cn)}</div>'
                f'  <div class="syn-list">{html.escape(syns)}</div>'
                + (f'  <div class="syn-note">考点提示：{html.escape(note)}</div>' if note else "")
                + "</article>"
            )
        sections_html.append(
            f'<section class="syn-section" data-part="{html.escape(part, quote=True)}">'
            f'  <div class="syn-sec-head">'
            f'    <h2>{html.escape(sec)}</h2>'
            f'    <span class="syn-sec-part">{html.escape(part)} · {len(items)} 组</span>'
            f'  </div>'
            f'  <div class="syn-grid">{"".join(cards)}</div>'
            f'</section>'
        )

    body = f"""
    <section class="sp-hero {hero_class}">
      <span class="sp-hero-kicker">{html.escape(kicker)}</span>
      <h1>{html.escape(h1)}</h1>
      <p>{lead}</p>
    </section>

    {strategy_html}

    <div class="syn-controls">
      <div class="syn-search-row">
        <input id="synSearch" class="syn-search" type="search" placeholder="{html.escape(search_placeholder, quote=True)}" />
        <span class="syn-count" id="synCount">当前显示 {len(clusters_list)} 组核心表达</span>
      </div>
      <div class="syn-parts" id="synParts">
        {"".join(part_btns)}
      </div>
    </div>

    <div id="synCatalog">
      {"".join(sections_html)}
    </div>
    """

    script = """
    <script>
    (function(){
      const input = document.getElementById('synSearch');
      const countEl = document.getElementById('synCount');
      const btns = Array.from(document.querySelectorAll('.syn-part-btn'));
      const sections = Array.from(document.querySelectorAll('.syn-section'));
      let curPart = 'ALL';

      function applyFilter() {
        const q = (input.value || '').trim().toLowerCase();
        let shown = 0;
        sections.forEach(sec => {
          const partOk = (curPart === 'ALL' || sec.dataset.part === curPart);
          if (!partOk) { sec.style.display = 'none'; return; }
          let secVisible = 0;
          sec.querySelectorAll('.syn-item').forEach(el => {
            const match = !q || el.dataset.q.includes(q);
            el.style.display = match ? '' : 'none';
            if (match) { secVisible++; shown++; }
          });
          sec.style.display = secVisible > 0 ? '' : 'none';
        });
        countEl.textContent = '当前显示 ' + shown + ' 组核心表达';
      }
      input.addEventListener('input', applyFilter);
      btns.forEach(btn => {
        btn.addEventListener('click', () => {
          curPart = btn.dataset.part;
          btns.forEach(b => b.classList.toggle('active', b === btn));
          applyFilter();
        });
      });

      const synAudio = new Audio();
      document.getElementById('synCatalog').addEventListener('click', (e) => {
        const hw = e.target.closest('[data-speak]');
        if (!hw) return;
        const raw = hw.dataset.speak.replace(/\\(.*?\\)/g, '').split('/')[0].trim();
        if (!raw) return;
        const fallbackTTS = () => {
          if (!('speechSynthesis' in window)) return;
          const u = new SpeechSynthesisUtterance(raw);
          u.lang = 'en-GB';
          u.rate = 0.94;
          window.speechSynthesis.speak(u);
        };
        synAudio.pause();
        synAudio.currentTime = 0;
        synAudio.onerror = fallbackTTS;
        synAudio.src = '/api/tts?word=' + encodeURIComponent(raw) + '&accent=uk';
        const p = synAudio.play();
        if (p && p.catch) p.catch(fallbackTTS);
      });
    })();
    </script>
    """
    return _render_shell(
        title=title,
        description=description,
        canonical_path=canonical_path,
        active_nav=active_nav,
        body_html=body,
        extra_script=script,
    )


def render_ielts_g_page(g_clusters: list) -> str:
    strategy = """
    <article class="sp-card">
      <h2>雅思 G 类（培训类）阅读 7.0–8.0+ 备考核心要点</h2>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>容错率远严于 A 类</strong>
          <p style="margin:0;">G 类阅读拿 7.0 分需答对 <strong>34/40 题</strong>，拿 8.0 分需答对 <strong>37–38/40 题</strong>。前两篇（Section 1 &amp; 2）务必追求接近满分，给 Section 3 留出 25 分钟。</p>
        </div>
        <div class="sp-pill-box">
          <strong>三大真实场景精准击破</strong>
          <p style="margin:0;">Section 1 考海外租房/旅游/社区指南；Section 2 考员工手册/入职培训/报销安全规定；Section 3 考科普人文长文。前往 <a href="/?mode=ielts_g">首页「雅思 G类」模式</a> 每日直练！</p>
        </div>
      </div>
    </article>
    """
    return _render_exam_catalog_page(
        clusters_list=g_clusters,
        title="雅思 G 类（培训类）职场生活高频词库与攻略 — YasiReading",
        description="专为移民与海外工作雅思考生打造的 G 类阅读职场、租房、消费、旅游高频词库与同义替换，支持点击真人英音发音与在线检索。",
        canonical_path="/ielts-g",
        active_nav="ielts_g",
        hero_class="emerald",
        kicker="IELTS GENERAL TRAINING · 移民与职场 G 类专区",
        h1="雅思 G 类职场与海外生活核心词库",
        lead="覆盖雅思 G 类阅读 Section 1–2 最高频的入职培训、薪酬福利、租房合同、退换货条款、旅游行程与公共规范词汇，点击任意词条即听真人英音。配合首页「雅思 G类」每日外刊精读效果更佳！",
        search_placeholder="搜索 G 类职场/生活词，如：entitlement / 报销 / tenancy / 免费…",
        strategy_html=strategy,
    )


def render_cet_page(cet_clusters: list) -> str:
    strategy = """
    <article class="sp-card">
      <h2>大学四六级（CET-4/6）阅读与中国传统文化命题趋势</h2>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>中国传统文化高频霸榜</strong>
          <p style="margin:0;">近年四六级阅读与翻译密集考察<strong>二十四节气、非物质文化遗产、茶文化、景德镇瓷器、古典园林、敦煌壁画、书法刺绣、中医药</strong>。切换 <a href="/?mode=cet">首页「四六级」模式</a> 每天直读传统文化英文精读！</p>
        </div>
        <div class="sp-pill-box">
          <strong>四六级提速黄金节奏</strong>
          <p style="margin:0;">长篇信息匹配用 12 分钟抓同义改写定位；两篇仔细阅读各 9 分钟先题后文；平时坚持 130–160 WPM 精读外刊，考场轻松 550+。</p>
        </div>
      </div>
    </article>
    """
    return _render_exam_catalog_page(
        clusters_list=cet_clusters,
        title="四六级阅读高频词库与中国传统文化必考英语（CET-4/6免费精读）— YasiReading",
        description="专为大学英语四六级阅读与翻译打造：汇总CET-4/CET-6超高频中国传统文化英语表达（非遗、二十四节气、瓷器、茶道、中医、园林）与四六级真题核心词，附每日四六级外刊免费精读与真人发音。",
        canonical_path="/cet",
        active_nav="cet",
        hero_class="",
        kicker="CET-4 & CET-6 · 大学四六级阅读传统文化与核心词库",
        h1="四六级阅读核心高频词 & 中国传统文化必考英语",
        lead="紧扣最新大学英语四六级阅读与翻译命题方向，特别整理「中国传统文化与非遗」高分英语表达 + 四级必考/六级高频学术核心词，支持一键中英搜索与真人英音朗读。",
        search_placeholder="搜索传统文化或四六级阅读词，如：porcelain / 节气 / 非遗 / alleviate…",
        strategy_html=strategy,
    )


def render_kaoyan_page(kaoyan_clusters: list) -> str:
    strategy = """
    <article class="sp-card">
      <h2>考研英语一 / 英语二阅读 75+ 破局核心：熟词僻义 + 长难句 + 态度词</h2>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>熟词僻义是命题组头号陷阱</strong>
          <p style="margin:0;">考研阅读最爱用认识的词考不认识的意思：如 <code>address</code>（解决）、<code>novel</code>（新颖的）、<code>harbor</code>（心怀）、<code>weather</code>（渡过危机）、<code>compromise</code>（危及）。</p>
        </div>
        <div class="sp-pill-box">
          <strong>深度外刊 + 长难句主干拆解</strong>
          <p style="margin:0;">前往 <a href="/?mode=kaoyan">首页「考研英语」模式</a>，系统已按高句长密度自动筛选商业经济与深度社评外刊，并高亮全部考研熟词僻义与 Top 5 长难句！</p>
        </div>
      </div>
    </article>
    """
    return _render_exam_catalog_page(
        clusters_list=kaoyan_clusters,
        title="考研英语阅读熟词僻义、作者态度词与外刊精读词库 — YasiReading",
        description="考研英语一/英语二阅读75+必备：精选考研阅读真题高频熟词僻义（address/novel/harbor/weather/compromise等）、作者态度词与社科经济外刊核心词，支持在线检索、真人发音与每日考研外刊精读。",
        canonical_path="/kaoyan",
        active_nav="kaoyan",
        hero_class="violet",
        kicker="KAOYAN ENGLISH · 考研英语一 / 英语二阅读专区",
        h1="考研英语阅读必考熟词僻义 & 作者态度核心词库",
        lead="告别「每个单词都眼熟，连起来完全看不懂」的考研英语阅读噩梦！本库系统整理考研真题最高频熟词僻义、作者态度必背词及社科经济高频学术词，点一下词头即可听真人英音。",
        search_placeholder="搜索考研英语阅读熟词僻义或态度词，如：address / 解决 / skeptical / 危及…",
        strategy_html=strategy,
    )


def render_waikan_page(sample_articles: list = None) -> str:
    """Dedicated high-value SEO hub targeting 外刊阅读 / 免费外刊阅读网站 / 英语外刊精读."""
    sample_cards = []
    for a in (sample_articles or [])[:6]:
        t = a.get("title") or ""
        hook = a.get("cn_hook") or ""
        src = a.get("source") or ""
        wc = a.get("word_count") or 600
        topic = (a.get("topic") or {}).get("name") or "外刊精选"
        if t:
            sample_cards.append(
                f'<div class="sp-pill-box">'
                f'  <span class="syn-tag hot" style="margin-bottom:6px; display:inline-block;">{html.escape(topic)} · {wc} 词</span>'
                f'  <strong style="font-size:15px; line-height:1.4;">{html.escape(t)}</strong>'
                f'  {f"<p style=\'margin:6px 0 6px; font-size:13.5px; color:#0F766E; font-weight:600;\'>{html.escape(hook)}</p>" if hook else ""}'
                f'  <p style="margin:0; font-size:12.5px; color:#64748B;">来源：{html.escape(src)} · <a href="/">进入精读工作台免费读 →</a></p>'
                f'</div>'
            )

    live_section = (
        f'<article class="sp-card">'
        f'  <h2>今日实时精选外刊速览（北京时间 00:00 自动更新）</h2>'
        f'  <p>以下为系统今日刚抓取并完成词库高亮与长难句拆解的权威英文外刊示例，点击任意文章即可免费听真人朗读、查同义词并做文末阅读测验：</p>'
        f'  <div class="sp-grid-2">{"".join(sample_cards)}</div>'
        f'</article>'
        if sample_cards
        else ""
    )

    body = f"""
    <section class="sp-hero">
      <span class="sp-hero-kicker">IELTS A &amp; G · 雅思同源外刊阅读每日精读训练营</span>
      <h1>免费外刊阅读网站：雅思 A 类学术外刊 + 雅思 G 类生活职场外刊每日精读</h1>
      <p>YasiReading 的<strong>外刊阅读</strong>核心即对标<strong>雅思 A 类（学术类）</strong>与<strong>雅思 G 类（培训/移民类）</strong>真题同源英文外刊：每日北京时间 00:00 自动精选 10 篇全球权威外刊，同时配套大学<strong>四六级阅读</strong>与<strong>考研英语阅读</strong>频道。免登录、全免费、打开即读。</p>
      <div style="margin-top:16px; display:flex; gap:10px; flex-wrap:wrap;">
        <a href="/?mode=ielts_a" style="border-radius:999px; padding:10px 22px; font-size:14px; font-weight:800; background:#FFFFFF; color:#0071E3; text-decoration:none;">进入雅思 A 类学术外刊 →</a>
        <a href="/?mode=ielts_g" style="border-radius:999px; padding:10px 20px; font-size:14px; font-weight:700; background:rgba(255,255,255,0.20); color:#FFFFFF; text-decoration:none;">进入雅思 G 类职场生活外刊 →</a>
      </div>
    </section>

    {live_section}

    <article class="sp-card">
      <h2>雅思 A 类 / G 类外刊阅读选材对照（含四六级与考研延伸频道）</h2>
      <p>想靠日常<strong>外刊阅读</strong>把<strong>雅思阅读</strong>刷到 7.5–8.5 分，关键是选对与真题同源的英文媒体。本站已按 A 类与 G 类命题特点自动聚合对应外刊源：</p>
      <table class="sp-table">
        <thead>
          <tr><th>外刊频道定位</th><th>精选权威英文外刊源</th><th>核心训练目标</th></tr>
        </thead>
        <tbody>
          <tr><td><strong><a href="/?mode=ielts_a">雅思 A 类 · 学术外刊阅读</a></strong></td><td>The Guardian（科技/环境/文化/教育）、ScienceDaily、Phys.org、Smithsonian、BBC Science、Aeon</td><td>攻克雅思阅读 Passage 1–3 科技、生态、考古、脑科学与 702 组剑桥同义词替换</td></tr>
          <tr><td><strong><a href="/?mode=ielts_g">雅思 G 类 · 职场生活外刊阅读</a></strong></td><td>The Guardian（Careers / Life &amp; Style / Money / Travel）、BBC Business &amp; Health</td><td>攻克移民/职场 G 类阅读员工手册、租房合同、消费售后、旅游指南与高频实用词</td></tr>
          <tr><td><strong><a href="/?mode=cet">延伸频道 · 四六级阅读</a></strong></td><td>16 篇中国传统文化原创专题 + Sixth Tone / SCMP 文化频道</td><td>80% 聚焦二十四节气、非遗、青花瓷、茶道、敦煌等「用英语讲中国故事」必考题材</td></tr>
          <tr><td><strong><a href="/?mode=kaoyan">延伸频道 · 考研英语阅读</a></strong></td><td>Aeon Essays、The Guardian Business/Tech、Smithsonian History</td><td>专攻考研一/二高频熟词僻义、作者态度题与 35 词以上深度议论长难句</td></tr>
        </tbody>
      </table>
    </article>

    <article class="sp-card">
      <h2>高效外刊精读 4 步法（每天 15 分钟告别生词与长难句卡壳）</h2>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>第 1 步：开篇 5 秒扫读 3 个核心词剧透</strong>
          <p style="margin:0;">先点击正文顶部的「开篇剧透」听 3 个高频拦路词发音，消除畏难情绪；若觉得原版偏难，可一键将外刊切换为「雅思6.5 / 高中 / 初中」难度过渡。</p>
        </div>
        <div class="sp-pill-box">
          <strong>第 2 步：限时通读 + 实时 WPM 测速</strong>
          <p style="margin:0;">开启工具栏计时器，遇到生词直接点一下听标准英音并收进生词本，切忌逐句查字典打断阅读流。</p>
        </div>
        <div class="sp-pill-box">
          <strong>第 3 步：拆解 Top 5 长难句 + 同义替换自测</strong>
          <p style="margin:0;">读完后在右侧栏复盘本篇自动提取的 5 句最难长句（意群断句 + 主干提炼），并开启「遮挡自测」锁死核心同义替换。</p>
        </div>
        <div class="sp-pill-box">
          <strong>第 4 步：全文免费真人朗读磨耳朵 + 文末测验</strong>
          <p style="margin:0;">用免费英音/美音神经网络语音倍速听读巩固语感，最后完成 4 道仿真阅读理解自测题检验是否真正读懂。</p>
        </div>
      </div>
    </article>

    <article class="sp-card">
      <h2>免费外刊阅读常见问题（FAQ）</h2>
      <h3>1. YasiReading 外刊阅读真的完全免费、免注册吗？</h3>
      <p>是的。所有四大频道每日外刊、点击英音发音、全文神经网络朗读、4 档难度调节、长难句拆解和艾宾浩斯生词本全部免费开放，打开网址即可直接使用，支持跨设备同步码备份个人词库。</p>
      <h3>2. 外刊文章每天什么时候更新？可以手动换一批吗？</h3>
      <p>系统每天<strong>北京时间 00:00</strong> 自动刷新全新 10 篇外刊；如果今天想多刷几篇，随时点击顶部「换一批」即可切换全新批次（多人同时浏览互不干扰）。</p>
    </article>
    """
    faq_ld = build_jsonld_script({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "YasiReading 外刊阅读真的完全免费、免注册吗？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "是的。所有四大频道每日外刊、点击英音发音、全文神经网络朗读、4档难度调节、长难句拆解和生词本全部免费开放，打开即可使用。",
                },
            },
            {
                "@type": "Question",
                "name": "外刊阅读网站每天什么时候更新？适合哪些考试？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "系统每天北京时间00:00自动更新10篇权威外刊，分别适配雅思A类阅读、雅思G类阅读、大学四六级阅读和考研英语阅读。",
                },
            },
        ],
    })
    return _render_shell(
        title="免费外刊阅读网站 · 每日精选英语外刊精读训练（雅思/四六级/考研同源）— YasiReading",
        description="免费英文外刊阅读与在线精读网站：每日北京时间00:00精选10篇卫报/BBC/ScienceDaily/Aeon同源外刊，内置点词英音发音、免费全文真人朗读、4档难度调节与长难句拆解，助力雅思阅读、四六级阅读与考研英语阅读高效提分。",
        canonical_path="/waikan",
        active_nav="waikan",
        body_html=body,
        extra_head=faq_ld,
    )


def render_english_reading_page() -> str:
    """Dedicated high-value SEO hub targeting 英语阅读 / 英语阅读在线练习 / 英语阅读提速."""
    body = """
    <section class="sp-hero emerald">
      <span class="sp-hero-kicker">ENGLISH READING STUDIO · 全阶段免费英语阅读在线练习</span>
      <h1>英语阅读在线精读平台：从初中基础到雅思 8.0 的提速训练营</h1>
      <p>无论你是在备考<strong>雅思阅读</strong>、<strong>大学四六级阅读</strong>、<strong>考研英语阅读</strong>，还是想利用每天 15 分钟碎片时间养成<strong>英语阅读</strong>与<strong>外刊阅读</strong>习惯，YasiReading 都能根据你当前的英语水平自动匹配词库高亮、文章难度与真人伴读语音。</p>
      <div style="margin-top:16px; display:flex; gap:10px; flex-wrap:wrap;">
        <a href="/" style="border-radius:999px; padding:10px 22px; font-size:14px; font-weight:800; background:#FFFFFF; color:#047857; text-decoration:none;">进入每日英语阅读大厅 →</a>
        <a href="/waikan" style="border-radius:999px; padding:10px 20px; font-size:14px; font-weight:700; background:rgba(255,255,255,0.18); color:#FFFFFF; text-decoration:none;">外刊阅读选材指南</a>
      </div>
    </section>

    <article class="sp-card">
      <h2>按你的考试目标，一键进入专属英语阅读频道</h2>
      <div class="sp-grid-2">
        <div class="sp-pill-box">
          <strong>1. 雅思 A类 / G类阅读频道</strong>
          <p style="margin:0 0 8px;">学术类内置 702 组剑桥雅思 4–20 同义词替换词典与科技/生态/考古高频外刊；G 类专攻海外职场、租房合同、消费与生活指南。</p>
          <a href="/?mode=ielts_a" style="font-weight:700;">开始练雅思阅读 →</a> · <a href="/synonyms">浏览 702 组同义词库</a>
        </div>
        <div class="sp-pill-box">
          <strong>2. 大学四六级阅读频道（CET-4 / CET-6）</strong>
          <p style="margin:0 0 8px;">80% 篇幅聚焦二十四节气、非遗、青花瓷、茶道、敦煌、中医药等「用英语讲中国故事」高频真题方向，附四六级核心词高亮。</p>
          <a href="/?mode=cet" style="font-weight:700;">开始练四六级阅读 →</a> · <a href="/articles">浏览 16 篇传统文化精读</a>
        </div>
        <div class="sp-pill-box">
          <strong>3. 考研英语一 / 英语二阅读频道</strong>
          <p style="margin:0 0 8px;">严选 Aeon / 卫报商业社科深度议论文，专门标注考研命题组最爱挖坑的「熟词僻义」与「作者态度词」，自动拆解超长难句。</p>
          <a href="/?mode=kaoyan" style="font-weight:700;">开始练考研英语阅读 →</a> · <a href="/kaoyan">查看考研熟词僻义表</a>
        </div>
        <div class="sp-pill-box">
          <strong>4. 日常基础提升与分级英语阅读</strong>
          <p style="margin:0 0 8px;">独创 4 档难度一键切换（外刊原版 / 雅思6.5 / 高中 / 初中 A2），基础薄弱也能无痛读懂最新英文外刊，搭配全文真人朗读练听力语感。</p>
          <a href="/" style="font-weight:700;">立即体验 4 档难度精读 →</a>
        </div>
      </div>
    </article>

    <article class="sp-card">
      <h2>不同英语阅读水平的目标语速（WPM）参考表</h2>
      <table class="sp-table">
        <thead>
          <tr><th>考试 / 阅读阶段</th><th>达标阅读速度</th><th>高分黄金速度</th><th>核心突破重点</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>大学英语四六级阅读</strong></td><td>100–130 WPM</td><td>145–170 WPM</td><td>中国传统文化主题词 + 长篇信息匹配同义定位</td></tr>
          <tr><td><strong>考研英语阅读（一/二）</strong></td><td>95–120 WPM</td><td>135–155 WPM</td><td>熟词僻义辨析 + 35词以上复合长难句抓主干</td></tr>
          <tr><td><strong>雅思阅读（A类 / G类）</strong></td><td>160–200 WPM</td><td>220–250+ WPM</td><td>702组剑桥同义词替换瞬时反应 + 扫读定位</td></tr>
          <tr><td><strong>日常无障碍英文外刊阅读</strong></td><td>150 WPM</td><td>220+ WPM</td><td>先用高中/雅思6.5档过渡，坚持每日1000词积累</td></tr>
        </tbody>
      </table>
    </article>
    """
    faq_ld = build_jsonld_script({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "英语阅读怎么提高速度和理解准确率？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "核心是摆脱逐词翻译习惯，通过意群断句抓取句子主干，并积累高频同义替换词。每天在 YasiReading 限时精读 1-2 篇难度适配的英文外刊，结合点词发音和长难句拆解，通常 3-4 周即可明显感受到阅读提速。",
                },
            },
            {
                "@type": "Question",
                "name": "英语基础薄弱怎么开始练外刊和英语阅读？",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "可以先使用 YasiReading 的「初中」或「高中」难度档位阅读每天的新鲜外刊，利用开篇3词剧透和免费真人朗读降低门槛，等阅读速度稳定后再逐步切回「雅思6.5」和「外刊原版」。",
                },
            },
        ],
    })
    return _render_shell(
        title="英语阅读在线练习网站 · 免费英语阅读提速、外刊精读与长难句解析 — YasiReading",
        description="免费在线英语阅读练习与精读网站：覆盖雅思阅读、四六级阅读、考研英语阅读与分级外刊阅读，提供外刊原版/雅思6.5/高中/初中4档难度调节、点词英音发音、免费全文真人朗读与艾宾浩斯生词本。",
        canonical_path="/english-reading",
        active_nav="english_reading",
        body_html=body,
        extra_head=faq_ld,
    )


def render_articles_index_page() -> str:
    """SEO index page listing all 16 Chinese Traditional Culture standalone English reading passages."""
    cards = []
    for idx, a in enumerate(CET_CHINA_CULTURE_ARTICLES, 1):
        slug = a["url"].rsplit("/", 1)[-1]
        wc = sum(len(p.split()) for p in a["paragraphs"])
        lead = a["paragraphs"][0][:135].rstrip() + "..."
        cov = get_curated_cover_for_slug(slug)
        thumb_html = (
            f'<a href="/article/{html.escape(slug)}" style="display:block;">'
            f'<img class="sp-art-thumb" src="{html.escape(cov["cover_url"])}" alt="{html.escape(a["title"])}" loading="lazy" />'
            f'</a>'
            if cov
            else ""
        )
        cards.append(
            f'<article class="sp-art-card">'
            f'  {thumb_html}'
            f'  <div class="sp-art-body">'
            f'    <div>'
            f'      <div class="syn-top">'
            f'        <span class="syn-tag hot">第 {idx:02d} 篇 · {wc} 词</span>'
            f'        <span class="syn-tag">四六级 / 雅思文化</span>'
            f'      </div>'
            f'      <h3 style="margin:6px 0 8px; font-size:16.5px; line-height:1.38;">'
            f'        <a href="/article/{html.escape(slug)}" style="color:#0F172A;">{html.escape(a["title"])}</a>'
            f'      </h3>'
            f'      <p style="margin:0; font-size:13.5px; line-height:1.6; color:#475569;">{html.escape(lead)}</p>'
            f'    </div>'
            f'    <div style="padding-top:6px;">'
            f'      <a href="/article/{html.escape(slug)}" style="font-size:13.5px; font-weight:700; color:#0F766E;">阅读全文 + 真人朗读 &amp; 核心词表 →</a>'
            f'    </div>'
            f'  </div>'
            f'</article>'
        )

    body = f"""
    <section class="sp-hero emerald">
      <span class="sp-hero-kicker">CHINESE CULTURE IN ENGLISH · 四六级 / 雅思 / 考研原创精读文库</span>
      <h1>用英语讲中国故事：16 篇中国传统文化深度英文精读</h1>
      <p>精选二十四节气、景德镇瓷器、中国茶道、苏州古典园林、敦煌数字壁画、书法、非遗刺绣、中医药、春节申遗、京剧昆曲、都江堰、甲骨文、竹文化、剪纸皮影、儒道思想与国潮复兴 16 大高频主题。每篇自带<strong>真人神经网络朗读、核心文化词表与长难句解析</strong>，可直接转发给同学一起精读！</p>
    </section>

    <div class="syn-grid" style="grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 16px;">
      {"".join(cards)}
    </div>
    """
    return _render_shell(
        title="用英语讲中国故事：16篇中国传统文化英文精读文库（四六级/雅思）— YasiReading",
        description="免费在线阅读16篇中国传统文化英文精选长文（二十四节气、非遗、瓷器、茶道、园林、敦煌、书法、中医、春节等），附免费真人英音朗读、核心词表与长难句解析。",
        canonical_path="/articles",
        active_nav="articles",
        body_html=body,
    )


def render_standalone_article_page(slug: str):
    """Render an individual SEO-indexable, shareable Chinese Traditional Culture reading passage page."""
    target = None
    target_idx = -1
    for i, a in enumerate(CET_CHINA_CULTURE_ARTICLES):
        if a["url"].rsplit("/", 1)[-1] == slug:
            target = a
            target_idx = i
            break
    if not target:
        return None

    analysis = analyze_article(target["title"], target["paragraphs"], target["hint"], mode="cet")
    paras_html = []
    for pidx, p in enumerate(analysis["paragraphs"]):
        parts = []
        for seg in p["segments"]:
            if seg.get("cid"):
                parts.append(
                    f'<span style="border-bottom:2px solid #0D9488; background:rgba(13,148,136,0.10); border-radius:4px; padding:0 2px; cursor:pointer;" '
                    f'data-speak="{html.escape(seg["t"], quote=True)}" title="点击听真人发音">{html.escape(seg["t"])}</span>'
                )
            else:
                parts.append(html.escape(seg["t"]))
        paras_html.append(
            f'<p style="font-family:var(--font-serif); font-size:18px; line-height:1.92; color:#0F172A; margin:0 0 18px;" '
            f'data-raw="{html.escape(p["raw"], quote=True)}">{"".join(parts)}</p>'
        )

    vocab_rows = []
    for v in analysis["vocab"][:24]:
        vocab_rows.append(
            f'<tr>'
            f'  <td><strong style="color:#1D4ED8; cursor:pointer;" data-speak="{html.escape(v["surface"], quote=True)}">🔊 {html.escape(v["surface"])}</strong></td>'
            f'  <td>{html.escape(v["cn"])}</td>'
            f'  <td style="color:#475569;">{html.escape(v["synonyms"])}</td>'
            f'  <td><span class="syn-tag {"hot" if v["freq"] >= 3 else ""}">{html.escape(v["tag"])}</span></td>'
            f'</tr>'
        )

    sents_html = []
    for idx, s in enumerate(analysis["complex_sentences"][:3], 1):
        sents_html.append(
            f'<div class="sp-pill-box" style="margin-bottom:12px;">'
            f'  <strong>长难句 {idx}（{s["word_count"]} 词 · 意群断句）</strong>'
            f'  <p style="margin:4px 0 6px; font-family:var(--font-serif); color:#0F172A;">{html.escape(s["chunked"])}</p>'
            f'  <p style="margin:0; font-size:13.5px; color:#047857;"><strong>主干提炼：</strong>{html.escape(s["skeleton"])}</p>'
            f'</div>'
        )

    related = []
    for offset in (1, 2, 3):
        rel = CET_CHINA_CULTURE_ARTICLES[(target_idx + offset) % len(CET_CHINA_CULTURE_ARTICLES)]
        rslug = rel["url"].rsplit("/", 1)[-1]
        related.append(f'<li><a href="/article/{html.escape(rslug)}" style="font-weight:600;">{html.escape(rel["title"])}</a></li>')

    cov = get_curated_cover_for_slug(slug)
    hero_cov_html = (
        f'<img class="sp-hero-cover-img" src="{html.escape(cov["cover_url"])}" alt="{html.escape(target["title"])}" />'
        f'<div class="sp-hero-cover-scrim"></div>'
        if cov
        else ""
    )
    og_img_abs = f'{SITE_DOMAIN}{cov["cover_url"]}' if cov else ""

    body = f"""
    <section class="sp-hero emerald {"has-cover" if cov else ""}">
      {hero_cov_html}
      <span class="sp-hero-kicker">中国传统文化英文精读 · {analysis["word_count"]} 词 · {len(analysis["vocab"])} 组核心考点词</span>
      <h1>{html.escape(target["title"])}</h1>
      <p>点击正文高亮词汇即可听真人英音；点击下方按钮可免费开启全文真人神经网络朗读磨耳朵，或前往 <a href="/?mode=cet" style="color:#FFF; text-decoration:underline; font-weight:700;">四六级交互精读工作台</a> 使用 4 档难度调节、生词本与真题测验！</p>
      <div style="margin-top:16px; display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
        <button id="saPlayBtn" style="border:none; border-radius:999px; padding:10px 22px; font-size:14px; font-weight:800; background:#FFFFFF; color:#047857; cursor:pointer;">🎧 免费全文真人朗读</button>
        <a href="/?mode=cet" style="border-radius:999px; padding:10px 20px; font-size:14px; font-weight:700; background:rgba(255,255,255,0.18); color:#FFFFFF; text-decoration:none;">进入工作台练测验 →</a>
        {f'<span style="margin-left:auto; font-size:11.5px; color:rgba(255,255,255,0.76);">{html.escape(cov["cover_credit"])}</span>' if cov else ""}
      </div>
    </section>

    <article class="sp-card" id="saBody">
      {"".join(paras_html)}
    </article>

    <article class="sp-card">
      <h2>本篇高频考点词汇与同义替换（点击词头听发音）</h2>
      <table class="sp-table">
        <thead><tr><th>词汇</th><th>中文释义</th><th>同义替换 / 关联表达</th><th>考频标签</th></tr></thead>
        <tbody>{"".join(vocab_rows)}</tbody>
      </table>
    </article>

    <article class="sp-card">
      <h2>本篇精选长难句拆解</h2>
      {"".join(sents_html)}
    </article>

    <article class="sp-card">
      <h2>继续阅读更多中国传统文化英文精选</h2>
      <ul>{"".join(related)}</ul>
      <p style="margin-top:12px;"><a href="/articles" style="font-weight:700;">查看全部 16 篇中国传统文化英文精读文库 →</a></p>
    </article>
    """

    script = """
    <script>
    (function(){
      const wordAudio = new Audio();
      document.addEventListener('click', (e) => {
        const el = e.target.closest('[data-speak]');
        if (!el) return;
        const w = el.dataset.speak.trim();
        if (!w) return;
        wordAudio.pause();
        wordAudio.src = '/api/tts?word=' + encodeURIComponent(w) + '&accent=uk';
        wordAudio.play().catch(() => {});
      });
      const playBtn = document.getElementById('saPlayBtn');
      const paras = Array.from(document.querySelectorAll('#saBody p[data-raw]')).map(p => p.dataset.raw);
      let playing = false, token = 0;
      const paraAudio = new Audio();
      playBtn.addEventListener('click', async () => {
        if (playing) {
          playing = false; token++; paraAudio.pause();
          playBtn.textContent = '🎧 免费全文真人朗读';
          return;
        }
        playing = true; const myTok = ++token;
        for (let i = 0; i < paras.length; i++) {
          if (myTok !== token) return;
          playBtn.textContent = '⏸ 正在朗读第 ' + (i+1) + '/' + paras.length + ' 段（点击停止）';
          try {
            const res = await fetch('/api/tts-para', {
              method: 'POST',
              headers: {'Content-Type': 'application/json'},
              body: JSON.stringify({text: paras[i], voice: 'uk_f'})
            });
            if (!res.ok) continue;
            const blob = await res.blob();
            if (myTok !== token) return;
            await new Promise((resolve) => {
              paraAudio.src = URL.createObjectURL(blob);
              paraAudio.onended = resolve;
              paraAudio.onerror = resolve;
              paraAudio.play().catch(resolve);
            });
          } catch {}
        }
        if (myTok === token) { playing = false; playBtn.textContent = '🎧 重新全文朗读'; }
      });
    })();
    </script>
    """
    return _render_shell(
        title=f"{target['title']} — 中国传统文化英文精读 | YasiReading",
        description=target["paragraphs"][0][:155],
        canonical_path=f"/article/{slug}",
        active_nav="articles",
        body_html=body,
        extra_script=script,
        og_image=og_img_abs,
    )


def render_analytics_page(stats: dict) -> str:
    """Private owner real-time traffic statistics dashboard (noindex, privacy-preserving)."""
    today = datetime.now(BJ_TZ).strftime("%Y-%m-%d")
    daily = stats.get("daily", {})
    today_pv = daily.get(today, 0)
    total_pv = stats.get("total_pv", 0)
    devices = stats.get("devices", {})
    mob = devices.get("mobile", 0)
    desk = devices.get("desktop", 0)
    tot_dev = max(1, mob + desk)
    mob_pct = round(mob * 100 / tot_dev, 1)

    modes = stats.get("modes", {})
    mode_rows = "".join(
        f"<tr><td><strong>{html.escape(k)}</strong></td><td>{v}</td></tr>"
        for k, v in sorted(modes.items(), key=lambda x: -x[1])
    ) or "<tr><td colspan='2'>暂无数据</td></tr>"

    recent_days = "".join(
        f"<tr><td>{html.escape(d)}</td><td><strong>{cnt}</strong> 次访问</td></tr>"
        for d, cnt in sorted(daily.items(), reverse=True)[:14]
    ) or "<tr><td colspan='2'>暂无数据</td></tr>"

    pages = stats.get("pages", {})
    page_rows = "".join(
        f"<tr><td><code>{html.escape(p)}</code></td><td>{cnt}</td></tr>"
        for p, cnt in sorted(pages.items(), key=lambda x: -x[1])[:12]
    ) or "<tr><td colspan='2'>暂无数据</td></tr>"

    ga_status = f"已接入 Google Analytics 4 ({html.escape(get_ga_measurement_id())})" if get_ga_measurement_id() else "未配置 GA4（可在 Render 环境变量加 GA_MEASUREMENT_ID=G-XXXX 开启，下方内置统计已自动生效）"

    body = f"""
    <section class="sp-hero">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <span class="sp-hero-kicker" style="margin:0;">SITE ANALYTICS · 站长实时访问统计面板</span>
        <a href="/analytics?logout=1" style="font-size:12.5px; font-weight:700; color:#FFFFFF; background:rgba(255,255,255,0.18); padding:6px 14px; border-radius:999px; text-decoration:none;">退出锁定</a>
      </div>
      <h1 style="margin-top:12px;">YasiReading 访问数据看板</h1>
      <p>{ga_status}</p>
    </section>

    <div class="sp-grid-2" style="margin-bottom:20px;">
      <div class="sp-card" style="margin:0;">
        <div style="font-size:13px; color:#64748B; font-weight:700;">今日页面访问量（{today}）</div>
        <div style="font-size:38px; font-weight:900; color:#1D4ED8; margin-top:6px;">{today_pv:,}</div>
      </div>
      <div class="sp-card" style="margin:0;">
        <div style="font-size:13px; color:#64748B; font-weight:700;">累计总访问量 · 手机端占比</div>
        <div style="font-size:38px; font-weight:900; color:#059669; margin-top:6px;">{total_pv:,} <span style="font-size:18px; color:#475569;">(手机 {mob_pct}%)</span></div>
      </div>
    </div>

    <div class="sp-grid-2">
      <article class="sp-card">
        <h2>四大考试频道热度</h2>
        <table class="sp-table"><thead><tr><th>频道</th><th>加载次数</th></tr></thead><tbody>{mode_rows}</tbody></table>
      </article>
      <article class="sp-card">
        <h2>近 14 天每日访问趋势</h2>
        <table class="sp-table"><thead><tr><th>北京时间日期</th><th>访问量</th></tr></thead><tbody>{recent_days}</tbody></table>
      </article>
    </div>

    <article class="sp-card">
      <h2>最受欢迎页面 TOP 12</h2>
      <table class="sp-table"><thead><tr><th>页面路径</th><th>访问量</th></tr></thead><tbody>{page_rows}</tbody></table>
    </article>
    """
    html_doc = _render_shell(
        title="站点访问统计 — YasiReading",
        description="YasiReading 站长实时流量统计面板",
        canonical_path="/analytics",
        active_nav="home",
        body_html=body,
    )
    return html_doc.replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow" />\n  <meta name="viewport"', 1)


def render_analytics_login_page(configured: bool = True, error_msg: str = "") -> str:
    """Password lock screen for /analytics so only the site owner can view traffic data."""
    if not configured:
        inner = """
        <h2>站长统计看板已自动锁定</h2>
        <p>为保护站点数据隐私，请在 <strong>Render → Environment</strong> 中添加环境变量：</p>
        <p style="background:#F8FAFC; padding:12px 14px; border-radius:10px; font-family:monospace; color:#0F172A; border:1px solid rgba(15,23,42,0.1);">
          Key: <strong>ANALYTICS_KEY</strong><br/>
          Value: <strong>（你自定义的专属密码）</strong>
        </p>
        <p>保存并等 Render 重启后，回到本页输入密码即可查看实时访问数据。</p>
        """
    else:
        err_html = f'<div style="margin-bottom:12px; padding:10px 12px; border-radius:10px; background:rgba(245,158,11,0.14); color:#B45309; font-size:13.5px; font-weight:600;">{html.escape(error_msg)}</div>' if error_msg else ""
        inner = f"""
        <h2>请输入站长访问密码</h2>
        <p>本页面仅对网站管理员开放，输入你在 Render 设置的 <code>ANALYTICS_KEY</code> 后 30 天内免重复登录。</p>
        {err_html}
        <form method="POST" action="/analytics" style="display:flex; gap:10px; flex-wrap:wrap; margin-top:14px;">
          <input type="password" name="key" required autofocus placeholder="输入站长密码…" style="flex:1; min-width:220px; padding:11px 14px; border-radius:11px; border:1.5px solid rgba(15,23,42,0.16); font-size:15px; outline:none;" />
          <button type="submit" style="border:none; border-radius:11px; padding:11px 24px; font-size:15px; font-weight:700; color:#FFFFFF; background:linear-gradient(135deg,#2563EB,#06B6D4); cursor:pointer;">解锁看板</button>
        </form>
        """
    body = f"""
    <section class="sp-hero">
      <span class="sp-hero-kicker">OWNER ACCESS ONLY · 站长专属权限</span>
      <h1>YasiReading 数据看板已加密保护</h1>
      <p>仅网站管理员输入专属密码后可查看流量统计，普通访客无法访问。</p>
    </section>
    <article class="sp-card" style="max-width:620px; margin:0 auto;">
      {inner}
    </article>
    """
    html_doc = _render_shell(
        title="站长权限验证 — YasiReading",
        description="YasiReading 站长数据看板登录验证",
        canonical_path="/analytics",
        active_nav="home",
        body_html=body,
    )
    return html_doc.replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow" />\n  <meta name="viewport"', 1)


