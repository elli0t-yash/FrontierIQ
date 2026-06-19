from __future__ import annotations

import json
import logging

from models import Landscape
from pipeline.utils import local_json, truncate


logger = logging.getLogger("research_agent")


async def generate_projects(topic: str, landscape: Landscape, gaps: dict) -> dict:
    gap_text = [
        f"{gap.get('title', '')}: {gap.get('description', '')}"
        for gap in gaps.get("gaps", [])[:7]
    ]
    prompt = (
        f'You are advising a software engineer who wants to build something in the "{topic}" space.\n'
        f"Current open problems:\n{json.dumps(landscape.open_problems[:6], ensure_ascii=False)}\n"
        f"Research gaps identified:\n{json.dumps(gap_text, ensure_ascii=False)}\n"
        "For each open problem or gap, generate a concrete software project. "
        "Return ONLY JSON with a projects array. Aim for 5-7 projects biased toward tools, libraries, benchmarks, and datasets."
    )
    try:
        payload = await local_json(prompt, task="builder_mode")
        if isinstance(payload, dict) and isinstance(payload.get("projects"), list):
            logger.info("stage.builder.done source=local_llm count=%s", len(payload["projects"]))
            return payload
    except Exception as exc:
        logger.exception("stage.builder.local_llm_error error=%s", exc)
    return _fallback_projects(topic, landscape, gaps)


def _fallback_projects(topic: str, landscape: Landscape, gaps: dict) -> dict:
    items = (gaps.get("gaps") or [])[:5]
    if not items:
        items = [{"title": problem, "description": problem} for problem in landscape.open_problems[:5]]
    projects = []
    for index, item in enumerate(items):
        name = truncate(item.get("title") or f"{topic} Tool {index + 1}", 48)
        projects.append(
            {
                "name": name,
                "tagline": f"A practical tool for {topic} researchers.",
                "what_to_build": item.get("suggested_direction") or item.get("description") or "A reusable evaluation artifact.",
                "technical_approach": "FastAPI service, reproducible datasets, metric runners, and a lightweight React dashboard.",
                "difficulty": ["weekend", "1-month", "6-month"][min(index, 2)],
                "existing_tools": ["arXiv", "FastAPI", "React", "Ollama"],
                "target_users": "Researchers and engineers comparing methods in this area.",
                "why_now": "The current landscape exposes enough papers and gaps to turn review work into useful infrastructure.",
            }
        )
    return {"projects": projects}
