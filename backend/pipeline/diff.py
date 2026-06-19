from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta

from models import Landscape
from pipeline.extract import extract_papers
from pipeline.rerank import rerank_papers
from pipeline.search import search_arxiv
from pipeline.synthesize import synthesize
from pipeline.utils import local_json


logger = logging.getLogger("research_agent")


async def run_diff(topic: str, window_a_years_ago: int, window_b_years_ago: int) -> dict:
    now = datetime.now(UTC)
    years = 365
    a_start = now - timedelta(days=window_a_years_ago * years)
    a_end = now - timedelta(days=max(window_b_years_ago, 0) * years)
    b_start = a_end
    b_end = now
    label_a = f"{a_start.year}-{a_end.year}"
    label_b = f"{b_start.year}-{b_end.year}"
    landscape_a, landscape_b = await asyncio.gather(
        _run_window(topic, a_start, a_end),
        _run_window(topic, b_start, b_end),
    )
    diff = await _synthesize_diff(topic, label_a, landscape_a, label_b, landscape_b)
    return {
        "topic": topic,
        "window_a": {"label": label_a, "landscape": landscape_a},
        "window_b": {"label": label_b, "landscape": landscape_b},
        "diff": diff,
    }


async def _run_window(topic: str, start: datetime, end: datetime) -> Landscape:
    papers = await search_arxiv(topic, 10, _date_start(start), _date_end(end))
    ranked = await rerank_papers(topic, papers)
    enriched = await extract_papers(topic, ranked[:6])
    return await synthesize(topic, enriched)


async def _synthesize_diff(topic: str, label_a: str, landscape_a: Landscape, label_b: str, landscape_b: Landscape) -> dict:
    payload = {
        "earlier": _landscape_summary(landscape_a),
        "recent": _landscape_summary(landscape_b),
    }
    prompt = (
        f'Compare the "{topic}" research landscape across two time periods.\n'
        f"Earlier period landscape ({label_a}):\n{json.dumps(payload['earlier'], ensure_ascii=False)}\n"
        f"Recent period landscape ({label_b}):\n{json.dumps(payload['recent'], ensure_ascii=False)}\n"
        "Return ONLY JSON with themes_appeared, themes_disappeared, themes_evolved, "
        "problems_solved, problems_emerged, methods_obsoleted, methods_ascended, trajectory, velocity."
    )
    try:
        result = await local_json(prompt, task="diff")
        if isinstance(result, dict):
            return result
    except Exception as exc:
        logger.exception("stage.diff.local_llm_error error=%s", exc)
    return _fallback_diff(landscape_a, landscape_b)


def _landscape_summary(landscape: Landscape) -> dict:
    return {
        "overview": landscape.overview,
        "themes": [theme.name for theme in landscape.key_themes],
        "open_problems": landscape.open_problems,
    }


def _fallback_diff(a: Landscape, b: Landscape) -> dict:
    themes_a = {theme.name for theme in a.key_themes}
    themes_b = {theme.name for theme in b.key_themes}
    return {
        "themes_appeared": sorted(themes_b - themes_a),
        "themes_disappeared": sorted(themes_a - themes_b),
        "themes_evolved": [{"name": name, "change": "Theme persists across both periods."} for name in sorted(themes_a & themes_b)[:3]],
        "problems_solved": [],
        "problems_emerged": b.open_problems[:3],
        "methods_obsoleted": [],
        "methods_ascended": [],
        "trajectory": "The field appears to be consolidating around recurring themes while new evaluation problems emerge. More precise direction requires deeper paper-level evidence.",
        "velocity": "steady",
    }


def _date_start(value: datetime) -> str:
    return value.strftime("%Y%m%d0000")


def _date_end(value: datetime) -> str:
    return value.strftime("%Y%m%d2359")
