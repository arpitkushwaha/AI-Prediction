"""
Fetches tech news from NewsAPI + HackerNews.
Computes sentiment and stores to DB.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from core.config import settings
from ml.features import compute_sentiment
from ml.stacks import all_stacks
from models.db import AsyncSessionLocal, NewsItem

NEWSAPI_BASE = "https://newsapi.org/v2/everything"
HN_SEARCH = "https://hn.algolia.com/api/v1/search_by_date"


async def fetch_newsapi(query: str, from_date: str) -> list[dict]:
    if not settings.NEWS_API_KEY:
        return []
    params = {
        "q": query,
        "from": from_date,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 20,
        "apiKey": settings.NEWS_API_KEY,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(NEWSAPI_BASE, params=params)
            resp.raise_for_status()
            return resp.json().get("articles", [])
        except Exception:
            return []


async def fetch_hn_mentions(query: str) -> list[dict]:
    params = {"query": query, "tags": "story", "hitsPerPage": 20}
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(HN_SEARCH, params=params)
            resp.raise_for_status()
            return resp.json().get("hits", [])
        except Exception:
            return []


async def ingest_news_for_stack(stack_id: str, keywords: list[str], news_keywords: list[str]) -> int:
    from_date = (datetime.now(None) - timedelta(days=2)).strftime("%Y-%m-%d")
    query = " OR ".join(f'"{kw}"' for kw in news_keywords[:3])

    articles = await fetch_newsapi(query, from_date)

    hn_hits = await fetch_hn_mentions(f"{keywords[0]} India developer")

    saved = 0
    async with AsyncSessionLocal() as db:
        for article in articles:
            title = article.get("title") or ""
            url = article.get("url") or ""
            source = (article.get("source") or {}).get("name", "newsapi")
            pub_raw = article.get("publishedAt") or ""
            try:
                pub_dt = datetime.fromisoformat(pub_raw.replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                pub_dt = datetime.utcnow()

            sentiment = compute_sentiment(title + " " + (article.get("description") or ""))

            item = NewsItem(
                stack_id=stack_id,
                title=title[:500],
                url=url[:1000],
                source=source[:100],
                sentiment=sentiment,
                published_at=pub_dt,
            )
            db.add(item)
            saved += 1

        for hit in hn_hits[:10]:
            title = hit.get("title") or hit.get("story_title") or ""
            url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}"
            created = hit.get("created_at_i")
            pub_dt = datetime.utcfromtimestamp(created) if created else datetime.utcnow()
            sentiment = compute_sentiment(title)

            item = NewsItem(
                stack_id=stack_id,
                title=title[:500],
                url=url[:1000],
                source="hackernews",
                sentiment=sentiment,
                published_at=pub_dt,
            )
            db.add(item)
            saved += 1

        await db.commit()

    return saved


async def run_news_ingestion() -> None:
    stacks = all_stacks()
    tasks = [
        ingest_news_for_stack(s["id"], s["keywords"], s["news_keywords"])
        for s in stacks
    ]
    await asyncio.gather(*tasks)
