from datetime import datetime

from sqlalchemy import (
    Column, DateTime, Float, Integer, String, Text, UniqueConstraint, func
)
from sqlalchemy.ext.asyncio import AsyncAttrs, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(AsyncAttrs, DeclarativeBase):
    pass


class NewsItem(Base):
    __tablename__ = "news_items"

    id = Column(Integer, primary_key=True, index=True)
    stack_id = Column(String, index=True, nullable=False)
    title = Column(Text, nullable=False)
    url = Column(Text, nullable=False)
    source = Column(String, nullable=False)
    sentiment = Column(Float, default=0.0)
    published_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class TrendData(Base):
    __tablename__ = "trend_data"

    id = Column(Integer, primary_key=True)
    stack_id = Column(String, index=True, nullable=False)
    date = Column(DateTime, nullable=False)
    google_trend_score = Column(Float, default=0.0)
    hn_mentions = Column(Integer, default=0)
    github_activity = Column(Float, default=0.0)
    news_sentiment_avg = Column(Float, default=0.0)
    layoff_mentions = Column(Integer, default=0)
    reddit_activity = Column(Float, nullable=True)        # hot post score from subreddits
    package_downloads_norm = Column(Float, nullable=True) # normalized 0-100 from PyPI/npm/NuGet

    __table_args__ = (UniqueConstraint("stack_id", "date", name="uq_trend_stack_date"),)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True)
    stack_id = Column(String, index=True, nullable=False)
    survival_pct = Column(Float, nullable=False)
    confidence = Column(Float, default=0.5)
    layoff_risk = Column(String, default="medium")
    layoff_risk_score = Column(Float, default=0.5)
    trend_direction = Column(String, default="stable")
    job_growth_30d = Column(Float, default=0.0)
    job_growth_90d = Column(Float, default=0.0)
    offshoring_score = Column(Float, default=50.0)
    insight = Column(Text, default="")
    generated_at = Column(DateTime, server_default=func.now())


class EconomicData(Base):
    __tablename__ = "economic_data"

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False)
    indicator = Column(String, nullable=False)
    value = Column(Float, nullable=False)
    source = Column(String, default="worldbank")

    __table_args__ = (UniqueConstraint("date", "indicator", name="uq_econ_date_indicator"),)


class StackDevelopment(Base):
    __tablename__ = "stack_developments"

    id = Column(Integer, primary_key=True)
    stack_id = Column(String, index=True, nullable=False)
    title = Column(Text, nullable=False)
    url = Column(Text, nullable=False)
    source = Column(String, nullable=False)
    dev_type = Column(String, default="news")  # release, announcement, tutorial, funding, event, news
    summary = Column(Text, default="")
    published_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (UniqueConstraint("url", "stack_id", name="uq_dev_url_stack"),)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
