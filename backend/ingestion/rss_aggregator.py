"""
Multi-source RSS + free API aggregator.
Sources (all free, no key):
  - Google News RSS (India-targeted, per-stack queries)
  - YourStory, Inc42, ET Tech, Livemint (India)
  - TechCrunch, VentureBeat, InfoQ, Wired, The Register (international)
  - TechCrunch Layoffs tag
  - Dev.to API
  - Lobste.rs JSON
  - HackerNews Jobs RSS
"""
from __future__ import annotations

import asyncio
import hashlib
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import httpx

from ml.features import compute_sentiment
from ml.stacks import all_stacks, STACK_PROFILES
from models.db import AsyncSessionLocal, NewsItem

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

# ── static RSS feeds ─────────────────────────────────────────────────────────
STATIC_FEEDS: list[dict] = [
    # ── India tech news ────────────────────────────────────────────────────────
    {"url": "https://yourstory.com/feed",                                    "source": "yourstory",      "stack_id": None,            "india": True},
    {"url": "https://inc42.com/feed/",                                       "source": "inc42",          "stack_id": None,            "india": True},
    {"url": "https://economictimes.indiatimes.com/tech/rss.cms",             "source": "et_tech",        "stack_id": None,            "india": True},
    {"url": "https://www.livemint.com/rss/technology",                       "source": "livemint",       "stack_id": None,            "india": True},
    # ── International tech ─────────────────────────────────────────────────────
    {"url": "https://techcrunch.com/feed/",                                  "source": "techcrunch",     "stack_id": None,            "india": False},
    {"url": "https://venturebeat.com/feed/",                                 "source": "venturebeat",    "stack_id": None,            "india": False},
    {"url": "https://feed.infoq.com",                                        "source": "infoq",          "stack_id": None,            "india": False},
    {"url": "https://www.wired.com/feed/rss",                                "source": "wired",          "stack_id": None,            "india": False},
    {"url": "https://www.theregister.com/headlines.atom",                    "source": "theregister",    "stack_id": None,            "india": False},
    {"url": "https://stackoverflow.blog/feed/",                              "source": "so_blog",        "stack_id": None,            "india": False},
    {"url": "https://github.blog/feed/",                                     "source": "github_blog",    "stack_id": None,            "india": False},
    {"url": "https://arstechnica.com/feed/",                                 "source": "arstechnica",    "stack_id": None,            "india": False},
    # ── Layoff trackers ────────────────────────────────────────────────────────
    {"url": "https://techcrunch.com/tag/layoffs/feed/",                      "source": "tc_layoffs",     "stack_id": None,            "india": False},
    # ── HN jobs ────────────────────────────────────────────────────────────────
    {"url": "https://news.ycombinator.com/jobs.rss",                         "source": "hn_jobs",        "stack_id": None,            "india": False},
    # ── Android-specific ───────────────────────────────────────────────────────
    {"url": "https://android-developers.googleblog.com/feeds/posts/default", "source": "android_blog",   "stack_id": "android",       "india": False},
    {"url": "https://9to5google.com/feed/",                                  "source": "9to5google",     "stack_id": "android",       "india": False},
    {"url": "https://www.xda-developers.com/feed/",                          "source": "xda_developers", "stack_id": "android",       "india": False},
    {"url": "https://blog.jetbrains.com/kotlin/feed/",                       "source": "kotlin_blog",    "stack_id": "android",       "india": False},
    # ── iOS-specific ───────────────────────────────────────────────────────────
    {"url": "https://www.swift.org/atom.xml",                                "source": "swift_blog",     "stack_id": "ios",           "india": False},
    {"url": "https://www.hackingwithswift.com/articles/rss",                 "source": "hacking_swift",  "stack_id": "ios",           "india": False},
    {"url": "https://9to5mac.com/feed/",                                     "source": "9to5mac",        "stack_id": "ios",           "india": False},
    # ── .NET-specific ──────────────────────────────────────────────────────────
    {"url": "https://devblogs.microsoft.com/dotnet/feed/",                   "source": "dotnet_blog",    "stack_id": "dotnet",        "india": False},
    {"url": "https://www.infoq.com/dotnet/rss",                              "source": "infoq_dotnet",   "stack_id": "dotnet",        "india": False},
    # ── Java/Spring-specific ───────────────────────────────────────────────────
    {"url": "https://spring.io/blog.atom",                                   "source": "spring_blog",    "stack_id": "java-spring",   "india": False},
    {"url": "https://www.baeldung.com/feed",                                 "source": "baeldung",       "stack_id": "java-spring",   "india": False},
    # ── React/Frontend-specific ────────────────────────────────────────────────
    {"url": "https://javascriptweekly.com/rss/",                             "source": "js_weekly",      "stack_id": "react-frontend","india": False},
    # ── ML/AI-specific ─────────────────────────────────────────────────────────
    {"url": "https://huggingface.co/blog/feed.xml",                          "source": "huggingface",    "stack_id": "ml-engineer",   "india": False},
    {"url": "https://openai.com/blog/rss.xml",                               "source": "openai_blog",    "stack_id": "ml-engineer",   "india": False},
    {"url": "https://pytorch.org/blog/feed.xml",                             "source": "pytorch_blog",   "stack_id": "ml-engineer",   "india": False},
]

INDIA_BONUS = 0.05  # small sentiment bonus for India-sourced articles


def _google_news_url(query: str) -> str:
    return f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-IN&gl=IN&ceid=IN:en"


def _parse_date(raw: str | None) -> datetime:
    if not raw:
        return datetime.utcnow()
    try:
        return parsedate_to_datetime(raw).replace(tzinfo=None)
    except Exception:
        return datetime.utcnow()


def _parse_rss(xml_text: str, source: str, india_bonus: float = 0.0) -> list[dict]:
    items: list[dict] = []
    try:
        root = ET.fromstring(xml_text)
        # handle both RSS and Atom
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        # RSS items
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            url = (item.findtext("link") or "").strip()
            pub = _parse_date(item.findtext("pubDate"))
            if title and url:
                items.append({"title": title, "url": url, "pub": pub, "source": source, "india_bonus": india_bonus})
        # Atom entries
        for entry in root.findall(".//atom:entry", ns):
            title = (entry.findtext("atom:title", namespaces=ns) or "").strip()
            # Prefer rel="alternate" to avoid grabbing comment/feed URLs
            url = ""
            for link_el in entry.findall("atom:link", ns):
                rel  = link_el.get("rel", "alternate")
                href = link_el.get("href", "")
                if rel == "alternate" and href:
                    url = href
                    break
                if rel not in ("self", "replies", "hub") and not url and href:
                    url = href
            if "feeds/" in url and "comments" in url:
                continue
            pub_raw = entry.findtext("atom:published", namespaces=ns) or entry.findtext("atom:updated", namespaces=ns)
            pub = _parse_date(pub_raw)
            if title and url:
                items.append({"title": title, "url": url, "pub": pub, "source": source, "india_bonus": india_bonus})
    except Exception:
        pass
    return items


async def _fetch_rss(client: httpx.AsyncClient, url: str, source: str, india_bonus: float = 0.0) -> list[dict]:
    try:
        resp = await client.get(url, headers=HEADERS, timeout=15, follow_redirects=True)
        if resp.status_code == 200:
            return _parse_rss(resp.text, source, india_bonus)
    except Exception:
        pass
    return []


async def _fetch_devto(client: httpx.AsyncClient, tag: str) -> list[dict]:
    try:
        resp = await client.get(
            "https://dev.to/api/articles",
            params={"tag": tag, "per_page": 20, "top": 1},
            timeout=15,
        )
        if resp.status_code != 200:
            return []
        items = []
        for art in resp.json():
            title = art.get("title") or ""
            url = art.get("url") or ""
            pub_raw = art.get("published_at") or ""
            try:
                pub = datetime.fromisoformat(pub_raw.replace("Z", "")).replace(tzinfo=None)
            except Exception:
                pub = datetime.utcnow()
            if title and url:
                items.append({"title": title, "url": url, "pub": pub, "source": "devto", "india_bonus": 0.0})
        return items
    except Exception:
        return []


async def _fetch_lobsters(client: httpx.AsyncClient) -> list[dict]:
    try:
        resp = await client.get("https://lobste.rs/hottest.json", timeout=15)
        if resp.status_code != 200:
            return []
        items = []
        for story in resp.json()[:30]:
            title = story.get("title") or ""
            url = story.get("url") or story.get("short_id_url") or ""
            pub = datetime.utcnow()
            if title and url:
                items.append({"title": title, "url": url, "pub": pub, "source": "lobsters", "india_bonus": 0.0})
        return items
    except Exception:
        return []


def _match_stacks(title: str, all_stack_keywords: dict[str, list[str]]) -> list[str]:
    tl = title.lower()
    matched = []
    for stack_id, keywords in all_stack_keywords.items():
        if any(kw.lower() in tl for kw in keywords):
            matched.append(stack_id)
    return matched or ["android"]  # fallback to most generic if nothing matches


async def save_articles(articles: list[dict], stack_id: str | None, all_kw: dict[str, list[str]]) -> int:
    saved = 0
    async with AsyncSessionLocal() as db:
        seen_urls: set[str] = set()
        for art in articles:
            title = art["title"][:500]
            url = art["url"][:1000]
            if url in seen_urls:
                continue
            seen_urls.add(url)

            sentiment = compute_sentiment(title) + art.get("india_bonus", 0.0)

            targets = [stack_id] if stack_id else _match_stacks(title, all_kw)
            for sid in targets:
                item = NewsItem(
                    stack_id=sid,
                    title=title,
                    url=url,
                    source=art["source"],
                    sentiment=sentiment,
                    published_at=art["pub"],
                )
                db.add(item)
                saved += 1

        await db.commit()
    return saved


async def run_rss_ingestion() -> int:
    stacks = all_stacks()
    all_kw = {s["id"]: s["keywords"] + s["news_keywords"] for s in stacks}

    async with httpx.AsyncClient() as client:
        # ── 1. static feeds ───────────────────────────────────────────────
        feed_tasks = [
            _fetch_rss(client, f["url"], f["source"], INDIA_BONUS if f["india"] else 0.0)
            for f in STATIC_FEEDS
        ]
        feed_results = await asyncio.gather(*feed_tasks)
        all_articles: list[dict] = []
        for items in feed_results:
            all_articles.extend(items)

        # ── 2. Google News RSS — multiple targeted queries per stack ──────
        gn_queries: list[tuple[str, str]] = []
        for s in stacks:
            kw  = s["keywords"][0]
            kw2 = s["keywords"][1] if len(s["keywords"]) > 1 else kw
            gn_queries.extend([
                (s["id"], f"{kw} developer India jobs layoffs"),
                (s["id"], f"{kw} India hiring offshoring"),
                (s["id"], f"{kw2} India 2025 recruitment"),
                (s["id"], f"{kw} layoffs 2025"),
            ])

        gn_tasks = [
            _fetch_rss(client, _google_news_url(q), "google_news", INDIA_BONUS)
            for _, q in gn_queries
        ]
        gn_results = await asyncio.gather(*gn_tasks)
        # Map results back to stack_ids
        gn_articles_by_stack: dict[str, list[dict]] = {}
        for (stack_id, _), items in zip(gn_queries, gn_results):
            gn_articles_by_stack.setdefault(stack_id, []).extend(items)

        # ── 3. Dev.to (tag-based) ─────────────────────────────────────────
        devto_tags = ["android", "ios", "java", "dotnet", "react", "machinelearning"]
        devto_tasks = [_fetch_devto(client, tag) for tag in devto_tags]
        devto_results = await asyncio.gather(*devto_tasks)
        for items in devto_results:
            all_articles.extend(items)

        # ── 4. Lobste.rs ──────────────────────────────────────────────────
        lobsters = await _fetch_lobsters(client)
        all_articles.extend(lobsters)

    # ── Save static/community articles (match by keyword) ─────────────────
    total = await save_articles(all_articles, None, all_kw)

    # ── Save Google News articles (pre-matched to stack) ──────────────────
    for stack_id, articles in gn_articles_by_stack.items():
        total += await save_articles(articles, stack_id, all_kw)

    return total
