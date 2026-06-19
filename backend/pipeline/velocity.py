from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from pipeline.search import search_arxiv


async def compute_velocity(topic: str, themes: list[str], months: int = 24) -> dict:
    themes = themes or [topic]
    bins = _month_bins(months)
    semaphore = asyncio.Semaphore(5)

    async def count(theme: str, month: str, start: str, end: str) -> dict:
        async with semaphore:
            papers = await search_arxiv(f"{topic} {theme}", 50, start, end)
            return {"month": month, "count": len(papers)}

    output = []
    for theme in themes:
        rows = await asyncio.gather(*(count(theme, month, start, end) for month, start, end in bins))
        output.append({"name": theme, "monthly_counts": rows, "trend": _trend([row["count"] for row in rows[-6:]])})
    return {"themes": output, "generated_at": datetime.now(UTC).isoformat()}


def _month_bins(months: int) -> list[tuple[str, str, str]]:
    now = datetime.now(UTC)
    year = now.year
    month = now.month
    bins = []
    for offset in range(months - 1, -1, -1):
        total = year * 12 + month - 1 - offset
        y = total // 12
        m = total % 12 + 1
        next_total = total + 1
        ny = next_total // 12
        nm = next_total % 12 + 1
        bins.append((f"{y:04d}-{m:02d}", f"{y:04d}{m:02d}010000", f"{ny:04d}{nm:02d}012359"))
    return bins


def _trend(values: list[int]) -> str:
    if len(values) < 2:
        return "steady"
    n = len(values)
    xs = list(range(n))
    xbar = sum(xs) / n
    ybar = sum(values) / n
    denom = sum((x - xbar) ** 2 for x in xs) or 1
    slope = sum((x - xbar) * (y - ybar) for x, y in zip(xs, values, strict=False)) / denom
    if slope > 0.5:
        return "accelerating"
    if slope < -0.5:
        return "decelerating"
    return "steady"
