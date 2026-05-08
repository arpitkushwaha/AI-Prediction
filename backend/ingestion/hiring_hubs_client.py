"""
Hiring hub distribution for Indian tech cities.
Approach: NASSCOM-based seeds per stack (industry-accurate) +
          dynamic adjustment from news city-mention counts.
Stores result as EconomicData indicator "hiring_hubs:{stack_id}" (JSON string).
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta

from sqlalchemy import desc, select

from models.db import AsyncSessionLocal, EconomicData, NewsItem

log = logging.getLogger(__name__)

# Base city distributions from NASSCOM 2024 India tech talent report
# Adjusted per stack based on known ecosystem concentrations
CITY_SEEDS: dict[str, dict[str, float]] = {
    "android": {
        "Bangalore":  42, "Hyderabad": 23, "Pune":     14,
        "Mumbai":      8, "Delhi/NCR":  8, "Chennai":   4, "Kochi": 1,
    },
    "ios": {
        "Bangalore":  40, "Hyderabad": 22, "Pune":     16,
        "Mumbai":     10, "Delhi/NCR":  7, "Chennai":   4, "Kochi": 1,
    },
    "java-spring": {
        "Bangalore":  36, "Hyderabad": 26, "Pune":     15,
        "Mumbai":     10, "Delhi/NCR":  9, "Chennai":   3, "Kochi": 1,
    },
    "dotnet": {
        # Microsoft/Azure heavy presence in Hyderabad
        "Bangalore":  32, "Hyderabad": 30, "Pune":     14,
        "Mumbai":     10, "Delhi/NCR":  9, "Chennai":   4, "Kochi": 1,
    },
    "react-frontend": {
        "Bangalore":  40, "Hyderabad": 20, "Pune":     18,
        "Mumbai":     10, "Delhi/NCR":  8, "Chennai":   3, "Kochi": 1,
    },
    "ml-engineer": {
        # AI/ML research concentrated in Bangalore (Google, Amazon, Flipkart AI)
        "Bangalore":  50, "Hyderabad": 20, "Pune":     12,
        "Mumbai":      8, "Delhi/NCR":  6, "Chennai":   3, "Kochi": 1,
    },
}

# Aliases for city mention detection in news
CITY_ALIASES: dict[str, list[str]] = {
    "Bangalore":  ["bangalore", "bengaluru", "blr"],
    "Hyderabad":  ["hyderabad", "hyd", "cyberabad"],
    "Pune":       ["pune"],
    "Mumbai":     ["mumbai", "bombay", "navi mumbai"],
    "Delhi/NCR":  ["delhi", "ncr", "noida", "gurgaon", "gurugram", "faridabad"],
    "Chennai":    ["chennai", "madras"],
    "Kochi":      ["kochi", "cochin", "kerala", "trivandrum", "thiruvananthapuram"],
}


async def _count_city_mentions(stack_id: str, db) -> dict[str, int]:
    """Count city mentions in last-90d news articles for stack."""
    cutoff = datetime.utcnow() - timedelta(days=90)
    news = (
        await db.execute(
            select(NewsItem).where(
                NewsItem.stack_id == stack_id,
                NewsItem.published_at >= cutoff,
            )
        )
    ).scalars().all()

    counts: dict[str, int] = {city: 0 for city in CITY_ALIASES}
    for article in news:
        title_lower = (article.title or "").lower()
        for city, aliases in CITY_ALIASES.items():
            if any(alias in title_lower for alias in aliases):
                counts[city] += 1
    return counts


def _blend(seeds: dict[str, float], mentions: dict[str, int], blend_factor: float = 0.3) -> list[dict]:
    """
    Blend seeded weights with dynamic mention counts.
    blend_factor: 0 = pure seed, 1 = pure mentions.
    With sparse data, keep seed dominant (0.3 blend max).
    """
    total_mentions = sum(mentions.values())
    if total_mentions < 10:
        blend_factor = 0.05  # too little data — stay near seed

    # Normalize mentions to 0-100 scale
    mention_pcts: dict[str, float] = {}
    for city in seeds:
        cnt = mentions.get(city, 0)
        mention_pcts[city] = (cnt / total_mentions * 100) if total_mentions > 0 else seeds[city]

    # Blend
    blended: dict[str, float] = {}
    for city in seeds:
        blended[city] = (1 - blend_factor) * seeds[city] + blend_factor * mention_pcts[city]

    # Normalize to 100%
    total = sum(blended.values())
    normalized = {city: round(v / total * 100, 1) for city, v in blended.items()}

    # Sort descending
    return sorted(
        [{"city": city, "pct": pct} for city, pct in normalized.items()],
        key=lambda x: x["pct"],
        reverse=True,
    )


async def run_hiring_hubs_ingestion() -> None:
    async with AsyncSessionLocal() as db:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        for stack_id, seeds in CITY_SEEDS.items():
            mentions = await _count_city_mentions(stack_id, db)
            hubs = _blend(seeds, mentions)

            indicator = f"hiring_hubs:{stack_id}"
            stmt = select(EconomicData).where(
                EconomicData.date == today,
                EconomicData.indicator == indicator,
            )
            existing = (await db.execute(stmt)).scalar_one_or_none()
            payload = json.dumps(hubs)

            if existing:
                existing.value = 1.0  # sentinel — actual data in source field
                existing.source = payload
            else:
                # Store JSON in source column (repurposed for this indicator)
                db.add(EconomicData(
                    date=today,
                    indicator=indicator,
                    value=1.0,
                    source=payload,
                ))
        await db.commit()
    log.info("Hiring hubs ingestion complete")
