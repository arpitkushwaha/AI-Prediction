"""
Rule-based weighted survival scorer (bootstrap).
XGBoost replaces this once real data accumulates (>90 data points).
"""
from __future__ import annotations

import math

from ml.stacks import STACK_PROFILES, get_stack


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def compute_survival(stack_id: str, features: dict) -> dict:
    stack = get_stack(stack_id)
    if not stack:
        return {"survival_pct": 50.0, "confidence": 0.3, "trend_direction": "stable"}

    seed = stack["seed_survival"]
    data_pts = features.get("data_points", 0)

    seed_weight = max(0.2, 1.0 - (data_pts / 90) * 0.8)
    live_weight = 1.0 - seed_weight

    sentiment_score = _clamp(50 + features["sentiment_30d"] * 500, 0, 100)

    trend_delta = features["trend_delta_30d"]
    trend_score = _clamp(50 + trend_delta * 2, 0, 100)

    layoffs = features["layoff_mentions_30d"]
    layoff_score = _clamp(100 - layoffs * 15, 0, 100)

    github = features["github_growth"]
    github_score = _clamp(50 + github * 5, 0, 100)

    econ = features["economic_health"]
    econ_score = _clamp((econ / 10.0) * 100, 0, 100)

    # Nifty IT sector health: ±5% swing maps to ±10 score points
    nifty_change = features.get("nifty_it_change", 0.0)
    nifty_score = _clamp(50 + nifty_change * 2, 0, 100)

    # Reddit community activity: direct 0-100 signal
    reddit = features.get("reddit_activity", 50.0)

    # Package downloads: community adoption signal
    pkg = features.get("package_downloads", 50.0)

    offshoring = features["offshoring_mentions_90d"]
    offshoring_bonus = min(offshoring * 3, 15)

    live_score = (
        sentiment_score * 0.30
        + trend_score   * 0.20
        + layoff_score  * 0.18
        + github_score  * 0.08
        + econ_score    * 0.08
        + nifty_score   * 0.06
        + reddit        * 0.05
        + pkg           * 0.05
    ) + offshoring_bonus

    final = seed_weight * seed + live_weight * live_score
    final = _clamp(final, 5.0, 98.0)

    confidence = min(0.9, 0.3 + (data_pts / 90) * 0.6)

    if trend_delta > 3:
        direction = "rising"
    elif trend_delta < -3:
        direction = "declining"
    else:
        direction = "stable"

    layoff_risk_score = _clamp(layoffs / 10.0, 0.0, 1.0)
    if layoffs >= 5:
        layoff_risk = "high"
    elif layoffs >= 2:
        layoff_risk = "medium"
    else:
        layoff_risk = "low"

    trend_30d = trend_delta
    trend_90d = features.get("trend_delta_30d", 0) * 1.5

    offshoring_score = _clamp(50 + offshoring * 5, 0, 100)

    return {
        "survival_pct": round(final, 1),
        "confidence": round(confidence, 2),
        "trend_direction": direction,
        "layoff_risk": layoff_risk,
        "layoff_risk_score": round(layoff_risk_score, 2),
        "job_growth_30d": round(trend_30d, 1),
        "job_growth_90d": round(trend_90d, 1),
        "offshoring_score": round(offshoring_score, 1),
    }
