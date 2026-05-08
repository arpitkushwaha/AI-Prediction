"""
Reddit JSON API — no auth required for public subreddits.
Fetches hot posts, computes activity score, stores in TrendData.reddit_activity.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

import httpx
from sqlalchemy import select

from ml.stacks import STACK_PROFILES
from models.db import AsyncSessionLocal, TrendData

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "TechPulseIndia/1.0 (India tech job predictor; contact: admin@techpulse.in)",
    "Accept": "application/json",
}

STACK_SUBREDDITS: dict[str, list[str]] = {
    "android":        ["androiddev", "Android", "Kotlin"],
    "ios":            ["iOSProgramming", "swift", "SwiftUI"],
    "java-spring":    ["java", "SpringBoot", "microservices"],
    "dotnet":         ["dotnet", "csharp", "aspnet"],
    "react-frontend": ["reactjs", "nextjs", "webdev"],
    "ml-engineer":    ["MachineLearning", "LocalLLaMA", "deeplearning", "artificial"],
}


async def _fetch_subreddit(client: httpx.AsyncClient, subreddit: str) -> list[dict]:
    try:
        resp = await client.get(
            f"https://www.reddit.com/r/{subreddit}/hot.json",
            params={"limit": 25},
            headers=HEADERS,
            timeout=15,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        posts = data.get("data", {}).get("children", [])
        results = []
        for p in posts:
            d = p.get("data", {})
            if d.get("stickied"):
                continue
            results.append({
                "title": d.get("title", ""),
                "score": d.get("score", 0),
                "num_comments": d.get("num_comments", 0),
                "created_utc": d.get("created_utc", 0),
                "url": f"https://reddit.com{d.get('permalink', '')}",
                "subreddit": subreddit,
            })
        return results
    except Exception as e:
        log.warning(f"Reddit fetch failed for r/{subreddit}: {e}")
        return []


def _compute_activity_score(posts: list[dict]) -> float:
    """Hot score proxy: normalized sum of (score + comments*2) for recent posts."""
    if not posts:
        return 0.0
    cutoff = datetime.utcnow().timestamp() - 86400 * 7  # last 7 days
    recent = [p for p in posts if p.get("created_utc", 0) > cutoff]
    if not recent:
        recent = posts[:10]
    total = sum(p["score"] + p["num_comments"] * 2 for p in recent)
    return min(total / 100.0, 100.0)  # normalize to 0-100


async def run_reddit_ingestion() -> None:
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    async with httpx.AsyncClient() as client:
        for stack_id, subreddits in STACK_SUBREDDITS.items():
            tasks = [_fetch_subreddit(client, sr) for sr in subreddits]
            results = await asyncio.gather(*tasks)
            all_posts = [p for batch in results for p in batch]
            activity = _compute_activity_score(all_posts)

            async with AsyncSessionLocal() as db:
                stmt = select(TrendData).where(
                    TrendData.stack_id == stack_id,
                    TrendData.date == today,
                )
                row = (await db.execute(stmt)).scalar_one_or_none()
                if row:
                    row.reddit_activity = activity
                else:
                    db.add(TrendData(
                        stack_id=stack_id,
                        date=today,
                        google_trend_score=50.0,
                        reddit_activity=activity,
                    ))
                await db.commit()

            # Respectful delay between stacks
            await asyncio.sleep(2)

    log.info("Reddit ingestion complete")
