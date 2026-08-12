"""FastAPI entrypoint for the autonomous research agent."""
from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from .config import get_settings
from .graph.builder import get_graph
from .models import (
    Citation,
    Conflict,
    Evidence,
    ResearchRequest,
    ResearchResponse,
    SubQuestion,
)

settings = get_settings()
app = FastAPI(title="Autonomous Research Agent", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Human-readable labels streamed to the UI as each node completes.
_NODE_LABELS = {
    "decompose": "Decomposed query into sub-questions",
    "research": "Gathered evidence from web sources",
    "validate": "Validated & cross-checked claims",
    "conflicts": "Scanned for conflicting evidence",
    "synthesize": "Synthesized the final report",
}


def _initial_state(req: ResearchRequest) -> dict:
    return {
        "query": req.query,
        "max_iterations": req.max_iterations or settings.max_iterations,
    }


def _to_response(query: str, state: dict) -> ResearchResponse:
    return ResearchResponse(
        query=query,
        report=state.get("report", ""),
        sub_questions=state.get("sub_questions", []),
        evidence=state.get("evidence", []),
        conflicts=state.get("conflicts", []),
        citations=state.get("citations", []),
        iterations=state.get("iteration", 0),
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": settings.llm_model}


@app.post("/research", response_model=ResearchResponse)
async def research(req: ResearchRequest) -> ResearchResponse:
    """Run the full pipeline and return the finished report."""
    try:
        final = await get_graph().ainvoke(_initial_state(req))
    except Exception as exc:  # surface a clean error to the client
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return _to_response(req.query, final)


@app.get("/research/stream")
async def research_stream(query: str, max_iterations: int | None = None):
    """Stream progress events, then the final result, over SSE.

    EventSource (GET) friendly: pass ``?query=...``. Emits ``progress`` events
    per node and a terminal ``result`` (or ``error``) event.
    """
    req = ResearchRequest(query=query, max_iterations=max_iterations)

    async def event_generator():
        graph = get_graph()
        last_state: dict = {}
        try:
            # stream_mode="updates" yields {node_name: partial_state} per step.
            async for update in graph.astream(
                _initial_state(req), stream_mode="updates"
            ):
                for node_name, partial in update.items():
                    if partial:
                        last_state.update(partial)
                    yield {
                        "event": "progress",
                        "data": json.dumps(
                            {
                                "node": node_name,
                                "label": _NODE_LABELS.get(node_name, node_name),
                                "iteration": last_state.get("iteration", 0),
                                "evidence_count": len(last_state.get("evidence", [])),
                            }
                        ),
                    }
            yield {
                "event": "result",
                "data": _to_response(req.query, last_state).model_dump_json(),
            }
        except Exception as exc:
            yield {"event": "error", "data": json.dumps({"detail": str(exc)})}

    return EventSourceResponse(event_generator())
