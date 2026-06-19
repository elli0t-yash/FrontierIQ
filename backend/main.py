from __future__ import annotations

import json
import logging
import time
from collections.abc import AsyncIterator
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from models import (
    ExtractRequest,
    Landscape,
    Paper,
    RerankRequest,
    SearchRequest,
    SynthesizeRequest,
)
from pipeline.extract import extract_papers
from pipeline.rerank import rerank_papers
from pipeline.search import search_papers
from pipeline.synthesize import synthesize


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("research_agent")

app = FastAPI(title="ML Research Landscape Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/search", response_model=list[Paper])
async def api_search(request: SearchRequest) -> list[Paper]:
    logger.info("http.post /api/search topic=%r max_results=%s", request.topic, request.max_results)
    papers = await search_papers(request.topic, request.max_results)
    logger.info("http.post /api/search done count=%s", len(papers))
    return papers


@app.post("/api/rerank", response_model=list[Paper])
async def api_rerank(request: RerankRequest) -> list[Paper]:
    logger.info("http.post /api/rerank topic=%r count=%s", request.topic, len(request.papers))
    papers = await rerank_papers(request.topic, request.papers)
    logger.info("http.post /api/rerank done count=%s", len(papers))
    return papers


@app.post("/api/extract", response_model=list[Paper])
async def api_extract(request: ExtractRequest) -> list[Paper]:
    logger.info("http.post /api/extract topic=%r count=%s", request.topic, len(request.papers))
    papers = await extract_papers(request.topic, request.papers)
    logger.info("http.post /api/extract done count=%s", len(papers))
    return papers


@app.post("/api/synthesize", response_model=Landscape)
async def api_synthesize(request: SynthesizeRequest) -> Landscape:
    logger.info("http.post /api/synthesize topic=%r count=%s", request.topic, len(request.papers))
    landscape = await synthesize(request.topic, request.papers)
    logger.info("http.post /api/synthesize done themes=%s", len(landscape.key_themes))
    return landscape


@app.get("/api/run")
async def run_pipeline(topic: str, max_results: int = 8) -> StreamingResponse:
    logger.info("http.get /api/run connected topic=%r max_results=%s", topic, max_results)
    return StreamingResponse(
        _pipeline_events(topic, max_results),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


async def _pipeline_events(topic: str, max_results: int) -> AsyncIterator[str]:
    started = time.perf_counter()
    try:
        logger.info("pipeline.start topic=%r max_results=%s", topic, max_results)

        stage_started = time.perf_counter()
        logger.info("pipeline.stage1.search running")
        yield _sse({"stage": 1, "status": "running"})
        papers = await search_papers(topic, max_results)
        logger.info("pipeline.stage1.search done count=%s elapsed=%.2fs", len(papers), time.perf_counter() - stage_started)
        yield _sse({"stage": 1, "status": "done", "data": papers})

        stage_started = time.perf_counter()
        logger.info("pipeline.stage2.rerank running")
        yield _sse({"stage": 2, "status": "running"})
        ranked = await rerank_papers(topic, papers)
        logger.info("pipeline.stage2.rerank done count=%s elapsed=%.2fs", len(ranked), time.perf_counter() - stage_started)
        yield _sse({"stage": 2, "status": "done", "data": ranked})

        stage_started = time.perf_counter()
        logger.info("pipeline.stage3.extract running")
        yield _sse({"stage": 3, "status": "running"})
        enriched = await extract_papers(topic, ranked)
        logger.info("pipeline.stage3.extract done count=%s elapsed=%.2fs", len(enriched), time.perf_counter() - stage_started)
        yield _sse({"stage": 3, "status": "done", "data": enriched})

        stage_started = time.perf_counter()
        logger.info("pipeline.stage4.synthesize running")
        yield _sse({"stage": 4, "status": "running"})
        landscape = await synthesize(topic, enriched)
        logger.info("pipeline.stage4.synthesize done themes=%s elapsed=%.2fs", len(landscape.key_themes), time.perf_counter() - stage_started)
        yield _sse({"stage": 4, "status": "done", "data": landscape})

        yield _sse({"stage": 0, "status": "complete"})
        logger.info("pipeline.complete elapsed=%.2fs", time.perf_counter() - started)
    except Exception as exc:
        stage = _stage_from_error(locals())
        logger.exception("pipeline.error stage=%s elapsed=%.2fs error=%s", stage, time.perf_counter() - started, exc)
        yield _sse({"stage": stage, "status": "error", "error": str(exc)})


def _stage_from_error(scope: dict[str, Any]) -> int:
    if "enriched" in scope:
        return 4
    if "ranked" in scope:
        return 3
    if "papers" in scope:
        return 2
    return 1


def _sse(event: dict[str, Any]) -> str:
    return f"data: {json.dumps(_to_jsonable(event), default=str)}\n\n"


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump()
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    return value
