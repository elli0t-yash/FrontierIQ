from __future__ import annotations

import json
import logging
import time
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from auth.dependencies import get_current_user
from db.client import get_db
from models import (
    AnnotationCreateRequest,
    BuildRequest,
    CollisionRequest,
    DigestCreateRequest,
    ExtractRequest,
    GapRequest,
    Landscape,
    OrgCreateRequest,
    OrgInviteRequest,
    Paper,
    RerankRequest,
    SearchRequest,
    SynthesizeRequest,
    WorkspaceCreateRequest,
    WorkspaceShareRequest,
)
from pipeline.builder_mode import generate_projects
from pipeline.collision import run_collision, synthesize_collision
from pipeline.diff import run_diff
from pipeline.extract import extract_papers
from pipeline.gap_finder import find_gaps
from pipeline.rerank import rerank_papers
from pipeline.search import search_papers
from pipeline.synthesize import synthesize
from pipeline.velocity import compute_velocity
from workers.digest import configure_digest_scheduler, scheduler


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("research_agent")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_digest_scheduler()
    scheduler.start()
    logger.info("scheduler.started jobs=%s", len(scheduler.get_jobs()))
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)
        logger.info("scheduler.stopped")


app = FastAPI(title="ML Research Landscape Agent", lifespan=lifespan)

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
async def run_pipeline(topic: str, max_results: int = 8, builder_mode: bool = False) -> StreamingResponse:
    logger.info(
        "http.get /api/run connected topic=%r max_results=%s builder_mode=%s",
        topic,
        max_results,
        builder_mode,
    )
    return StreamingResponse(
        _pipeline_events(topic, max_results, builder_mode),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


async def _pipeline_events(topic: str, max_results: int, builder_mode: bool = False) -> AsyncIterator[str]:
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

        if builder_mode:
            stage_started = time.perf_counter()
            logger.info("pipeline.stage5.gaps running")
            yield _sse({"stage": 5, "status": "running"})
            gaps = await find_gaps(topic, enriched, landscape)
            logger.info("pipeline.stage5.gaps done count=%s elapsed=%.2fs", len(gaps.get("gaps", [])), time.perf_counter() - stage_started)
            yield _sse({"stage": 5, "status": "done", "data": gaps})

            stage_started = time.perf_counter()
            logger.info("pipeline.stage6.builder running")
            yield _sse({"stage": 6, "status": "running"})
            projects = await generate_projects(topic, landscape, gaps)
            logger.info("pipeline.stage6.builder done count=%s elapsed=%.2fs", len(projects.get("projects", [])), time.perf_counter() - stage_started)
            yield _sse({"stage": 6, "status": "done", "data": projects})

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


@app.post("/api/gaps")
async def api_gaps(request: GapRequest) -> dict:
    return await find_gaps(request.topic, request.papers, request.landscape)


@app.post("/api/build")
async def api_build(request: BuildRequest) -> dict:
    return await generate_projects(request.topic, request.landscape, request.gaps)


@app.post("/api/collision")
async def api_collision(request: CollisionRequest) -> dict:
    return await run_collision(request.topic_a, request.topic_b)


@app.get("/api/collision/run")
async def api_collision_run(topic_a: str, topic_b: str) -> StreamingResponse:
    return StreamingResponse(
        _collision_events(topic_a, topic_b),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


async def _collision_events(topic_a: str, topic_b: str) -> AsyncIterator[str]:
    try:
        from asyncio import gather

        yield _sse({"stage": 1, "status": "running"})
        papers_a, papers_b = await gather(search_papers(topic_a, 10), search_papers(topic_b, 10))
        yield _sse({"stage": 1, "status": "done", "data": {"papers_a": papers_a, "papers_b": papers_b}})

        yield _sse({"stage": 2, "status": "running"})
        ranked_a, ranked_b = await gather(rerank_papers(topic_a, papers_a), rerank_papers(topic_b, papers_b))
        yield _sse({"stage": 2, "status": "done", "data": {"papers_a": ranked_a, "papers_b": ranked_b}})

        yield _sse({"stage": 3, "status": "running"})
        enriched_a, enriched_b = await gather(extract_papers(topic_a, ranked_a[:5]), extract_papers(topic_b, ranked_b[:5]))
        yield _sse({"stage": 3, "status": "done", "data": {"papers_a": enriched_a, "papers_b": enriched_b}})

        yield _sse({"stage": 4, "status": "running"})
        collision = await synthesize_collision(topic_a, topic_b, enriched_a, enriched_b)
        yield _sse({"stage": 4, "status": "done", "data": {
            "topic_a": topic_a,
            "topic_b": topic_b,
            "papers_a": enriched_a,
            "papers_b": enriched_b,
            "collision": collision,
        }})
        yield _sse({"stage": 0, "status": "complete"})
    except Exception as exc:
        logger.exception("collision.error error=%s", exc)
        yield _sse({"stage": 0, "status": "error", "error": str(exc)})


@app.get("/api/diff/run")
async def api_diff_run(topic: str, window_a: int = 3, window_b: int = 0) -> StreamingResponse:
    return StreamingResponse(
        _diff_events(topic, window_a, window_b),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


async def _diff_events(topic: str, window_a: int, window_b: int) -> AsyncIterator[str]:
    try:
        for stage, label in [(1, "earlier_landscape"), (2, "recent_landscape"), (3, "diff_prepare")]:
            logger.info("diff.%s queued topic=%r", label, topic)
            yield _sse({"stage": stage, "status": "running"})
            yield _sse({"stage": stage, "status": "done", "data": {"label": label}})
        yield _sse({"stage": 4, "status": "running"})
        result = await run_diff(topic, window_a, window_b)
        yield _sse({"stage": 4, "status": "done", "data": result})
        yield _sse({"stage": 0, "status": "complete"})
    except Exception as exc:
        logger.exception("diff.error error=%s", exc)
        yield _sse({"stage": 0, "status": "error", "error": str(exc)})


@app.get("/api/velocity")
async def api_velocity(topic: str, months: int = 24, themes: str | None = Query(default=None)) -> dict:
    theme_list = [theme.strip() for theme in themes.split(",") if theme.strip()] if themes else [topic]
    return await compute_velocity(topic, theme_list, months)


@app.post("/api/workspaces")
async def create_workspace(request: WorkspaceCreateRequest, user: dict = Depends(get_current_user)) -> dict:
    row = {
        "user_id": user["id"],
        "topic": request.topic,
        "result_json": request.result_json,
        "is_shared": request.is_shared,
    }
    result = get_db().table("workspaces").insert(row).execute().data[0]
    return {"id": result["id"], "topic": result["topic"], "created_at": result["created_at"]}


@app.get("/api/workspaces")
async def list_workspaces(user: dict = Depends(get_current_user)) -> list[dict]:
    return (
        get_db()
        .table("workspaces")
        .select("id,topic,created_at,is_shared,org_id")
        .eq("user_id", user["id"])
        .order("created_at", desc=True)
        .limit(50)
        .execute()
        .data
        or []
    )


@app.get("/api/workspaces/{workspace_id}")
async def get_workspace(workspace_id: str, user: dict = Depends(get_current_user)) -> dict:
    row = _workspace_or_404(workspace_id)
    if row["user_id"] != user["id"] and not row.get("is_shared"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return row


@app.delete("/api/workspaces/{workspace_id}")
async def delete_workspace(workspace_id: str, user: dict = Depends(get_current_user)) -> dict:
    row = _workspace_or_404(workspace_id)
    if row["user_id"] != user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    get_db().table("workspaces").delete().eq("id", workspace_id).execute()
    return {"deleted": True}


@app.post("/api/workspaces/{workspace_id}/annotations")
async def add_annotation(workspace_id: str, request: AnnotationCreateRequest, user: dict = Depends(get_current_user)) -> dict:
    row = _workspace_or_404(workspace_id)
    if row["user_id"] != user["id"] and not row.get("is_shared"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return get_db().table("annotations").insert(
        {"workspace_id": workspace_id, "user_id": user["id"], "paper_title": request.paper_title, "note": request.note}
    ).execute().data[0]


@app.get("/api/workspaces/{workspace_id}/annotations")
async def list_annotations(workspace_id: str, user: dict = Depends(get_current_user)) -> list[dict]:
    row = _workspace_or_404(workspace_id)
    if row["user_id"] != user["id"] and not row.get("is_shared"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    return get_db().table("annotations").select("*").eq("workspace_id", workspace_id).order("created_at", desc=True).execute().data or []


@app.post("/api/orgs")
async def create_org(request: OrgCreateRequest, user: dict = Depends(get_current_user)) -> dict:
    db = get_db()
    org = db.table("organisations").insert({"name": request.name}).execute().data[0]
    db.table("org_members").insert({"org_id": org["id"], "user_id": user["id"], "role": "owner"}).execute()
    return org


@app.get("/api/orgs")
async def list_orgs(user: dict = Depends(get_current_user)) -> list[dict]:
    memberships = get_db().table("org_members").select("org_id,role").eq("user_id", user["id"]).execute().data or []
    org_ids = [row["org_id"] for row in memberships]
    if not org_ids:
        return []
    orgs = get_db().table("organisations").select("*").in_("id", org_ids).execute().data or []
    roles = {row["org_id"]: row["role"] for row in memberships}
    return [{**org, "role": roles.get(org["id"])} for org in orgs]


@app.post("/api/orgs/{org_id}/members")
async def invite_member(org_id: str, request: OrgInviteRequest, user: dict = Depends(get_current_user)) -> dict:
    _require_org_owner(org_id, user["id"])
    found = get_db().auth.admin.list_users()
    users = getattr(found, "users", found)
    target = next((item for item in users if getattr(item, "email", None) == request.email), None)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    get_db().table("org_members").upsert({"org_id": org_id, "user_id": target.id, "role": "member"}).execute()
    return {"added": True}


@app.delete("/api/orgs/{org_id}/members/{member_user_id}")
async def remove_member(org_id: str, member_user_id: str, user: dict = Depends(get_current_user)) -> dict:
    _require_org_owner(org_id, user["id"])
    get_db().table("org_members").delete().eq("org_id", org_id).eq("user_id", member_user_id).execute()
    return {"removed": True}


@app.post("/api/workspaces/{workspace_id}/share")
async def share_workspace(workspace_id: str, request: WorkspaceShareRequest, user: dict = Depends(get_current_user)) -> dict:
    row = _workspace_or_404(workspace_id)
    if row["user_id"] != user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    get_db().table("workspaces").update({"org_id": request.org_id, "is_shared": True}).eq("id", workspace_id).execute()
    return {"shared": True}


@app.get("/api/orgs/{org_id}/workspaces")
async def list_org_workspaces(org_id: str, user: dict = Depends(get_current_user)) -> list[dict]:
    _require_org_member(org_id, user["id"])
    return get_db().table("workspaces").select("*").eq("org_id", org_id).eq("is_shared", True).order("created_at", desc=True).execute().data or []


@app.post("/api/digests")
async def create_digest(request: DigestCreateRequest, user: dict = Depends(get_current_user)) -> dict:
    row = {
        "user_id": user["id"],
        "topic": request.topic,
        "email": request.email,
        "frequency": request.frequency,
    }
    return get_db().table("digest_subscriptions").insert(row).execute().data[0]


@app.get("/api/digests")
async def list_digests(user: dict = Depends(get_current_user)) -> list[dict]:
    return get_db().table("digest_subscriptions").select("*").eq("user_id", user["id"]).order("created_at", desc=True).execute().data or []


@app.delete("/api/digests/{digest_id}")
async def delete_digest(digest_id: str, user: dict = Depends(get_current_user)) -> dict:
    rows = get_db().table("digest_subscriptions").select("*").eq("id", digest_id).limit(1).execute().data or []
    if not rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if rows[0]["user_id"] != user["id"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
    get_db().table("digest_subscriptions").delete().eq("id", digest_id).execute()
    return {"deleted": True}


def _workspace_or_404(workspace_id: str) -> dict:
    rows = get_db().table("workspaces").select("*").eq("id", workspace_id).limit(1).execute().data or []
    if not rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return rows[0]


def _require_org_owner(org_id: str, user_id: str) -> None:
    rows = get_db().table("org_members").select("*").eq("org_id", org_id).eq("user_id", user_id).eq("role", "owner").limit(1).execute().data or []
    if not rows:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)


def _require_org_member(org_id: str, user_id: str) -> None:
    rows = get_db().table("org_members").select("*").eq("org_id", org_id).eq("user_id", user_id).limit(1).execute().data or []
    if not rows:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
