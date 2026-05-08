"""
Groq API (Llama 3.3 70B) — generates India-specific 3-sentence insight per stack.
Cached 6h in Redis.
"""
from __future__ import annotations

from groq import AsyncGroq

from core.config import settings
from core.redis import cache_get, cache_set
from ml.stacks import get_stack


_client: AsyncGroq | None = None


def _groq() -> AsyncGroq:
    global _client
    if _client is None:
        _client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    return _client


async def generate_insight(
    stack_id: str,
    survival_pct: float,
    trend_direction: str,
    layoff_risk: str,
    recent_headlines: list[str],
) -> str:
    cache_key = f"insight:{stack_id}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    stack = get_stack(stack_id)
    if not stack:
        return "Insufficient data to generate insight."

    headlines_text = "\n".join(f"- {h}" for h in recent_headlines[:5]) or "No recent news available."

    prompt = f"""You are an expert India tech job market analyst. Write exactly 3 concise sentences (no bullet points, no headers) giving an India-specific career insight for a {stack["name"]} developer.

Data:
- Survival score: {survival_pct}% (2-year outlook)
- Trend: {trend_direction}
- Layoff risk: {layoff_risk}
- Recent headlines:
{headlines_text}

Focus on: India job market reality, offshoring opportunities, salary trends, and what this developer should do next. Be direct and data-grounded. No fluff."""

    try:
        resp = await _groq().chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            temperature=0.4,
        )
        insight = resp.choices[0].message.content.strip()
    except Exception as e:
        insight = f"{stack['name']} remains a viable career path in India's tech market. Monitor hiring trends in Bangalore and Hyderabad for the best opportunities. Continuously upskill to stay competitive."

    await cache_set(cache_key, insight, ttl=21600)
    return insight
