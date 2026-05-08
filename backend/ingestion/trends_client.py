"""
Google Trends via pytrends — fetches weekly interest per stack keyword.
Stores to TrendData table.
"""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

from pytrends.request import TrendReq  # type: ignore

from ml.stacks import all_stacks
from models.db import AsyncSessionLocal, TrendData


def _fetch_trends_sync(keyword: str, timeframe: str = "today 3-m") -> list[dict]:
    pytrends = TrendReq(hl="en-IN", tz=330, timeout=(10, 30))
    try:
        pytrends.build_payload([keyword], timeframe=timeframe, geo="IN")
        df = pytrends.interest_over_time()
        if df is None or df.empty:
            return []
        return [
            {"date": str(idx.date()), "value": float(row[keyword])}
            for idx, row in df.iterrows()
            if keyword in df.columns
        ]
    except Exception:
        return []


async def fetch_trends(keyword: str) -> list[dict]:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _fetch_trends_sync, keyword)


async def ingest_trends_for_stack(stack_id: str, keyword: str) -> int:
    rows = await fetch_trends(keyword)
    if not rows:
        return 0

    saved = 0
    async with AsyncSessionLocal() as db:
        for row in rows:
            try:
                date = datetime.strptime(row["date"], "%Y-%m-%d")
            except Exception:
                continue

            existing = await db.get(TrendData, None)

            from sqlalchemy import select
            stmt = select(TrendData).where(
                TrendData.stack_id == stack_id,
                TrendData.date == date,
            )
            result = await db.execute(stmt)
            existing_row = result.scalar_one_or_none()

            if existing_row:
                existing_row.google_trend_score = row["value"]
            else:
                td = TrendData(
                    stack_id=stack_id,
                    date=date,
                    google_trend_score=row["value"],
                )
                db.add(td)
                saved += 1

        await db.commit()

    return saved


async def run_trends_ingestion() -> None:
    stacks = all_stacks()
    for stack in stacks:
        keyword = stack["keywords"][0]
        await ingest_trends_for_stack(stack["id"], keyword)
        await asyncio.sleep(2)
