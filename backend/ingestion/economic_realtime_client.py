"""
Real-time India economic indicators:
  - Nifty IT index (Yahoo Finance — free, no auth)
  - RBI repo rate (scraped from RBI press releases)
  - India startup funding proxy (funding news count from already-ingested RSS)
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta

import httpx
from sqlalchemy import select

from models.db import AsyncSessionLocal, EconomicData, NewsItem

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}

# Known RBI repo rate (updated via scraper; fallback if scrape fails)
_KNOWN_RBI_RATE = 6.25  # percent, as of 2025


async def fetch_nifty_it() -> dict | None:
    """
    Fetch Nifty IT index via Yahoo Finance chart API.
    Symbol: ^CNXIT (NSE Nifty IT index)
    """
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%5ECNXIT"
    params = {"range": "1mo", "interval": "1d", "includeTimestamps": True}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(url, params=params, headers=HEADERS, follow_redirects=True)
            if resp.status_code != 200:
                log.warning(f"Yahoo Finance returned {resp.status_code}")
                return None
            data = resp.json()
            result = data.get("chart", {}).get("result", [])
            if not result:
                return None
            chart = result[0]
            closes = chart.get("indicators", {}).get("quote", [{}])[0].get("close", [])
            timestamps = chart.get("timestamp", [])
            closes = [c for c in closes if c is not None]
            if len(closes) < 2:
                return None
            current = closes[-1]
            month_ago = closes[0]
            change_30d = ((current - month_ago) / month_ago) * 100 if month_ago else 0.0
            return {
                "value": round(current, 2),
                "change_30d": round(change_30d, 2),
                "date": datetime.utcnow().strftime("%Y-%m-%d"),
            }
    except Exception as e:
        log.warning(f"Nifty IT fetch failed: {e}")
        return None


async def fetch_rbi_rate() -> float | None:
    """
    Scrape RBI repo rate from RBI key rates page.
    Falls back to _KNOWN_RBI_RATE.
    """
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                "https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=59750",
                headers={"User-Agent": HEADERS["User-Agent"]},
                follow_redirects=True,
            )
            text = resp.text
            # Look for "Repo Rate" + percentage pattern
            match = re.search(r"[Rr]epo\s+[Rr]ate[^0-9]{0,30}(\d+\.?\d*)\s*%", text)
            if match:
                return float(match.group(1))
    except Exception:
        pass

    # Fallback: parse from Google News for rate change headlines
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                "https://news.google.com/rss/search?q=RBI+repo+rate+India&hl=en-IN&gl=IN&ceid=IN:en",
                headers={"User-Agent": HEADERS["User-Agent"]},
                follow_redirects=True,
            )
            text = resp.text
            match = re.search(r"(\d+\.?\d*)\s*%\s*repo\s*rate", text, re.IGNORECASE)
            if not match:
                match = re.search(r"repo\s*rate\s*(?:at|to|of|cut|hiked\s*to)\s*(\d+\.?\d*)\s*%", text, re.IGNORECASE)
            if match:
                return float(match.group(1))
    except Exception:
        pass

    return None


async def fetch_startup_funding_index(db) -> float:
    """
    Count recent India startup funding mentions in news as a proxy for funding health.
    Returns a 0-100 score based on article count over last 30 days.
    """
    d30 = datetime.utcnow() - timedelta(days=30)
    FUNDING_KEYWORDS = ["funding", "raised", "series a", "series b", "series c",
                        "seed round", "investment", "crore", "million dollar"]
    INDIA_KEYWORDS = ["india", "indian", "bangalore", "hyderabad", "pune", "mumbai"]
    try:
        news = (
            await db.execute(
                select(NewsItem)
                .where(NewsItem.published_at >= d30)
                .where(NewsItem.source.in_(["yourstory", "inc42", "et_tech", "livemint"]))
            )
        ).scalars().all()
        count = sum(
            1 for n in news
            if any(kw in (n.title or "").lower() for kw in FUNDING_KEYWORDS)
            and any(kw in (n.title or "").lower() for kw in INDIA_KEYWORDS)
        )
        return min(count * 5, 100.0)  # 20 articles = 100%
    except Exception:
        return 50.0


async def run_economic_realtime_ingestion() -> None:
    nifty = await fetch_nifty_it()
    rbi_rate = await fetch_rbi_rate()

    async with AsyncSessionLocal() as db:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        funding_index = await fetch_startup_funding_index(db)

        records = []

        if nifty:
            records.append(("nifty_it_value",  nifty["value"],     "yahoo_finance"))
            records.append(("nifty_it_change", nifty["change_30d"], "yahoo_finance"))

        actual_rate = rbi_rate or _KNOWN_RBI_RATE
        records.append(("rbi_repo_rate", actual_rate, "rbi_scraper" if rbi_rate else "hardcoded"))
        records.append(("india_startup_funding_index", funding_index, "news_proxy"))

        for indicator, value, source in records:
            stmt = select(EconomicData).where(
                EconomicData.date == today,
                EconomicData.indicator == indicator,
            )
            existing = (await db.execute(stmt)).scalar_one_or_none()
            if existing:
                existing.value = value
                existing.source = source
            else:
                db.add(EconomicData(
                    date=today,
                    indicator=indicator,
                    value=value,
                    source=source,
                ))
        await db.commit()

    log.info(f"Economic realtime ingestion complete — nifty={nifty}, rbi={actual_rate}%")
