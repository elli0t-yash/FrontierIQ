from __future__ import annotations

import json
import logging
from typing import Any

from models import Landscape, Paper, Theme
from pipeline.utils import (
    local_json,
    truncate,
)


MAX_SYNTH_PAPERS = 8
logger = logging.getLogger("research_agent")


async def synthesize(topic: str, papers: list[Paper]) -> Landscape:
    if not papers:
        logger.info("stage.synthesize.skip reason=no_papers")
        return _local_synthesize(topic, papers)
    logger.info("stage.synthesize.start input_count=%s llm_count=%s", len(papers), min(len(papers), MAX_SYNTH_PAPERS))
    try:
        payload = await _llm_synthesize(topic, papers[:MAX_SYNTH_PAPERS])
        landscape = Landscape(topic=topic, **payload)
        logger.info(
            "stage.synthesize.done themes=%s reading_order=%s",
            len(landscape.key_themes),
            len(landscape.reading_order),
        )
        return landscape
    except Exception as exc:
        logger.exception("stage.synthesize.local_llm_error error=%s", exc)
        logger.info("stage.synthesize.fallback strategy=heuristic")
        return _local_synthesize(topic, papers)


async def _llm_synthesize(topic: str, papers: list[Paper]) -> dict[str, Any]:
    prompt = (
        "Synthesize a concise research landscape. Return JSON object only with keys: "
        "overview, key_themes, reading_order, open_problems, key_insights. "
        "Use 3 themes max, 3 open problems, 3 insights.\n"
        f"Topic: {topic}\nPapers: {json.dumps(_compact_papers(papers), ensure_ascii=False)}"
    )
    payload = await local_json(prompt, task="synthesize")
    if isinstance(payload, dict):
        return payload
    raise ValueError("Local LLM did not return a JSON object")


def _compact_papers(papers: list[Paper]) -> list[dict[str, Any]]:
    return [
        {
            "title": truncate(paper.title, 140),
            "contribution": truncate(paper.contribution, 180),
            "method": truncate(paper.method, 160),
            "tags": paper.tags,
            "year": paper.year,
        }
        for paper in papers
    ]


def _local_synthesize(topic: str, papers: list[Paper]) -> Landscape:
    themes = _themes_from_tags(papers)
    titles = [paper.title for paper in papers[:6]]
    logger.info("stage.synthesize.heuristic_done themes=%s reading_order=%s", len(themes), len(titles))
    return Landscape(
        topic=topic,
        overview=(
            f"This landscape summarizes {len(papers)} arXiv papers related to {topic}. "
            "The map is generated with the local fallback, using arXiv metadata, topic overlap, and extracted abstract signals."
        ),
        key_themes=themes,
        reading_order=titles,
        open_problems=[
            "Compare methods on shared benchmarks and evaluation protocols.",
            "Identify which results reproduce with public code and datasets.",
            "Clarify limitations across data scale, deployment setting, and robustness.",
        ],
        key_insights=[
            "Start with the highest-ranked papers, then branch into recurring technique tags.",
            "Papers with explicit methods and results are better anchors for deeper review.",
            "Use the generated themes as a first-pass map, then verify claims in the PDFs.",
        ],
    )


def _themes_from_tags(papers: list[Paper]) -> list[Theme]:
    groups: dict[str, list[str]] = {}
    for paper in papers:
        tag = (paper.tags or ["core methods"])[0]
        groups.setdefault(tag, []).append(paper.title)
    themes: list[Theme] = []
    for tag, titles in list(groups.items())[:3]:
        themes.append(
            Theme(
                name=tag.replace("-", " ").title()[:40],
                description=f"Papers connected by the technique or concept '{tag}'.",
                papers=titles[:3],
            )
        )
    return themes or [
        Theme(name="Core Methods", description="Primary papers returned by arXiv relevance ranking.", papers=[])
    ]
