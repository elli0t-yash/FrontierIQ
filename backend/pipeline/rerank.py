from __future__ import annotations

import json
import logging

from models import Paper
from pipeline.utils import (
    key,
    local_json,
    optional_str,
    score,
    truncate,
)


MAX_RERANK_PAPERS = 8
ABSTRACT_CHARS = 700
logger = logging.getLogger("research_agent")


async def rerank_papers(topic: str, papers: list[Paper]) -> list[Paper]:
    if not papers:
        logger.info("stage.rerank.skip reason=no_papers")
        return []

    logger.info("stage.rerank.start input_count=%s llm_count=%s", len(papers), min(len(papers), MAX_RERANK_PAPERS))
    try:
        ranked_payload = await _llm_rerank(topic, papers[:MAX_RERANK_PAPERS])
    except Exception as exc:
        logger.exception("stage.rerank.local_llm_error error=%s", exc)
        logger.info("stage.rerank.fallback strategy=heuristic")
        return _local_rerank(topic, papers)

    if not ranked_payload:
        logger.warning("stage.rerank.empty_llm_payload")
        return _local_rerank(topic, papers)

    by_title = {key(paper.title): paper for paper in papers}
    ranked: list[Paper] = []
    seen: set[str] = set()

    for item in ranked_payload:
        if not isinstance(item, dict):
            continue
        title_key = key(str(item.get("title", "")))
        original = by_title.get(title_key)
        if not original:
            continue
        seen.add(title_key)
        ranked.append(
            original.model_copy(
                update={
                    "relevance_score": score(item.get("relevance_score")),
                    "why_important": optional_str(item.get("why_important")),
                }
            )
        )

    for paper in papers:
        if key(paper.title) not in seen:
            ranked.append(_score_locally(topic, paper, len(ranked)))

    logger.info("stage.rerank.done output_count=%s matched_by_title=%s", len(ranked), len(seen))
    return ranked


async def _llm_rerank(topic: str, papers: list[Paper]) -> list[object]:
    prompt = (
        "Rank papers for learning the topic. Return JSON array only. "
        'Each item: {"title": str, "relevance_score": int 1-10, "why_important": <=18 words}.\n'
        f"Topic: {topic}\nPapers: {json.dumps(_minimal_papers(papers), ensure_ascii=False)}"
    )
    payload = await local_json(prompt, task="rerank")
    return payload if isinstance(payload, list) else payload.get("papers", [])


def _minimal_papers(papers: list[Paper]) -> list[dict[str, str]]:
    return [
        {"title": truncate(paper.title, 160), "abstract": truncate(paper.abstract, ABSTRACT_CHARS)}
        for paper in papers
    ]


def _local_rerank(topic: str, papers: list[Paper]) -> list[Paper]:
    ranked = [_score_locally(topic, paper, index) for index, paper in enumerate(papers)]
    logger.info("stage.rerank.heuristic_done output_count=%s", len(ranked))
    return sorted(ranked, key=lambda paper: paper.relevance_score or 0, reverse=True)


def _score_locally(topic: str, paper: Paper, index: int) -> Paper:
    terms = {term.lower() for term in topic.split() if len(term) > 2}
    text = f"{paper.title} {paper.abstract}".lower()
    matches = sum(1 for term in terms if term in text)
    lexical = matches / max(len(terms), 1)
    recency = 0 if paper.year is None else max(0, min(1, (paper.year - 2016) / 10))
    rank_bonus = max(0, 1 - index / 12)
    value = round(4 + lexical * 4 + recency + rank_bonus)
    value = max(1, min(10, value))
    return paper.model_copy(
        update={
            "relevance_score": value,
            "why_important": "Relevant by arXiv ranking, topic-term overlap, and recency.",
        }
    )
