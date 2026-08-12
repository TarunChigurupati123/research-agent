"""Node 4 — Conflict detection.

Group topically-related claims (looser threshold than the corroboration step),
then ask the LLM whether any group contains mutually incompatible positions.
Genuine conflicts are recorded with the opposing claims and their sources, and
the underlying evidence is marked "disputed".
"""
from __future__ import annotations

import uuid
from typing import Dict, List

from ...models import Conflict, ConflictPosition, Evidence
from ...services import llm
from ...services.embeddings import cluster, embed
from ..state import ResearchState

# Looser than corroboration: we want same-topic, not same-claim.
_TOPIC_THRESHOLD = 0.62

_SYSTEM = """You detect factual contradictions among claims about the same \
topic. Given a numbered list of claims, identify sets of claims that cannot all \
be true at once (conflicting numbers, dates, causes, conclusions, etc.).
Return JSON: {"conflicts": [ {"topic": str, "description": str, "positions": [ \
{"claim_indices": [int], "summary": str} ]} ]}. Only report genuine \
contradictions — differing emphasis or scope is NOT a conflict. Return an empty \
list when there are none."""


def detect_conflicts(state: ResearchState) -> ResearchState:
    evidence: List[Evidence] = state["evidence"]
    conflicts: List[Conflict] = []

    if len(evidence) < 2:
        return {"conflicts": conflicts, "evidence": evidence}

    vectors = embed([e.claim for e in evidence])
    groups = cluster(vectors, _TOPIC_THRESHOLD)
    by_id: Dict[str, Evidence] = {e.id: e for e in evidence}

    for group in groups:
        if len(group) < 2:
            continue
        members = [evidence[i] for i in group]
        numbered = "\n".join(f"[{n}] {m.claim}" for n, m in enumerate(members))
        data = llm.complete_json(_SYSTEM, f"Claims:\n{numbered}")
        found = data.get("conflicts", []) if isinstance(data, dict) else []

        for c in found:
            positions: List[ConflictPosition] = []
            disputed_ids: set[str] = set()
            for pos in c.get("positions", []):
                srcs, claims = [], []
                for idx in pos.get("claim_indices", []):
                    if 0 <= idx < len(members):
                        m = members[idx]
                        claims.append(m.claim)
                        srcs.append(m.source.url)
                        disputed_ids.add(m.id)
                if claims:
                    positions.append(
                        ConflictPosition(
                            claim=pos.get("summary") or claims[0],
                            sources=sorted(set(srcs)),
                        )
                    )
            if len(positions) >= 2:
                conflicts.append(
                    Conflict(
                        id=str(uuid.uuid4()),
                        topic=c.get("topic", "").strip() or "Conflicting evidence",
                        description=c.get("description", "").strip(),
                        positions=positions,
                    )
                )
                for eid in disputed_ids:
                    by_id[eid].verification = "disputed"

    return {"conflicts": conflicts, "evidence": evidence}
