"""Node 1 — Query decomposition.

Turns a broad, possibly multi-part query into 3–6 focused, independently
researchable sub-questions.
"""
from __future__ import annotations

import uuid

from ...models import SubQuestion
from ...services import llm
from ..state import ResearchState

_SYSTEM = """You are a research planner. Given a user's research query, break it \
into 3 to 6 focused sub-questions that together fully cover the query. Each \
sub-question must be:
- independently researchable with a web search,
- non-overlapping with the others,
- specific enough to yield factual, citable answers.
Return a JSON array of objects with keys "question" and "rationale"."""


def decompose(state: ResearchState) -> ResearchState:
    query = state["query"]
    data = llm.complete_json(_SYSTEM, f"Research query:\n{query}")

    sub_questions = []
    for item in data if isinstance(data, list) else data.get("sub_questions", []):
        q = (item.get("question") or "").strip()
        if not q:
            continue
        sub_questions.append(
            SubQuestion(
                id=str(uuid.uuid4()),
                question=q,
                rationale=(item.get("rationale") or "").strip(),
                origin="decompose",
            )
        )

    # Fallback: if the model returned nothing usable, research the query itself.
    if not sub_questions:
        sub_questions = [
            SubQuestion(id=str(uuid.uuid4()), question=query, origin="decompose")
        ]

    return {
        "sub_questions": sub_questions,
        "evidence": [],
        "conflicts": [],
        "iteration": 0,
        "needs_more_research": False,
    }
