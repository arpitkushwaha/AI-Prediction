from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from models.db import EconomicData, NewsItem, TrendData


POSITIVE_WORDS = {
    "hiring", "growth", "boom", "surge", "demand", "opportunity", "expanding",
    "thriving", "raise", "promotion", "funding", "hot", "rising", "increase",
    "soaring", "bullish", "strong", "robust", "record", "breakthrough", "unicorn",
    "investment", "offshoring", "outsourcing", "india", "bangalore", "hyderabad", "pune"
}

NEGATIVE_WORDS = {
    "layoff", "laid", "firing", "downsizing", "decline", "doom", "obsolete",
    "dying", "replaced", "freeze", "cut", "reducing", "recession", "slowdown",
    "unemployed", "automation", "ai replacing", "outsourced away", "dead", "dying"
}


def compute_sentiment(text: str) -> float:
    words = text.lower().split()
    pos = sum(1 for w in words if w in POSITIVE_WORDS)
    neg = sum(1 for w in words if w in NEGATIVE_WORDS)
    total = len(words) or 1
    return (pos - neg) / total


async def get_feature_vector(stack_id: str, db: AsyncSession) -> dict:
    now = datetime.utcnow()
    d30 = now - timedelta(days=30)
    d90 = now - timedelta(days=90)

    news_30d = (
        await db.execute(
            select(NewsItem)
            .where(NewsItem.stack_id == stack_id)
            .where(NewsItem.published_at >= d30)
        )
    ).scalars().all()

    news_90d = (
        await db.execute(
            select(NewsItem)
            .where(NewsItem.stack_id == stack_id)
            .where(NewsItem.published_at >= d90)
        )
    ).scalars().all()

    sentiment_30d = float(np.mean([n.sentiment for n in news_30d])) if news_30d else 0.0
    sentiment_90d = float(np.mean([n.sentiment for n in news_90d])) if news_90d else 0.0

    layoff_mentions_30d = sum(
        1 for n in news_30d
        if any(w in (n.title or "").lower() for w in ["layoff", "laid off", "fired", "downsizing"])
    )

    offshoring_mentions = sum(
        1 for n in news_90d
        if any(w in (n.title or "").lower() for w in ["india", "offshore", "outsource"])
    )

    trends = (
        await db.execute(
            select(TrendData)
            .where(TrendData.stack_id == stack_id)
            .order_by(TrendData.date.desc())
            .limit(90)
        )
    ).scalars().all()

    if len(trends) >= 30:
        recent_trend = float(np.mean([t.google_trend_score for t in trends[:30]]))
        older_trend = float(np.mean([t.google_trend_score for t in trends[30:60]])) if len(trends) >= 60 else recent_trend
        trend_delta_30d = recent_trend - older_trend
        github_growth = float(np.mean([t.github_activity for t in trends[:30]])) - float(np.mean([t.github_activity for t in trends[30:60]])) if len(trends) >= 60 else 0.0
    else:
        recent_trend = float(np.mean([t.google_trend_score for t in trends])) if trends else 50.0
        trend_delta_30d = 0.0
        github_growth = 0.0

    econ = (
        await db.execute(
            select(EconomicData)
            .where(EconomicData.indicator == "india_gdp_growth")
            .order_by(EconomicData.date.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    economic_health = float(econ.value) if econ else 6.5

    # Nifty IT 30d change as India IT sector health signal
    nifty_row = (
        await db.execute(
            select(EconomicData)
            .where(EconomicData.indicator == "nifty_it_change")
            .order_by(EconomicData.date.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    nifty_it_change = float(nifty_row.value) if nifty_row else 0.0

    hn_mentions_30d = sum(t.hn_mentions for t in trends[:30]) if trends else 0

    # Reddit activity (mean over last 30 trend rows that have a value)
    reddit_vals = [t.reddit_activity for t in trends[:30] if t.reddit_activity is not None]
    reddit_activity = float(np.mean(reddit_vals)) if reddit_vals else 50.0

    # Package downloads (mean over last 30 rows with value)
    pkg_vals = [t.package_downloads_norm for t in trends[:30] if t.package_downloads_norm is not None]
    package_downloads = float(np.mean(pkg_vals)) if pkg_vals else 50.0

    return {
        "sentiment_30d": sentiment_30d,
        "sentiment_90d": sentiment_90d,
        "layoff_mentions_30d": layoff_mentions_30d,
        "offshoring_mentions_90d": offshoring_mentions,
        "trend_score": recent_trend,
        "trend_delta_30d": trend_delta_30d,
        "github_growth": github_growth,
        "hn_mentions_30d": hn_mentions_30d,
        "economic_health": economic_health,
        "nifty_it_change": nifty_it_change,
        "reddit_activity": reddit_activity,
        "package_downloads": package_downloads,
        "data_points": len(trends),
    }
