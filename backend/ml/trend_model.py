"""
Prophet-based trend forecasting.
Returns 6-month history + 3-month forecast for charts.
Falls back to synthetic sinusoidal data when real data is sparse.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd


def generate_forecast(
    stack_id: str,
    seed_survival: float,
    history_rows: list[dict],
    forecast_weeks: int = 12,
) -> dict:
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    if len(history_rows) >= 8:
        df = pd.DataFrame(history_rows)
        df = df.rename(columns={"date": "ds", "google_trend_score": "y"})
        df["ds"] = pd.to_datetime(df["ds"])
        df = df[["ds", "y"]].dropna().sort_values("ds")
    else:
        df = _synthetic_history(today, seed_survival)

    history_out = [
        {"date": row["ds"].strftime("%Y-%m-%d"), "value": round(float(row["y"]), 1)}
        for _, row in df.tail(26).iterrows()
    ]

    try:
        from prophet import Prophet  # type: ignore

        m = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=False,
            daily_seasonality=False,
            changepoint_prior_scale=0.15,
            seasonality_mode="additive",
            interval_width=0.80,
        )
        m.fit(df)

        future = m.make_future_dataframe(periods=forecast_weeks, freq="W")
        fcast = m.predict(future)
        fcast_out = fcast.tail(forecast_weeks)[["ds", "yhat", "yhat_lower", "yhat_upper"]]
        forecast_out = [
            {
                "date": row["ds"].strftime("%Y-%m-%d"),
                "value": round(float(np.clip(row["yhat"], 0, 100)), 1),
                "lower": round(float(np.clip(row["yhat_lower"], 0, 100)), 1),
                "upper": round(float(np.clip(row["yhat_upper"], 0, 100)), 1),
            }
            for _, row in fcast_out.iterrows()
        ]
    except Exception:
        forecast_out = _simple_forecast(df, forecast_weeks, seed_survival)

    return {"history": history_out, "forecast": forecast_out}


def _synthetic_history(today: datetime, seed_survival: float) -> pd.DataFrame:
    weeks = 26
    base = seed_survival
    dates = [today - timedelta(weeks=w) for w in range(weeks, 0, -1)]
    rng = np.random.default_rng(abs(hash(str(seed_survival))))
    noise = rng.normal(0, 3, weeks)
    seasonal = 5 * np.sin(np.linspace(0, 2 * np.pi, weeks))
    values = np.clip(base + seasonal + noise, 10, 95)
    return pd.DataFrame({"ds": dates, "y": values})


def _simple_forecast(df: pd.DataFrame, weeks: int, seed: float) -> list[dict]:
    last_date = df["ds"].max()
    last_val = float(df["y"].iloc[-1])
    trend = float(df["y"].diff().mean()) if len(df) > 1 else 0.0
    out = []
    for i in range(1, weeks + 1):
        dt = last_date + timedelta(weeks=i)
        pred = float(np.clip(last_val + trend * i, 10, 95))
        out.append({
            "date": dt.strftime("%Y-%m-%d"),
            "value": round(pred, 1),
            "lower": round(max(pred - 8, 10), 1),
            "upper": round(min(pred + 8, 95), 1),
        })
    return out
