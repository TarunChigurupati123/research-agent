"""Node 3 — Validation & gap analysis.

Two jobs:
1. Corroboration — cluster semantically-equivalent claims. A cluster backed by
   >= MIN_CORROBORATION *independent domains* is "corroborated"; otherwise it is
   "single-source". Confidence blends corroboration breadth with the mean
   source credibility of the cluster.
2. Gap analysis — ask the LLM whether the gathered evidence sufficiently covers
   the original query. If not (and iterations remain), emit follow-up
   sub-questions and request another research pass.
"""
from __future__ import annotations

import uuid
from typing import List

from ...config import get_settings
from ...models import Evidence, SubQuestion
from ...services import llm
from ...services.embeddings import cluster, embed
from ..state import ResearchState

_GAP_SYSTEM = """You audit research coverage. Given the original query and the \
list of claims gathered so far, decide whether the evidence is sufficient to \
write a comprehensive, well-supported report.
Return JSON: {"sufficient": bool, "missing": [ {"question": str, "rationale": \
str} ]}. List at most 3 missing sub-questions; use [] when sufficient."""


def _corroborate(evidence: List[Evidence]) -> None:
    """Mutate evidence in place: set verification / support_count / confidence."""
    if not evidence:
        return
    settings = get_settings()
    vectors = embed([e.claim for e in evidence])
    clusters = cluster(vectors, settings.similarity_threshold)

    for group in clusters:
        members = [evidence[i] for i in group]
        domains = {m.source.domain for m in members if m.source.domain}
        support = max(len(domains), 1)
        mean_cred = sum(m.source.credibility for m in members) / len(members)

        if support >= settings.min_corroboration:
            status = "corroborated"
        else:
            status = "single-source"

        # Confidence: corroboration breadth (capped) blended with credibility.
        breadth = min(support / settings.min_corroboration, 1.0)
        confidence = round(0.6 * breadth + 0.4 * mean_cred, 3)

        for m in members:
            m.verification = status
            m.support_count = support
            m.confidence = confidence


def validate(state: ResearchState) -> ResearchState:
    evidence: List[Evidence] = state["evidence"]
    _corroborate(evidence)

    settings = get_settings()
    max_iter = state.get("max_iterations", settings.max_iterations)
    iteration = state.get("iteration", 1)

    needs_more = False
    sub_questions: List[SubQuestion] = state["sub_questions"]

    if iteration < max_iter and evidence:
        claim_digest = "\n".join(f"- {e.claim}" for e in evidence[:80])
        audit = llm.complete_json(
            _GAP_SYSTEM,
            f"Original query:\n{state['query']}\n\nClaims gathered:\n{claim_digest}",
        )
        if isinstance(audit, dict) and not audit.get("sufficient", True):
            for item in audit.get("missing", [])[:3]:
                q = (item.get("question") or "").strip()
                if not q:
                    continue
                sub_questions.append(
                    SubQuestion(
                        id=str(uuid.uuid4()),
                        question=q,
                        rationale=(item.get("rationale") or "").strip(),
                        origin="gap-analysis",
                    )
                )
                needs_more = True

    return {
        "evidence": evidence,
        "sub_questions": sub_questions,
        "needs_more_research": needs_more,
    }
