"""Node 2 — Multi-source research.

For every unanswered sub-question: run a web search, persist retrieved passages
to the vector store, then use the LLM to extract atomic, source-attributed
claims. Credibility priors are attached per source.
"""
from __future__ import annotations

import uuid
from typing import List

from ...models import Evidence, SourceRef, SubQuestion
from ...services import llm, search, vectorstore
from ...utils.credibility import score_domain
from ..state import ResearchState

_SYSTEM = """You extract factual claims from a source in service of one \
sub-question. Read the passage and list the atomic claims it makes that are \
relevant to the sub-question. Each claim must be a single, self-contained, \
verifiable statement — no compound sentences, no opinion, no hedging.
Return a JSON array of strings (the claims). If nothing is relevant, return []."""


def _claims_from_source(sub_question: str, title: str, text: str) -> List[str]:
    if not text.strip():
        return []
    user = (
        f"Sub-question:\n{sub_question}\n\n"
        f"Source title: {title}\n"
        f"Source passage:\n{text[:6000]}"
    )
    data = llm.complete_json(_SYSTEM, user)
    if isinstance(data, list):
        return [str(c).strip() for c in data if str(c).strip()]
    if isinstance(data, dict):
        return [str(c).strip() for c in data.get("claims", []) if str(c).strip()]
    return []


def research(state: ResearchState) -> ResearchState:
    sub_questions: List[SubQuestion] = state["sub_questions"]
    evidence: List[Evidence] = list(state.get("evidence", []))
    iteration = state.get("iteration", 0) + 1

    for sq in sub_questions:
        if sq.answered:
            continue

        results = search.search(sq.question)

        # Persist passages for cross-iteration recall / dedup.
        vectorstore.upsert_chunks(
            [
                {
                    "text": r["raw_content"] or r["content"],
                    "url": r["url"],
                    "title": r["title"],
                    "domain": r["domain"],
                    "sub_question_id": sq.id,
                }
                for r in results
                if (r["raw_content"] or r["content"])
            ]
        )

        for r in results:
            source = SourceRef(
                url=r["url"],
                title=r["title"],
                domain=r["domain"],
                credibility=score_domain(r["domain"]),
            )
            claims = _claims_from_source(
                sq.question, r["title"], r["raw_content"] or r["content"]
            )
            for claim in claims:
                evidence.append(
                    Evidence(
                        id=str(uuid.uuid4()),
                        sub_question_id=sq.id,
                        claim=claim,
                        snippet=r["content"][:400],
                        source=source,
                    )
                )
        sq.answered = True

    return {
        "evidence": evidence,
        "sub_questions": sub_questions,
        "iteration": iteration,
    }
