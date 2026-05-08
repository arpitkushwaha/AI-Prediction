"""
GitHub API — tracks repo creation trends per language as a proxy for developer activity.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from core.config import settings
from ml.stacks import all_stacks
from models.db import AsyncSessionLocal, TrendData

GITHUB_API = "https://api.github.com/search/repositories"


async def fetch_repo_count(language: str, days_ago: int = 7) -> int:
    since = (datetime.utcnow() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
    query = f"language:{language} created:>{since}"
    headers = {"Accept": "application/vnd.github+json"}
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(GITHUB_API, params={"q": query, "per_page": 1}, headers=headers)
            resp.raise_for_status()
            return resp.json().get("total_count", 0)
        except Exception:
            return 0


async def ingest_github_for_stack(stack_id: str, languages: list[str]) -> None:
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    counts = await asyncio.gather(*[fetch_repo_count(lang) for lang in languages[:2]])
    total = sum(counts)

    baseline_counts = await asyncio.gather(*[fetch_repo_count(lang, days_ago=30) for lang in languages[:2]])
    baseline = sum(baseline_counts) / 4 or 1

    activity = min(100.0, (total / baseline) * 50) if baseline else 50.0

    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        stmt = select(TrendData).where(TrendData.stack_id == stack_id, TrendData.date == today)
        existing = (await db.execute(stmt)).scalar_one_or_none()

        if existing:
            existing.github_activity = activity
        else:
            td = TrendData(stack_id=stack_id, date=today, github_activity=activity)
            db.add(td)

        await db.commit()


async def run_github_ingestion() -> None:
    stacks = all_stacks()
    for stack in stacks:
        await ingest_github_for_stack(stack["id"], stack["languages"])
        await asyncio.sleep(1)
