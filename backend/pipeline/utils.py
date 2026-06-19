from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

import httpx


LOCAL_LLM_URL = "http://localhost:11434/api/generate"
LOCAL_LLM_MODEL = "llama3.1:8b"
logger = logging.getLogger("research_agent")


async def local_json(prompt: str, task: str) -> Any:
    url = os.getenv("LOCAL_LLM_URL", LOCAL_LLM_URL)
    model = os.getenv("LOCAL_LLM_MODEL", LOCAL_LLM_MODEL)
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1, "num_ctx": 8192},
    }
    started = time.perf_counter()
    logger.info(
        "local_llm.start task=%s model=%s url=%s prompt_chars=%s",
        task,
        model,
        url,
        len(prompt),
    )
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
    text = response.json().get("response", "")
    elapsed = time.perf_counter() - started
    logger.info(
        "local_llm.done task=%s elapsed=%.2fs response_chars=%s",
        task,
        elapsed,
        len(text),
    )
    return json.loads(text)


def truncate(text: str | None, limit: int) -> str:
    if not text:
        return ""
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "..."


def key(title: str) -> str:
    return " ".join(title.lower().split())


def optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def score(value: Any) -> int | None:
    try:
        return max(1, min(10, int(value)))
    except (TypeError, ValueError):
        return None
