"""
Package download stats — PyPI, npm, NuGet (all free, no auth).
Stored as TrendData.package_downloads_norm (0-100 normalized).
"""
from __future__ import annotations

import logging
from datetime import datetime

import httpx
from sqlalchemy import select

from models.db import AsyncSessionLocal, TrendData

log = logging.getLogger(__name__)

HEADERS = {"User-Agent": "TechPulseIndia/1.0"}

# Key packages per stack to measure download health
STACK_PACKAGES: dict[str, dict[str, list[str]]] = {
    "android": {},  # No meaningful package download signal for Android SDK
    "ios": {},      # Same for iOS/Swift
    "java-spring": {
        "maven_central": ["org.springframework.boot:spring-boot-starter-web"],
    },
    "dotnet": {
        "nuget": ["Microsoft.AspNetCore.App", "Newtonsoft.Json", "Dapper"],
    },
    "react-frontend": {
        "npm": ["react", "next", "typescript", "@types/react"],
    },
    "ml-engineer": {
        "pypi": ["torch", "transformers", "langchain", "openai", "anthropic"],
    },
}

# Baseline monthly downloads for normalization (approximate, from historical data)
BASELINES: dict[str, float] = {
    "react": 50_000_000,
    "next": 20_000_000,
    "typescript": 60_000_000,
    "@types/react": 25_000_000,
    "torch": 10_000_000,
    "transformers": 5_000_000,
    "langchain": 3_000_000,
    "openai": 8_000_000,
    "anthropic": 2_000_000,
    "Microsoft.AspNetCore.App": 5_000_000,
    "Newtonsoft.Json": 8_000_000,
    "Dapper": 2_000_000,
}


async def _fetch_npm(client: httpx.AsyncClient, package: str) -> float | None:
    try:
        resp = await client.get(
            f"https://api.npmjs.org/downloads/point/last-month/{package}",
            headers=HEADERS,
            timeout=15,
        )
        if resp.status_code == 200:
            return float(resp.json().get("downloads", 0))
    except Exception:
        pass
    return None


async def _fetch_pypi(client: httpx.AsyncClient, package: str) -> float | None:
    try:
        resp = await client.get(
            f"https://pypistats.org/api/packages/{package}/recent",
            headers=HEADERS,
            timeout=15,
        )
        if resp.status_code == 200:
            data = resp.json().get("data", {})
            return float(data.get("last_month", data.get("last_week", 0)) or 0)
    except Exception:
        pass
    return None


async def _fetch_nuget(client: httpx.AsyncClient, package: str) -> float | None:
    try:
        resp = await client.get(
            f"https://api.nuget.org/v3/registration5-gz-semver2/{package.lower()}/index.json",
            headers=HEADERS,
            timeout=15,
        )
        if resp.status_code == 200:
            items = resp.json().get("items", [])
            total = sum(i.get("count", 0) for i in items)
            return float(total)
    except Exception:
        pass
    return None


def _normalize(downloads: float, package: str) -> float:
    baseline = BASELINES.get(package, 1_000_000)
    ratio = downloads / baseline
    # Sigmoid-like normalization: 100% at baseline, 0% below 10%, capped at 100
    return min(max(ratio * 100, 0), 100)


async def run_package_stats_ingestion() -> None:
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    async with httpx.AsyncClient() as client:
        for stack_id, sources in STACK_PACKAGES.items():
            if not sources:
                continue

            scores: list[float] = []

            npm_packages = sources.get("npm", [])
            for pkg in npm_packages:
                dl = await _fetch_npm(client, pkg)
                if dl is not None:
                    scores.append(_normalize(dl, pkg))

            pypi_packages = sources.get("pypi", [])
            for pkg in pypi_packages:
                dl = await _fetch_pypi(client, pkg)
                if dl is not None:
                    scores.append(_normalize(dl, pkg))

            nuget_packages = sources.get("nuget", [])
            for pkg in nuget_packages:
                dl = await _fetch_nuget(client, pkg)
                if dl is not None:
                    scores.append(_normalize(dl, pkg))

            if not scores:
                continue

            avg_score = sum(scores) / len(scores)

            async with AsyncSessionLocal() as db:
                stmt = select(TrendData).where(
                    TrendData.stack_id == stack_id,
                    TrendData.date == today,
                )
                row = (await db.execute(stmt)).scalar_one_or_none()
                if row:
                    row.package_downloads_norm = avg_score
                else:
                    db.add(TrendData(
                        stack_id=stack_id,
                        date=today,
                        google_trend_score=50.0,
                        package_downloads_norm=avg_score,
                    ))
                await db.commit()

    log.info("Package stats ingestion complete")
