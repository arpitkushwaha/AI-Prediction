"""
Latest Developments ingestion:
  - Official tech blog RSS feeds (per-stack)
  - GitHub releases for key repos
  - Classifies into: release, announcement, tutorial, funding, event
"""
from __future__ import annotations

import asyncio
import logging
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

import httpx
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy import select

from core.config import settings
from models.db import AsyncSessionLocal, StackDevelopment

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
}

# Official blog + release feeds per stack
STACK_FEEDS: dict[str, list[dict]] = {
    "android": [
        {"url": "https://android-developers.googleblog.com/feeds/posts/default",   "source": "android_blog",    "dev_type": "announcement"},
        {"url": "https://blog.jetbrains.com/kotlin/feed/",                         "source": "kotlin_blog",     "dev_type": "release"},
        {"url": "https://www.xda-developers.com/feed/",                            "source": "xda_developers",  "dev_type": "news"},
        {"url": "https://9to5google.com/feed/",                                    "source": "9to5google",      "dev_type": "news"},
    ],
    "ios": [
        {"url": "https://www.swift.org/atom.xml",                                  "source": "swift_blog",      "dev_type": "release"},
        {"url": "https://www.hackingwithswift.com/articles/rss",                   "source": "hacking_swift",   "dev_type": "tutorial"},
        {"url": "https://9to5mac.com/feed/",                                       "source": "9to5mac",         "dev_type": "news"},
        {"url": "https://developer.apple.com/news/releases/rss/releases.rss",      "source": "apple_releases",  "dev_type": "release"},
    ],
    "java-spring": [
        {"url": "https://spring.io/blog.atom",                                     "source": "spring_blog",     "dev_type": "announcement"},
        {"url": "https://www.baeldung.com/feed",                                   "source": "baeldung",        "dev_type": "tutorial"},
        {"url": "https://blog.jetbrains.com/idea/feed/",                           "source": "jetbrains_idea",  "dev_type": "release"},
    ],
    "dotnet": [
        {"url": "https://devblogs.microsoft.com/dotnet/feed/",                     "source": "dotnet_blog",     "dev_type": "announcement"},
        {"url": "https://www.infoq.com/dotnet/rss",                                "source": "infoq_dotnet",    "dev_type": "news"},
        {"url": "https://blog.cwa.me.uk/feed/",                                    "source": "morning_brew_net","dev_type": "news"},
    ],
    "react-frontend": [
        {"url": "https://react.dev/rss.xml",                                       "source": "react_blog",      "dev_type": "announcement"},
        {"url": "https://javascriptweekly.com/rss/",                               "source": "js_weekly",       "dev_type": "news"},
        {"url": "https://thenewstack.io/blog/feed/",                               "source": "thenewstack",     "dev_type": "news"},
    ],
    "ml-engineer": [
        {"url": "https://huggingface.co/blog/feed.xml",                            "source": "huggingface_blog","dev_type": "announcement"},
        {"url": "https://openai.com/blog/rss.xml",                                 "source": "openai_blog",     "dev_type": "announcement"},
        {"url": "https://pytorch.org/blog/feed.xml",                               "source": "pytorch_blog",    "dev_type": "release"},
        {"url": "https://blog.google/technology/ai/rss/",                          "source": "google_ai_blog",  "dev_type": "announcement"},
    ],
}

# GitHub repos for release tracking
STACK_GITHUB_REPOS: dict[str, list[dict]] = {
    "android":        [{"repo": "JetBrains/kotlin",          "label": "Kotlin"},
                       {"repo": "google/accompanist",        "label": "Accompanist"}],
    "ios":            [{"repo": "apple/swift",               "label": "Swift"},
                       {"repo": "nicklockwood/SwiftyJSON",   "label": "SwiftyJSON"}],
    "java-spring":    [{"repo": "spring-projects/spring-boot","label": "Spring Boot"},
                       {"repo": "quarkusio/quarkus",         "label": "Quarkus"}],
    "dotnet":         [{"repo": "dotnet/runtime",            "label": ".NET Runtime"},
                       {"repo": "dotnet/aspnetcore",         "label": "ASP.NET Core"}],
    "react-frontend": [{"repo": "facebook/react",            "label": "React"},
                       {"repo": "vercel/next.js",            "label": "Next.js"}],
    "ml-engineer":    [{"repo": "huggingface/transformers",  "label": "Transformers"},
                       {"repo": "pytorch/pytorch",           "label": "PyTorch"},
                       {"repo": "langchain-ai/langchain",    "label": "LangChain"}],
}

RELEASE_KEYWORDS = {"release", "version", "v2.", "v3.", "v4.", "v5.", "launch", "stable", "ga", "lts"}
TUTORIAL_KEYWORDS = {"how to", "guide", "tutorial", "getting started", "introduction", "learn"}
FUNDING_KEYWORDS  = {"funding", "raised", "series", "investment", "crore", "million"}
EVENT_KEYWORDS    = {"conference", "summit", "devfest", "wwdc", "google i/o", "build", "connect"}


def _classify(title: str, default_type: str) -> str:
    tl = title.lower()
    if any(kw in tl for kw in RELEASE_KEYWORDS):
        return "release"
    if any(kw in tl for kw in TUTORIAL_KEYWORDS):
        return "tutorial"
    if any(kw in tl for kw in FUNDING_KEYWORDS):
        return "funding"
    if any(kw in tl for kw in EVENT_KEYWORDS):
        return "event"
    return default_type


def _parse_date(raw: str | None) -> datetime:
    if not raw:
        return datetime.utcnow()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(raw[:25], fmt[:len(raw)]).replace(tzinfo=None)
        except Exception:
            pass
    try:
        return parsedate_to_datetime(raw).replace(tzinfo=None)
    except Exception:
        pass
    return datetime.utcnow()


def _parse_feed(xml_text: str, source: str, default_type: str) -> list[dict]:
    items: list[dict] = []
    try:
        root = ET.fromstring(xml_text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        cutoff = datetime.utcnow() - timedelta(days=30)

        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            url   = (item.findtext("link")  or "").strip()
            pub   = _parse_date(item.findtext("pubDate"))
            if title and url and pub >= cutoff:
                items.append({"title": title, "url": url, "pub": pub,
                              "source": source, "dev_type": _classify(title, default_type)})

        for entry in root.findall(".//atom:entry", ns):
            title = (entry.findtext("atom:title", namespaces=ns) or "").strip()
            # Prefer rel="alternate" (article URL) over rel="self"/"replies" (feed/comments URL)
            url = ""
            for link_el in entry.findall("atom:link", ns):
                rel  = link_el.get("rel", "alternate")
                href = link_el.get("href", "")
                if rel == "alternate" and href:
                    url = href
                    break
                if rel not in ("self", "replies", "hub") and not url and href:
                    url = href
            # Skip feed/comment URLs
            if "feeds/" in url and "comments" in url:
                continue
            pub_raw = (entry.findtext("atom:published", namespaces=ns) or
                       entry.findtext("atom:updated",   namespaces=ns) or "")
            pub = _parse_date(pub_raw)
            if title and url and pub >= cutoff:
                items.append({"title": title, "url": url, "pub": pub,
                              "source": source, "dev_type": _classify(title, default_type)})
    except Exception:
        pass
    return items


async def _fetch_feed(client: httpx.AsyncClient, url: str, source: str, default_type: str) -> list[dict]:
    try:
        resp = await client.get(url, headers=HEADERS, timeout=15, follow_redirects=True)
        if resp.status_code == 200:
            return _parse_feed(resp.text, source, default_type)
    except Exception:
        pass
    return []


async def _fetch_github_releases(client: httpx.AsyncClient, repo: str, label: str) -> list[dict]:
    headers = {**HEADERS}
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"token {settings.GITHUB_TOKEN}"
    try:
        resp = await client.get(
            f"https://api.github.com/repos/{repo}/releases",
            params={"per_page": 3},
            headers=headers,
            timeout=15,
        )
        if resp.status_code != 200:
            return []
        cutoff = datetime.utcnow() - timedelta(days=60)
        items = []
        for rel in resp.json():
            if rel.get("draft") or rel.get("prerelease"):
                continue
            pub = _parse_date(rel.get("published_at", ""))
            if pub < cutoff:
                continue
            name = rel.get("name") or rel.get("tag_name") or ""
            items.append({
                "title": f"{label} {name} Released",
                "url":   rel.get("html_url", ""),
                "pub":   pub,
                "source": "github_releases",
                "dev_type": "release",
            })
        return items
    except Exception:
        return []


async def _save_developments(items: list[dict], stack_id: str) -> int:
    saved = 0
    async with AsyncSessionLocal() as db:
        seen: set[str] = set()
        for item in items:
            url = (item["url"] or "")[:1000]
            if not url or url in seen:
                continue
            seen.add(url)
            # check existing
            stmt = select(StackDevelopment).where(
                StackDevelopment.url == url,
                StackDevelopment.stack_id == stack_id,
            )
            existing = (await db.execute(stmt)).scalar_one_or_none()
            if not existing:
                db.add(StackDevelopment(
                    stack_id=stack_id,
                    title=(item["title"] or "")[:500],
                    url=url,
                    source=item["source"],
                    dev_type=item["dev_type"],
                    summary="",
                    published_at=item["pub"],
                ))
                saved += 1
        await db.commit()
    return saved


async def run_developments_ingestion() -> int:
    total = 0
    async with httpx.AsyncClient() as client:
        for stack_id, feeds in STACK_FEEDS.items():
            feed_tasks = [_fetch_feed(client, f["url"], f["source"], f["dev_type"]) for f in feeds]
            feed_results = await asyncio.gather(*feed_tasks)
            items = [art for batch in feed_results for art in batch]

            # GitHub releases
            gh_repos = STACK_GITHUB_REPOS.get(stack_id, [])
            gh_tasks = [_fetch_github_releases(client, r["repo"], r["label"]) for r in gh_repos]
            gh_results = await asyncio.gather(*gh_tasks)
            for batch in gh_results:
                items.extend(batch)

            total += await _save_developments(items, stack_id)

    log.info(f"Developments ingestion complete — {total} new items")
    return total
