r"""Assemble the research agent as a LangGraph state machine.

    decompose -> research -> validate --(gaps & budget left)--> research
                                     \--(sufficient)--> conflicts -> synthesize -> END
"""
from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from .nodes import decompose, detect_conflicts, research, synthesize, validate
from .state import ResearchState


def _route_after_validate(state: ResearchState) -> str:
    """Loop back for another research pass, or move on to conflict detection."""
    return "research" if state.get("needs_more_research") else "conflicts"


def build_graph():
    g = StateGraph(ResearchState)

    g.add_node("decompose", decompose)
    g.add_node("research", research)
    g.add_node("validate", validate)
    g.add_node("conflicts", detect_conflicts)
    g.add_node("synthesize", synthesize)

    g.add_edge(START, "decompose")
    g.add_edge("decompose", "research")
    g.add_edge("research", "validate")
    g.add_conditional_edges(
        "validate",
        _route_after_validate,
        {"research": "research", "conflicts": "conflicts"},
    )
    g.add_edge("conflicts", "synthesize")
    g.add_edge("synthesize", END)

    return g.compile()


@lru_cache
def get_graph():
    """Compiled graph singleton."""
    return build_graph()
