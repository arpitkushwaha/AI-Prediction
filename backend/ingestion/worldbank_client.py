"""
World Bank API — India GDP growth, unemployment rate.
Free, no key required.
"""
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from models.db import AsyncSessionLocal, EconomicData

WB_BASE = "https://api.worldbank.org/v2/country/IN/indicator"
INDICATORS = {
    "NY.GDP.MKTP.KD.ZG": "india_gdp_growth",
    "SL.UEM.TOTL.ZS": "india_unemployment",
}


async def fetch_indicator(indicator_code: str, indicator_name: str) -> list[dict]:
    url = f"{WB_BASE}/{indicator_code}"
    params = {"format": "json", "mrv": 5, "per_page": 5}

    async with httpx.AsyncClient(timeout=20) as client:
        try:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            if len(data) < 2:
                return []
            records = []
            for item in data[1]:
                if item.get("value") is not None:
                    records.append({
                        "indicator": indicator_name,
                        "value": float(item["value"]),
                        "year": int(item["date"]),
                    })
            return records
        except Exception:
            return []


async def run_worldbank_ingestion() -> None:
    all_records: list[dict] = []
    for code, name in INDICATORS.items():
        records = await fetch_indicator(code, name)
        all_records.extend(records)

    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        for rec in all_records:
            date = datetime(rec["year"], 1, 1, tzinfo=None)
            stmt = select(EconomicData).where(
                EconomicData.date == date,
                EconomicData.indicator == rec["indicator"],
            )
            existing = (await db.execute(stmt)).scalar_one_or_none()
            if not existing:
                db.add(EconomicData(
                    date=date,
                    indicator=rec["indicator"],
                    value=rec["value"],
                    source="worldbank",
                ))
        await db.commit()
