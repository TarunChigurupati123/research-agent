"""Domain models shared across the graph, services and API."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------- #
# Research primitives
# --------------------------------------------------------------------------- #
class SubQuestion(BaseModel):
    """A single decomposed facet of the user's query."""

    id: str
    question: str
    rationale: str = ""
    answered: bool = False
    origin: str = "decompose"  # "decompose" | "gap-analysis"


class SourceRef(BaseModel):
    """A web source with a computed credibility score."""

    url: str
    title: str = ""
    domain: str = ""
    credibility: float = 0.5  # 0..1


class Evidence(BaseModel):
    """An atomic claim extracted from a source, tied to a sub-question."""

    id: str
    sub_question_id: str
    claim: str
    snippet: str = ""
    source: SourceRef
    # unverified | corroborated | single-source | disputed
    verification: str = "unverified"
    support_count: int = 1
    confidence: float = 0.0


class ConflictPosition(BaseModel):
    claim: str
    sources: List[str] = Field(default_factory=list)


class Conflict(BaseModel):
    """Two or more mutually incompatible positions found across sources."""

    id: str
    topic: str
    description: str
    positions: List[ConflictPosition] = Field(default_factory=list)


class Citation(BaseModel):
    marker: int
    url: str
    title: str = ""
    domain: str = ""
    credibility: float = 0.5


# --------------------------------------------------------------------------- #
# API contracts
# --------------------------------------------------------------------------- #
class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=2000)
    max_iterations: Optional[int] = None


class ResearchResponse(BaseModel):
    query: str
    report: str
    sub_questions: List[SubQuestion]
    evidence: List[Evidence]
    conflicts: List[Conflict]
    citations: List[Citation]
    iterations: int
