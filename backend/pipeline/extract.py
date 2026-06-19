from __future__ import annotations

import json
import logging
import re

from models import Paper
from pipeline.utils import (
    key,
    local_json,
    optional_str,
    truncate,
)


ABSTRACT_CHARS = 650
logger = logging.getLogger("research_agent")


async def extract_papers(topic: str, papers: list[Paper]) -> list[Paper]:
    if not papers:
        logger.info("stage.extract.skip reason=no_papers")
        return []

    top_papers = papers[:6]
    logger.info("stage.extract.start input_count=%s llm_count=%s", len(papers), len(top_papers))
    try:
        payload = await _llm_extract(topic, top_papers)
    except Exception as exc:
        logger.exception("stage.extract.local_llm_error error=%s", exc)
        logger.info("stage.extract.fallback strategy=heuristic")
        return _local_extract(topic, papers)

    if not payload:
        logger.warning("stage.extract.empty_llm_payload")
        return _local_extract(topic, papers)

    extracted = {key(str(item.get("title", ""))): item for item in payload if isinstance(item, dict)}

    enriched: list[Paper] = []
    for paper in papers:
        item = extracted.get(key(paper.title))
        if not item:
            enriched.append(_extract_one_locally(topic, paper))
            continue
        enriched.append(
            paper.model_copy(
                update={
                    "problem": optional_str(item.get("problem")),
                    "method": optional_str(item.get("method")),
                    "results": optional_str(item.get("results")),
                    "contribution": optional_str(item.get("contribution")),
                    "tags": _tags(item.get("tags")) or _local_tags(topic, paper),
                }
            )
        )
    logger.info("stage.extract.done output_count=%s llm_items=%s", len(enriched), len(extracted))
    return enriched


async def _llm_extract(topic: str, papers: list[Paper]) -> list[object]:
    prompt = (
        "Extract concise paper metadata. Return JSON array only. "
        'Each item: {"title": str, "problem": <=18 words, "method": <=18 words, '
        '"results": <=18 words, "contribution": <=18 words, "tags": 3 lowercase keywords}.\n'
        f"Topic: {topic}\nPapers: {json.dumps(_minimal_papers(papers), ensure_ascii=False)}"
    )
    payload = await local_json(prompt, task="extract")
    return payload if isinstance(payload, list) else payload.get("papers", [])


def _minimal_papers(papers: list[Paper]) -> list[dict[str, str]]:
    return [
        {"title": truncate(paper.title, 160), "abstract": truncate(paper.abstract, ABSTRACT_CHARS)}
        for paper in papers
    ]


def _tags(value) -> list[str] | None:
    if not isinstance(value, list):
        return None
    tags = [str(tag).lower().strip() for tag in value if str(tag).strip()]
    return tags[:4] or None


def _local_extract(topic: str, papers: list[Paper]) -> list[Paper]:
    enriched = [_extract_one_locally(topic, paper) for paper in papers]
    logger.info("stage.extract.heuristic_done output_count=%s", len(enriched))
    return enriched


def _extract_one_locally(topic: str, paper: Paper) -> Paper:
    sentences = _sentences(paper.abstract)
    first = sentences[0] if sentences else truncate(paper.abstract, 180)
    second = sentences[1] if len(sentences) > 1 else first
    tags = _local_tags(topic, paper)
    return paper.model_copy(
        update={
            "problem": truncate(first, 180),
            "method": truncate(_sentence_matching(sentences, ["method", "model", "approach", "algorithm"], second), 180),
            "results": truncate(_sentence_matching(sentences, ["result", "achieve", "improve", "outperform"], "Results are not explicit in the abstract."), 180),
            "contribution": truncate(_sentence_matching(sentences, ["propose", "introduce", "present", "develop"], first), 180),
            "tags": tags,
        }
    )


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def _sentence_matching(sentences: list[str], words: list[str], fallback: str) -> str:
    for sentence in sentences:
        lowered = sentence.lower()
        if any(word in lowered for word in words):
            return sentence
    return fallback


def _local_tags(topic: str, paper: Paper) -> list[str]:
    stop = {"the", "and", "for", "with", "from", "this", "that", "using", "into", "paper"}
    words = re.findall(r"[a-zA-Z][a-zA-Z-]{3,}", f"{topic} {paper.title} {paper.abstract}".lower())
    tags: list[str] = []
    for word in words:
        clean = word.strip("-")
        if clean not in stop and clean not in tags:
            tags.append(clean)
        if len(tags) == 4:
            break
    return tags or ["machine-learning"]
