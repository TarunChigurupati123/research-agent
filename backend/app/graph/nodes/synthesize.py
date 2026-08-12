"""Node 5 — Report synthesis.

Assign a stable citation marker to every unique source, feed the model a
digest of claims (with markers, verification status and confidence) plus the
detected conflicts, and have it write a structured, inline-cited report.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List

from ...models import Citation, Conflict, Evidence
from ...services import llm
from ..state import ResearchState

_SYSTEM = """You are a research analyst writing a comprehensive report.

Rules:
- Use ONLY the provided claims; do not introduce outside facts.
- Cite every factual sentence with inline markers like [1] or [2][3], using the \
marker numbers exactly as given. Never invent markers.
- Prefer corroborated claims. When you rely on a single-source or low-credibility \
claim, flag the uncertainty in prose.
- Include a dedicated "## Conflicting evidence" section that presents each \
conflict neutrally, attributing each side to its sources — do not resolve a \
conflict unless the evidence clearly favors one side.
- Structure: a short "## Summary", themed "## " sections, then "## Conflicting \
evidence", then "## Confidence & limitations".
Write in clear Markdown. Do NOT append a references list — it is added \
programmatically."""


def _build_citations(evidence: List[Evidence]) -> Dict[str, Citation]:
    """Map url -> Citation with stable, 1-based markers (insertion order)."""
    ordered: "OrderedDict[str, Citation]" = OrderedDict()
    for e in evidence:
        url = e.source.url
        if url and url not in ordered:
            ordered[url] = Citation(
                marker=len(ordered) + 1,
                url=url,
                title=e.source.title,
                domain=e.source.domain,
                credibility=e.source.credibility,
            )
    return ordered


def _digest(evidence: List[Evidence], cite_by_url: Dict[str, Citation]) -> str:
    lines = []
    for e in evidence:
        cit = cite_by_url.get(e.source.url)
        if cit is None:  # source without a usable URL — skip from the digest
            continue
        marker = cit.marker
        lines.append(
            f"[{marker}] ({e.verification}, conf={e.confidence}, "
            f"cred={e.source.credibility:.2f}) {e.claim}"
        )
    return "\n".join(lines)


def _conflicts_block(conflicts: List[Conflict],
                     cite_by_url: Dict[str, Citation]) -> str:
    if not conflicts:
        return "None detected."
    out = []
    for c in conflicts:
        out.append(f"- Topic: {c.topic}\n  {c.description}")
        for p in c.positions:
            markers = "".join(
                f"[{cite_by_url[u].marker}]" for u in p.sources if u in cite_by_url
            )
            out.append(f"    * {p.claim} {markers}")
    return "\n".join(out)


def _references(cite_by_url: Dict[str, Citation]) -> str:
    lines = ["\n## References"]
    for cit in cite_by_url.values():
        title = cit.title or cit.url
        lines.append(f"{cit.marker}. [{title}]({cit.url}) — {cit.domain}")
    return "\n".join(lines)


def synthesize(state: ResearchState) -> ResearchState:
    evidence: List[Evidence] = state["evidence"]
    conflicts: List[Conflict] = state.get("conflicts", [])

    if not evidence:
        return {
            "report": "No evidence could be gathered for this query.",
            "citations": [],
        }

    cite_by_url = _build_citations(evidence)

    user = (
        f"Research query:\n{state['query']}\n\n"
        f"Claims (each prefixed with its citation marker):\n"
        f"{_digest(evidence, cite_by_url)}\n\n"
        f"Detected conflicts:\n{_conflicts_block(conflicts, cite_by_url)}"
    )
    body = llm.complete(_SYSTEM, user, max_tokens=4096, temperature=0.3)

    report = f"{body.strip()}\n{_references(cite_by_url)}"
    return {"report": report, "citations": list(cite_by_url.values())}
