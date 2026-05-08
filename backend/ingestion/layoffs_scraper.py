"""
Scrapes layoffs.fyi tracker for India-related tech layoffs.
Matches against stack keywords and increments TrendData.layoff_mentions.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import cloudscraper  # type: ignore
from bs4 import BeautifulSoup

from ml.stacks import all_stacks
from models.db import AsyncSessionLocal, NewsItem


LAYOFFS_URL = "https://layoffs.fyi"


def _scrape_sync() -> list[dict]:
    scraper = cloudscraper.create_scraper()
    try:
        resp = scraper.get(LAYOFFS_URL, timeout=20)
        soup = BeautifulSoup(resp.text, "lxml")

        rows = []
        table = soup.find("table")
        if not table:
            return rows

        headers = [th.get_text(strip=True).lower() for th in table.find_all("th")]
        for tr in table.find_all("tr")[1:50]:
            cells = tr.find_all("td")
            if not cells:
                continue
            row = {headers[i]: cells[i].get_text(strip=True) for i in range(min(len(headers), len(cells)))}
            rows.append(row)
        return rows
    except Exception:
        return []


async def run_layoffs_ingestion() -> None:
    loop = asyncio.get_event_loop()
    rows = await loop.run_in_executor(None, _scrape_sync)

    stacks = all_stacks()
    stack_keywords = {s["id"]: [kw.lower() for kw in s["keywords"]] for s in stacks}

    async with AsyncSessionLocal() as db:
        for row in rows:
            company = row.get("company", "")
            location = row.get("location", "") or row.get("country", "") or ""
            notes = row.get("notes", "") or row.get("industry", "") or ""
            date_str = row.get("date", "")

            try:
                pub_dt = datetime.strptime(date_str, "%m/%d/%Y").replace(tzinfo=None)
            except Exception:
                pub_dt = datetime.now(None)

            full_text = f"{company} {location} {notes}".lower()
            is_india = "india" in full_text or "bangalore" in full_text or "hyderabad" in full_text or "pune" in full_text

            for stack_id, keywords in stack_keywords.items():
                if any(kw in full_text for kw in keywords):
                    title = f"Layoff: {company} — {location} ({notes[:80]})"
                    item = NewsItem(
                        stack_id=stack_id,
                        title=title[:500],
                        url=LAYOFFS_URL,
                        source="layoffs.fyi",
                        sentiment=-0.8 if is_india else -0.4,
                        published_at=pub_dt,
                    )
                    db.add(item)

        await db.commit()
