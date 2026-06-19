from __future__ import annotations

import json
import logging

from models import Landscape, Paper
from pipeline.utils import local_json, truncate


logger = logging.getLogger("research_agent")


async def find_gaps(topic: str, papers: list[Paper], landscape: Landscape) -> dict:
    paper_payload = [
        {
            "title": truncate(p.title, 140),
            "contribution": truncate(p.contribution, 180),
            "method": truncate(p.method, 160),
            "tags": p.tags or [],
        }
        for p in papers[:10]
    ]
    theme_payload = [
        {"name": theme.name, "description": truncate(theme.description, 160)}
        for theme in landscape.key_themes[:6]
    ]
    prompt = (
        f'You are an expert ML researcher analysing the "{topic}" field.\n'
        f"Papers in the field:\n{json.dumps(paper_payload, ensure_ascii=False)}\n"
        f"Current research themes:\n{json.dumps(theme_payload, ensure_ascii=False)}\n"
        "Identify what is MISSING from this field. Return ONLY JSON with this exact schema: "
        '{"gaps":[{"type":"missing_benchmark","title":"specific short name",'
        '"description":"two concrete sentences naming methods, datasets, or evaluation settings",'
        '"evidence":"specific paper titles or theme names that reveal the gap",'
        '"suggested_direction":"one concrete buildable research or engineering direction"}],'
        '"summary":"one specific sentence naming the biggest blindspot"}.\n'
        "Every gap MUST include non-empty type, title, description, evidence, and suggested_direction. "
        "Do not use generic phrases such as 'more research is needed', 'future work should explore', "
        "'lack of research', or 'not enough studies'. Be specific and grounded in the provided papers. "
        "Aim for 4-6 specific gaps. Gap type must be one of: "
        "unexplored_intersection, methodological_gap, missing_benchmark, "
        "cross_domain_import, contradictory_findings."
    )
    try:
        payload = await local_json(prompt, task="gap_finder")
        if isinstance(payload, dict) and isinstance(payload.get("gaps"), list):
            normalized = _normalize_gaps(topic, payload, papers, landscape)
            logger.info("stage.gaps.done source=local_llm count=%s", len(normalized["gaps"]))
            return normalized
    except Exception as exc:
        logger.exception("stage.gaps.local_llm_error error=%s", exc)
    return _fallback_gaps(topic, papers, landscape)


def _normalize_gaps(topic: str, payload: dict, papers: list[Paper], landscape: Landscape) -> dict:
    fallback = _fallback_gaps(topic, papers, landscape)
    normalized = []
    for index, raw in enumerate(payload.get("gaps", [])):
        if not isinstance(raw, dict):
            continue
        fallback_gap = fallback["gaps"][min(index, len(fallback["gaps"]) - 1)]
        gap_type = _pick(raw, ["type", "gap_type", "category"], fallback_gap["type"])
        if gap_type not in {
            "unexplored_intersection",
            "methodological_gap",
            "missing_benchmark",
            "cross_domain_import",
            "contradictory_findings",
        }:
            gap_type = fallback_gap["type"]
        title = _pick(raw, ["title", "name", "gap", "gap_title"], fallback_gap["title"])
        description = _specific_text(
            _pick(raw, ["description", "details", "why_it_matters", "rationale"], fallback_gap["description"]),
            fallback_gap["description"],
        )
        evidence = _pick(raw, ["evidence", "supporting_evidence", "basis", "paper_evidence"], fallback_gap["evidence"])
        direction = _pick(
            raw,
            ["suggested_direction", "direction", "recommendation", "proposal", "next_step"],
            fallback_gap["suggested_direction"],
        )
        normalized.append(
            {
                "type": gap_type,
                "title": title,
                "description": description,
                "evidence": evidence,
                "suggested_direction": direction,
            }
        )
    if not normalized:
        normalized = fallback["gaps"]
    summary = _specific_text(_pick(payload, ["summary", "blindspot", "overview"], fallback["summary"]), fallback["summary"])
    return {"gaps": normalized[:6], "summary": summary}


def _pick(source: dict, keys: list[str], fallback: str) -> str:
    for key in keys:
        value = source.get(key)
        if isinstance(value, list):
            value = "; ".join(str(item) for item in value if str(item).strip())
        if value is not None and str(value).strip():
            return str(value).strip()
    return fallback


def _specific_text(value: str, fallback: str) -> str:
    generic = [
        "more research is needed",
        "future work should explore",
        "lack of research",
        "not enough studies",
        "further investigation",
        "needs more research",
    ]
    lowered = value.lower()
    if any(phrase in lowered for phrase in generic):
        return fallback
    return value


def _fallback_gaps(topic: str, papers: list[Paper], landscape: Landscape) -> dict:
    themes = [theme.name for theme in landscape.key_themes[:3]] or ["Core Methods"]
    gaps = [
        {
            "type": "missing_benchmark",
            "title": f"Shared benchmark for {topic}",
            "description": "The papers do not expose a common evaluation protocol. This makes it hard to compare progress across methods.",
            "evidence": f"Visible across themes: {', '.join(themes)}.",
            "suggested_direction": "Create a reproducible benchmark suite with fixed datasets, metrics, and baseline implementations.",
        },
        {
            "type": "methodological_gap",
            "title": "Ablation and reproducibility gap",
            "description": "Several contributions are method-focused, but reproducibility signals are uneven. Stronger ablations would clarify which design choices matter.",
            "evidence": f"Generated from {len(papers)} ranked papers and the synthesized open problems.",
            "suggested_direction": "Build an evaluation harness that reruns methods under controlled ablations.",
        },
    ]
    return {"gaps": gaps, "summary": f"The biggest blindspot in {topic} is comparable, reproducible evaluation."}
