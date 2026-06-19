from __future__ import annotations

import asyncio
import json
import logging
import re

from models import Paper
from pipeline.extract import extract_papers
from pipeline.rerank import rerank_papers
from pipeline.search import search_papers
from pipeline.utils import local_json, truncate


logger = logging.getLogger("research_agent")


async def run_collision(topic_a: str, topic_b: str) -> dict:
    papers_a, papers_b = await asyncio.gather(
        search_papers(topic_a, max_results=10),
        search_papers(topic_b, max_results=10),
    )
    ranked_a, ranked_b = await asyncio.gather(
        rerank_papers(topic_a, papers_a),
        rerank_papers(topic_b, papers_b),
    )
    ranked_b = _dedupe_against(ranked_a, ranked_b)
    enriched_a, enriched_b = await asyncio.gather(
        extract_papers(topic_a, ranked_a[:5]),
        extract_papers(topic_b, ranked_b[:5]),
    )
    collision = await synthesize_collision(topic_a, topic_b, enriched_a, enriched_b)
    return {
        "topic_a": topic_a,
        "topic_b": topic_b,
        "papers_a": enriched_a,
        "papers_b": enriched_b,
        "collision": collision,
    }


async def synthesize_collision(topic_a: str, topic_b: str, enriched_a: list[Paper], enriched_b: list[Paper]) -> dict:
    payload_a = [{"title": p.title, "contribution": truncate(p.contribution, 180), "tags": p.tags or []} for p in enriched_a]
    payload_b = [{"title": p.title, "contribution": truncate(p.contribution, 180), "tags": p.tags or []} for p in enriched_b]
    prompt = (
        "You are analysing the intersection of two ML research areas.\n"
        f'Topic A: "{topic_a}"\nTopic B: "{topic_b}"\n'
        f"Topic A papers:\n{json.dumps(payload_a, ensure_ascii=False)}\n"
        f"Topic B papers:\n{json.dumps(payload_b, ensure_ascii=False)}\n"
        "Return ONLY JSON with bridge_papers, techniques_a_to_b, techniques_b_to_a, "
        "unexplored_combinations, emerging_subfield, collision_summary."
    )
    try:
        result = await local_json(prompt, task="collision")
        if isinstance(result, dict):
            return result
    except Exception as exc:
        logger.exception("stage.collision.local_llm_error error=%s", exc)
    return _fallback_collision(topic_a, topic_b, enriched_a, enriched_b)


def _dedupe_against(left: list[Paper], right: list[Paper]) -> list[Paper]:
    left_sets = [_word_set(p.title) for p in left]
    kept = []
    for paper in right:
        words = _word_set(paper.title)
        if any(_jaccard(words, existing) >= 0.8 for existing in left_sets):
            continue
        kept.append(paper)
    return kept


def _word_set(title: str) -> set[str]:
    return set(re.sub(r"[^a-z0-9 ]+", " ", title.lower()).split())


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _fallback_collision(topic_a: str, topic_b: str, a: list[Paper], b: list[Paper]) -> dict:
    tags_a = sorted({tag for p in a for tag in (p.tags or [])})[:5]
    tags_b = sorted({tag for p in b for tag in (p.tags or [])})[:5]
    return {
        "bridge_papers": [],
        "techniques_a_to_b": tags_a,
        "techniques_b_to_a": tags_b,
        "unexplored_combinations": [
            {
                "idea": f"Apply {topic_a} evaluation patterns to {topic_b}.",
                "why_promising": "The two paper sets expose complementary methods and benchmarks.",
            }
        ],
        "emerging_subfield": f"{topic_a} x {topic_b}: a tooling and evaluation intersection.",
        "collision_summary": "The intersection is best explored through shared benchmarks and transferable techniques. Start with the top-ranked papers from each side.",
    }
