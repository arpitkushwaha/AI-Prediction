from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_db
from models.db import EconomicData, NewsItem, StackDevelopment
from ml.stacks import all_stacks, get_stack

router = APIRouter()


@router.get("/stacks")
async def list_stacks():
    return [
        {
            "id": s["id"],
            "name": s["name"],
            "icon": s["icon"],
            "description": s["description"],
            "color": s["color"],
        }
        for s in all_stacks()
    ]


@router.get("/stack/{stack_id}")
async def get_stack_detail(stack_id: str, db: AsyncSession = Depends(get_db)):
    stack = get_stack(stack_id)
    if not stack:
        raise HTTPException(status_code=404, detail="Stack not found")

    news = (
        await db.execute(
            select(NewsItem)
            .where(NewsItem.stack_id == stack_id)
            .order_by(desc(NewsItem.published_at))
            .limit(20)
        )
    ).scalars().all()

    return {
        "id": stack["id"],
        "name": stack["name"],
        "icon": stack["icon"],
        "description": stack["description"],
        "color": stack["color"],
        "keywords": stack["keywords"],
        "news": [
            {
                "title": n.title,
                "url": n.url,
                "source": n.source,
                "sentiment": n.sentiment,
                "published_at": n.published_at.isoformat() if n.published_at else None,
            }
            for n in news
        ],
    }


@router.get("/economic")
async def economic_context(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(
            select(EconomicData).order_by(desc(EconomicData.date))
        )
    ).scalars().all()

    data: dict = {}
    for r in rows:
        if r.indicator not in data:
            data[r.indicator] = {"value": r.value, "date": r.date.strftime("%Y-%m-%d")}

    # Compose real-time economic context
    nifty_value  = data.get("nifty_it_value",  {}).get("value")
    nifty_change = data.get("nifty_it_change", {}).get("value", 0.0)
    rbi_rate     = data.get("rbi_repo_rate",   {}).get("value", 6.25)
    funding_idx  = data.get("india_startup_funding_index", {}).get("value", 50.0)

    # IT sector label from Nifty IT 30d change
    if nifty_change is not None:
        if nifty_change > 3:
            it_label, it_up = "Bullish", True
        elif nifty_change > 0:
            it_label, it_up = "Positive", True
        elif nifty_change > -3:
            it_label, it_up = "Flat", False
        else:
            it_label, it_up = "Bearish", False
    else:
        it_label, it_up = "Strong", True  # fallback

    return {
        "india_gdp_growth":    data.get("india_gdp_growth",    {"value": 6.5,  "date": "2024-01-01"}),
        "india_unemployment":  data.get("india_unemployment",   {"value": 7.2,  "date": "2024-01-01"}),
        "nifty_it": {
            "value":     nifty_value,
            "change_30d": round(nifty_change, 2),
            "date":      data.get("nifty_it_value", {}).get("date", ""),
            "label":     it_label,
            "up":        it_up,
        },
        "rbi_repo_rate": {
            "value": rbi_rate,
            "date":  data.get("rbi_repo_rate", {}).get("date", ""),
        },
        "india_startup_funding": {
            "index": funding_idx,
            "label": "High" if funding_idx > 60 else ("Moderate" if funding_idx > 30 else "Low"),
        },
    }


@router.get("/stack/{stack_id}/hiring-hubs")
async def get_hiring_hubs(stack_id: str, db: AsyncSession = Depends(get_db)):
    import json as _json
    stack = get_stack(stack_id)
    if not stack:
        raise HTTPException(status_code=404, detail="Stack not found")

    # Latest hiring hub record
    row = (
        await db.execute(
            select(EconomicData)
            .where(EconomicData.indicator == f"hiring_hubs:{stack_id}")
            .order_by(desc(EconomicData.date))
            .limit(1)
        )
    ).scalar_one_or_none()

    if row and row.source:
        try:
            return _json.loads(row.source)
        except Exception:
            pass

    # Fallback: return seeded data if not yet ingested
    from ingestion.hiring_hubs_client import CITY_SEEDS, _blend
    seeds = CITY_SEEDS.get(stack_id, CITY_SEEDS["react-frontend"])
    return _blend(seeds, {}, blend_factor=0.0)


@router.get("/stack/{stack_id}/developments")
async def get_developments(stack_id: str, db: AsyncSession = Depends(get_db)):
    stack = get_stack(stack_id)
    if not stack:
        raise HTTPException(status_code=404, detail="Stack not found")

    devs = (
        await db.execute(
            select(StackDevelopment)
            .where(StackDevelopment.stack_id == stack_id)
            .order_by(desc(StackDevelopment.published_at))
            .limit(15)
        )
    ).scalars().all()

    return [
        {
            "title":        d.title,
            "url":          d.url,
            "source":       d.source,
            "dev_type":     d.dev_type,
            "summary":      d.summary,
            "published_at": d.published_at.isoformat() if d.published_at else None,
        }
        for d in devs
    ]
