from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_db
from core.redis import cache_get, cache_set
from ml.features import get_feature_vector
from ml.insights import generate_insight
from ml.stacks import all_stacks, get_stack
from ml.survival_model import compute_survival
from ml.trend_model import generate_forecast
from models.db import NewsItem, TrendData

router = APIRouter()


@router.get("/stack/{stack_id}/prediction")
async def get_prediction(stack_id: str, db: AsyncSession = Depends(get_db)):
    stack = get_stack(stack_id)
    if not stack:
        raise HTTPException(status_code=404, detail="Stack not found")

    cache_key = f"prediction:{stack_id}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    features = await get_feature_vector(stack_id, db)
    result = compute_survival(stack_id, features)

    recent_news = (
        await db.execute(
            select(NewsItem)
            .where(NewsItem.stack_id == stack_id)
            .order_by(desc(NewsItem.published_at))
            .limit(5)
        )
    ).scalars().all()
    headlines = [n.title for n in recent_news]

    insight = await generate_insight(
        stack_id=stack_id,
        survival_pct=result["survival_pct"],
        trend_direction=result["trend_direction"],
        layoff_risk=result["layoff_risk"],
        recent_headlines=headlines,
    )

    payload = {
        "stack_id": stack_id,
        "name": stack["name"],
        **result,
        "insight": insight,
        "features": {
            "sentiment_30d": features["sentiment_30d"],
            "layoff_mentions_30d": features["layoff_mentions_30d"],
            "offshoring_mentions": features["offshoring_mentions_90d"],
            "data_points": features["data_points"],
        },
    }

    await cache_set(cache_key, payload, ttl=21600)
    return payload


@router.get("/stack/{stack_id}/history")
async def get_history(stack_id: str, db: AsyncSession = Depends(get_db)):
    stack = get_stack(stack_id)
    if not stack:
        raise HTTPException(status_code=404, detail="Stack not found")

    trend_rows = (
        await db.execute(
            select(TrendData)
            .where(TrendData.stack_id == stack_id)
            .order_by(TrendData.date)
        )
    ).scalars().all()

    history_dicts = [
        {"date": t.date, "google_trend_score": t.google_trend_score}
        for t in trend_rows
    ]

    result = generate_forecast(stack_id, stack["seed_survival"], history_dicts)
    return result


@router.get("/compare")
async def compare_stacks(a: str, b: str, db: AsyncSession = Depends(get_db)):
    stack_a = get_stack(a)
    stack_b = get_stack(b)
    if not stack_a or not stack_b:
        raise HTTPException(status_code=404, detail="One or both stacks not found")

    features_a = await get_feature_vector(a, db)
    features_b = await get_feature_vector(b, db)
    result_a = compute_survival(a, features_a)
    result_b = compute_survival(b, features_b)

    return {
        "stack_a": {"id": a, "name": stack_a["name"], "color": stack_a["color"], **result_a},
        "stack_b": {"id": b, "name": stack_b["name"], "color": stack_b["color"], **result_b},
    }


@router.post("/admin/ingest")
async def trigger_ingestion():
    from ingestion.scheduler import run_all_once
    import asyncio
    asyncio.create_task(run_all_once())
    return {"status": "ingestion started"}
