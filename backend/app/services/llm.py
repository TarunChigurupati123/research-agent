"""LLM wrapper for any OpenAI-compatible provider (Groq, Ollama, etc.).

Drop-in replacement for the Anthropic version. It keeps the same public
interface — complete() and complete_json() — so no other file changes.

Configure via environment (in backend/.env):

  # ---- Free cloud option: Groq ----
  LLM_BASE_URL=https://api.groq.com/openai/v1
  LLM_API_KEY=gsk_your_groq_key_here
  LLM_MODEL=llama-3.3-70b-versatile

  # ---- Free local option: Ollama (after `ollama pull llama3.1`) ----
  # LLM_BASE_URL=http://localhost:11434/v1
  # LLM_API_KEY=ollama          # any non-empty string
  # LLM_MODEL=llama3.1
"""
from __future__ import annotations

import json
import os
import re
import time
from functools import lru_cache
from typing import Any

from openai import OpenAI

from ..config import get_settings


@lru_cache
def _client() -> OpenAI:
    return OpenAI(
        base_url=os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
        # Most OpenAI-compatible servers need *some* key; Ollama ignores it.
        api_key=os.getenv("LLM_API_KEY", "not-needed"),
    )


def _model() -> str:
    return os.getenv("LLM_MODEL", get_settings().llm_model)


def complete(system: str, user: str, max_tokens: int | None = None,
             temperature: float = 0.2, _retries: int = 4) -> str:
    """Single-turn completion with simple backoff for free-tier rate limits."""
    settings = get_settings()
    delay = 2.0
    last_err: Exception | None = None
    for _ in range(_retries):
        try:
            resp = _client().chat.completions.create(
                model=_model(),
                max_tokens=max_tokens or settings.llm_max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as exc:  # includes 429 rate-limit on free tiers
            last_err = exc
            if "429" in str(exc) or "rate" in str(exc).lower():
                time.sleep(delay)
                delay *= 2  # exponential backoff
                continue
            raise
    raise RuntimeError(f"LLM call failed after retries: {last_err}")


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _extract_json(text: str) -> str:
    cleaned = _FENCE.sub("", text).strip()
    start = min(
        (i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1),
        default=-1,
    )
    if start == -1:
        return cleaned
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    return cleaned[start : end + 1] if end != -1 else cleaned


def complete_json(system: str, user: str, max_tokens: int | None = None) -> Any:
    """Call the model and parse JSON, tolerating fences/prose (repairs once)."""
    system = system + "\n\nRespond with valid JSON only. No fences, no prose."
    raw = complete(system, user, max_tokens=max_tokens, temperature=0.0)
    try:
        return json.loads(_extract_json(raw))
    except json.JSONDecodeError:
        repaired = complete(
            "You fix malformed JSON. Output only corrected JSON.",
            f"Fix this into valid JSON:\n{raw}",
            temperature=0.0,
        )
        return json.loads(_extract_json(repaired))
