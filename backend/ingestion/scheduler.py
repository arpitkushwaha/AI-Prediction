"""
APScheduler — drives all ingestion jobs.
News: hourly. Trends/GitHub: daily. Layoffs/WorldBank: weekly.
"""
from __future__ import annotations

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler  # type: ignore
from apscheduler.triggers.cron import CronTrigger  # type: ignore

log = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


async def _run_news() -> None:
    try:
        from ingestion.news_client import run_news_ingestion
        await run_news_ingestion()
        log.info("News ingestion complete")
    except Exception as e:
        log.error(f"News ingestion failed: {e}")


async def _run_trends() -> None:
    try:
        from ingestion.trends_client import run_trends_ingestion
        await run_trends_ingestion()
        log.info("Trends ingestion complete")
    except Exception as e:
        log.error(f"Trends ingestion failed: {e}")


async def _run_layoffs() -> None:
    try:
        from ingestion.layoffs_scraper import run_layoffs_ingestion
        await run_layoffs_ingestion()
        log.info("Layoffs ingestion complete")
    except Exception as e:
        log.error(f"Layoffs ingestion failed: {e}")


async def _run_github() -> None:
    try:
        from ingestion.github_client import run_github_ingestion
        await run_github_ingestion()
        log.info("GitHub ingestion complete")
    except Exception as e:
        log.error(f"GitHub ingestion failed: {e}")


async def _run_worldbank() -> None:
    try:
        from ingestion.worldbank_client import run_worldbank_ingestion
        await run_worldbank_ingestion()
        log.info("WorldBank ingestion complete")
    except Exception as e:
        log.error(f"WorldBank ingestion failed: {e}")


async def _run_rss() -> None:
    try:
        from ingestion.rss_aggregator import run_rss_ingestion
        count = await run_rss_ingestion()
        log.info(f"RSS ingestion complete — {count} articles saved")
    except Exception as e:
        log.error(f"RSS ingestion failed: {e}")


async def _run_reddit() -> None:
    try:
        from ingestion.reddit_client import run_reddit_ingestion
        await run_reddit_ingestion()
        log.info("Reddit ingestion complete")
    except Exception as e:
        log.error(f"Reddit ingestion failed: {e}")


async def _run_package_stats() -> None:
    try:
        from ingestion.package_stats_client import run_package_stats_ingestion
        await run_package_stats_ingestion()
        log.info("Package stats ingestion complete")
    except Exception as e:
        log.error(f"Package stats ingestion failed: {e}")


async def _run_economic_realtime() -> None:
    try:
        from ingestion.economic_realtime_client import run_economic_realtime_ingestion
        await run_economic_realtime_ingestion()
        log.info("Economic realtime ingestion complete")
    except Exception as e:
        log.error(f"Economic realtime ingestion failed: {e}")


async def _run_hiring_hubs() -> None:
    try:
        from ingestion.hiring_hubs_client import run_hiring_hubs_ingestion
        await run_hiring_hubs_ingestion()
        log.info("Hiring hubs ingestion complete")
    except Exception as e:
        log.error(f"Hiring hubs ingestion failed: {e}")


async def _run_developments() -> None:
    try:
        from ingestion.developments_client import run_developments_ingestion
        count = await run_developments_ingestion()
        log.info(f"Developments ingestion complete — {count} new items")
    except Exception as e:
        log.error(f"Developments ingestion failed: {e}")


def start_scheduler() -> AsyncIOScheduler:
    global _scheduler
    _scheduler = AsyncIOScheduler()

    _scheduler.add_job(_run_news,              "interval", hours=1,  id="news",             replace_existing=True)
    _scheduler.add_job(_run_rss,               "interval", hours=2,  id="rss",              replace_existing=True)
    _scheduler.add_job(_run_reddit,            "interval", hours=3,  id="reddit",           replace_existing=True)
    _scheduler.add_job(_run_economic_realtime, "interval", hours=6,  id="economic_rt",      replace_existing=True)
    _scheduler.add_job(_run_trends,            CronTrigger(hour=3, minute=0),                id="trends",           replace_existing=True)
    _scheduler.add_job(_run_github,            CronTrigger(hour=4, minute=0),                id="github",           replace_existing=True)
    _scheduler.add_job(_run_package_stats,     CronTrigger(hour=5, minute=0),                id="package_stats",    replace_existing=True)
    _scheduler.add_job(_run_developments,      CronTrigger(hour=6, minute=0),                id="developments",     replace_existing=True)
    _scheduler.add_job(_run_hiring_hubs,       CronTrigger(hour=7, minute=30),               id="hiring_hubs",      replace_existing=True)
    _scheduler.add_job(_run_layoffs,           CronTrigger(day_of_week="mon", hour=7),        id="layoffs",          replace_existing=True)
    _scheduler.add_job(_run_worldbank,         CronTrigger(day_of_week="sun", hour=8),        id="worldbank",        replace_existing=True)

    _scheduler.start()
    log.info("Scheduler started")
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler:
        _scheduler.shutdown()
        _scheduler = None


async def run_all_once() -> None:
    """Trigger full ingestion immediately — used for /api/admin/ingest endpoint."""
    await asyncio.gather(
        _run_news(),
        _run_rss(),
        _run_github(),
        _run_worldbank(),
        _run_reddit(),
        _run_economic_realtime(),
        _run_package_stats(),
        _run_developments(),
        _run_hiring_hubs(),
    )
    await _run_trends()
    await _run_layoffs()
