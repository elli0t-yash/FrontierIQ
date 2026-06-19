from __future__ import annotations

import logging
import os
from datetime import UTC, datetime, timedelta

import resend
from apscheduler.schedulers.background import BackgroundScheduler

from db.client import get_db
from pipeline.extract import extract_papers
from pipeline.rerank import rerank_papers
from pipeline.search import search_papers
from pipeline.synthesize import synthesize


logger = logging.getLogger("research_agent")
scheduler = BackgroundScheduler(timezone="UTC")


def configure_digest_scheduler() -> None:
    if not scheduler.get_job("weekly_digest"):
        scheduler.add_job(run_digest_job, "cron", day_of_week="sun", hour=8, minute=0, id="weekly_digest")


def run_digest_job() -> None:
    import asyncio

    asyncio.run(run_due_digests())


async def run_due_digests() -> None:
    try:
        db = get_db()
    except Exception as exc:
        logger.warning("digest.skip reason=supabase_not_configured error=%s", exc)
        return
    cutoff = (datetime.now(UTC) - timedelta(days=6)).isoformat()
    rows = (
        db.table("digest_subscriptions")
        .select("*")
        .or_(f"last_sent_at.is.null,last_sent_at.lt.{cutoff}")
        .execute()
        .data
        or []
    )
    logger.info("digest.start due_count=%s", len(rows))
    for row in rows:
        await _process_subscription(row)


async def _process_subscription(row: dict) -> None:
    topic = row["topic"]
    papers = await search_papers(topic, 8)
    ranked = await rerank_papers(topic, papers)
    enriched = await extract_papers(topic, ranked)
    landscape = await synthesize(topic, enriched)
    current = {"papers": [paper.model_dump() for paper in enriched], "landscape": landscape.model_dump()}
    diff = _diff(row.get("last_snapshot"), current)
    if not any(diff.values()):
        logger.info("digest.skip topic=%r reason=no_changes", topic)
        return
    _send_email(row["email"], topic, diff)
    get_db().table("digest_subscriptions").update(
        {"last_sent_at": datetime.now(UTC).isoformat(), "last_snapshot": current}
    ).eq("id", row["id"]).execute()


def _diff(snapshot: dict | None, current: dict) -> dict:
    old = snapshot or {"papers": [], "landscape": {"open_problems": [], "key_themes": []}}
    old_titles = {paper.get("title") for paper in old.get("papers", [])}
    new_titles = {paper.get("title") for paper in current.get("papers", [])}
    old_landscape = old.get("landscape", {})
    new_landscape = current.get("landscape", {})
    old_problems = set(old_landscape.get("open_problems", []))
    new_problems = set(new_landscape.get("open_problems", []))
    old_themes = {theme.get("name") for theme in old_landscape.get("key_themes", [])}
    new_themes = {theme.get("name") for theme in new_landscape.get("key_themes", [])}
    return {
        "new_papers": sorted(new_titles - old_titles),
        "resolved_problems": sorted(old_problems - new_problems),
        "new_problems": sorted(new_problems - old_problems),
        "theme_changes": sorted((new_themes - old_themes) | (old_themes - new_themes)),
    }


def _send_email(email: str, topic: str, diff: dict) -> None:
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        logger.warning("digest.email.skip reason=resend_not_configured topic=%r", topic)
        return
    resend.api_key = api_key
    frontend = os.getenv("FRONTEND_URL", "http://localhost:3001")
    html = f"""
    <h1>ML Research Digest: {topic}</h1>
    <h2>New this period</h2><ul>{''.join(f'<li>{item}</li>' for item in diff['new_papers'])}</ul>
    <h2>Problems resolved</h2><ul>{''.join(f'<li>{item}</li>' for item in diff['resolved_problems'])}</ul>
    <h2>New open problems</h2><ul>{''.join(f'<li>{item}</li>' for item in diff['new_problems'])}</ul>
    <h2>Theme shifts</h2><ul>{''.join(f'<li>{item}</li>' for item in diff['theme_changes'])}</ul>
    <p><a href="{frontend}/workspace">View full landscape</a></p>
    """
    resend.Emails.send(
        {
            "from": "digest@yourdomain.com",
            "to": email,
            "subject": f"Research update: {topic} - {datetime.now(UTC).date()}",
            "html": html,
        }
    )
