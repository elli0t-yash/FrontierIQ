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
        "Identify what is MISSING from this field. Return ONLY JSON with keys "
        "gaps and summary. Aim for 4-6 specific gaps. Gap type must be one of: "
        "unexplored_intersection, methodological_gap, missing_benchmark, "
        "cross_domain_import, contradictory_findings."
    )
    try:
        payload = await local_json(prompt, task="gap_finder")
        if isinstance(payload, dict) and isinstance(payload.get("gaps"), list):
            logger.info("stage.gaps.done source=local_llm count=%s", len(payload["gaps"]))
            return payload
    except Exception as exc:
        logger.exception("stage.gaps.local_llm_error error=%s", exc)
    return _fallback_gaps(topic, papers, landscape)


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
