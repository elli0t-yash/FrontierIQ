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
        "For each open problem or gap, generate a concrete software project. Return ONLY JSON with this exact schema: "
        '{"projects":[{"name":"short project name","tagline":"one line description",'
        '"what_to_build":"specific artifact: library, tool, dataset, benchmark, API, or eval harness",'
        '"technical_approach":"implementation decisions and stack",'
        '"difficulty":"weekend","existing_tools":["tool"],"target_users":"specific user group",'
        '"why_now":"why this is buildable now from the research state"}]}.\n'
        "Every project MUST include all fields. Difficulty MUST be one of weekend, 1-month, 6-month. "
        "Do not suggest generic model fine-tunes or vague apps. Bias toward tools, libraries, benchmarks, and datasets. "
        "Aim for 5-7 projects."
    )
    try:
        payload = await local_json(prompt, task="builder_mode")
        if isinstance(payload, dict) and isinstance(payload.get("projects"), list):
            normalized = _normalize_projects(topic, landscape, gaps, payload)
            logger.info("stage.builder.done source=local_llm count=%s", len(normalized["projects"]))
            return normalized
    except Exception as exc:
        logger.exception("stage.builder.local_llm_error error=%s", exc)
    return _fallback_projects(topic, landscape, gaps)


def _normalize_projects(topic: str, landscape: Landscape, gaps: dict, payload: dict) -> dict:
    fallback = _fallback_projects(topic, landscape, gaps)
    normalized = []
    for index, raw in enumerate(payload.get("projects", [])):
        if not isinstance(raw, dict):
            continue
        fallback_project = fallback["projects"][min(index, len(fallback["projects"]) - 1)] if fallback["projects"] else _default_project(topic, index)
        difficulty = _pick(raw, ["difficulty", "scope", "timeframe"], fallback_project["difficulty"])
        if difficulty not in {"weekend", "1-month", "6-month"}:
            difficulty = fallback_project["difficulty"]
        tools = raw.get("existing_tools") or raw.get("tools") or raw.get("libraries") or fallback_project["existing_tools"]
        if isinstance(tools, str):
            tools = [item.strip() for item in tools.split(",") if item.strip()]
        if not isinstance(tools, list) or not tools:
            tools = fallback_project["existing_tools"]
        normalized.append(
            {
                "name": _pick(raw, ["name", "title", "project_name"], fallback_project["name"]),
                "tagline": _pick(raw, ["tagline", "summary", "one_liner"], fallback_project["tagline"]),
                "what_to_build": _pick(raw, ["what_to_build", "artifact", "build", "description"], fallback_project["what_to_build"]),
                "technical_approach": _pick(raw, ["technical_approach", "approach", "implementation", "stack"], fallback_project["technical_approach"]),
                "difficulty": difficulty,
                "existing_tools": [str(tool).strip() for tool in tools if str(tool).strip()][:8],
                "target_users": _pick(raw, ["target_users", "users", "audience"], fallback_project["target_users"]),
                "why_now": _pick(raw, ["why_now", "rationale", "timing"], fallback_project["why_now"]),
            }
        )
    if not normalized:
        normalized = fallback["projects"]
    return {"projects": normalized[:7]}


def _pick(source: dict, keys: list[str], fallback: str) -> str:
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return fallback


def _fallback_projects(topic: str, landscape: Landscape, gaps: dict) -> dict:
    items = (gaps.get("gaps") or [])[:5]
    if not items:
        items = [{"title": problem, "description": problem} for problem in landscape.open_problems[:5]]
    projects = []
    for index, item in enumerate(items):
        project = _default_project(topic, index)
        project["name"] = truncate(item.get("title") or project["name"], 48)
        project["what_to_build"] = item.get("suggested_direction") or item.get("description") or project["what_to_build"]
        projects.append(project)
    return {"projects": projects}


def _default_project(topic: str, index: int) -> dict:
    return {
        "name": f"{topic.title()} Evaluation Kit {index + 1}",
        "tagline": f"A practical research infrastructure project for {topic}.",
        "what_to_build": "A reusable benchmark, dataset, or evaluation harness with documented baselines.",
        "technical_approach": "FastAPI for orchestration, Python metric runners, versioned JSON/Parquet datasets, and a React dashboard for reports.",
        "difficulty": ["weekend", "1-month", "6-month"][min(index, 2)],
        "existing_tools": ["arXiv", "FastAPI", "React", "Ollama"],
        "target_users": "Researchers and engineers comparing methods in this area.",
        "why_now": "The current paper landscape exposes recurring evaluation gaps that can be turned into shared tooling.",
    }
