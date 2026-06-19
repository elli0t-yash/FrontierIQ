from __future__ import annotations

import logging
from typing import Any

import feedparser
import httpx

from models import Paper


ARXIV_URL = "https://export.arxiv.org/api/query"
logger = logging.getLogger("research_agent")


async def search_papers(topic: str, max_results: int = 12) -> list[Paper]:
    logger.info("stage.search.start topic=%r max_results=%s", topic, max_results)
    try:
        papers = await _search_arxiv(topic, max_results)
        logger.info("stage.search.done source=arxiv count=%s", len(papers))
        if papers:
            return papers
        logger.warning("stage.search.empty source=arxiv")
    except Exception as exc:
        logger.exception("stage.search.error source=arxiv error=%s", exc)
        logger.warning("stage.search.fallback local_llm_search_disabled returning_empty_list")
        return []
    return []


async def search_arxiv(
    topic: str,
    max_results: int,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[Paper]:
    return await _search_arxiv(topic, max_results, date_from, date_to)


async def _search_arxiv(
    topic: str,
    max_results: int,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[Paper]:
    search_query = f"all:{topic}"
    if date_from or date_to:
        start = date_from or "190001010000"
        end = date_to or "299912312359"
        search_query = f"{search_query} AND submittedDate:[{start} TO {end}]"
    params = {
        "search_query": search_query,
        "max_results": str(max_results),
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    logger.info("arxiv.request url=%s params=%s", ARXIV_URL, params)
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        response = await client.get(ARXIV_URL, params=params)
        response.raise_for_status()

    feed = feedparser.parse(response.text)
    logger.info("arxiv.response status=%s entries=%s", response.status_code, len(feed.entries))
    papers: list[Paper] = []
    for entry in feed.entries:
        entry_id = getattr(entry, "id", "")
        url = getattr(entry, "link", entry_id)
        published = getattr(entry, "published", "")
        arxiv_id = entry_id.split("/abs/")[-1] if "/abs/" in entry_id else None
        year = _safe_year(published[:4])
        authors = [author.get("name", "") for author in getattr(entry, "authors", [])]

        papers.append(
            Paper(
                title=_clean(getattr(entry, "title", "")),
                authors=[author for author in authors if author],
                abstract=_clean(getattr(entry, "summary", "")),
                url=url,
                year=year,
                arxiv_id=arxiv_id,
            )
        )

    return papers


def _safe_year(value: Any) -> int | None:
    try:
        year = int(str(value)[:4])
    except (TypeError, ValueError):
        return None
    return year if 1900 <= year <= 2100 else None


def _clean(value: str) -> str:
    return " ".join(value.split())
