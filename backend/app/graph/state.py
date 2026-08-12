"""Shared state passed between graph nodes.

Nodes read the current state and return a partial dict of fields to overwrite.
We deliberately avoid list-append reducers so that nodes retain full control
over collections (e.g. validate must mutate existing evidence in place).
"""
from __future__ import annotations

from typing import List, TypedDict

from ..models import Citation, Conflict, Evidence, SubQuestion


class ResearchState(TypedDict, total=False):
    # Inputs
    query: str
    max_iterations: int

    # Working state
    iteration: int
    sub_questions: List[SubQuestion]
    evidence: List[Evidence]
    conflicts: List[Conflict]
    needs_more_research: bool

    # Outputs
    report: str
    citations: List[Citation]
