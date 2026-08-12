# Inquiry — Autonomous Research Agent

An agent that takes a complex question, **decomposes** it into researchable
sub-questions, **gathers evidence** from the live web, **validates** claims by
cross-source corroboration, **flags conflicting evidence**, and writes a
**comprehensive, inline-cited report**.

Stack: **LangGraph** (orchestration) · **Groq** (free LLM, or any
OpenAI-compatible provider) · **Tavily** (search) · **Qdrant** + **fastembed**
(vector store) · **FastAPI** (API, with SSE streaming) · **React/Vite** (UI).

> Runs for **$0**: Groq's free tier for the LLM, Tavily's free tier for search,
> everything else local. See setup below.

---

## How it works

The agent is a LangGraph state machine with a self-correcting research loop:

```
        ┌──────────┐   ┌──────────┐   ┌──────────┐
 query ─▶ decompose ─▶  research  ─▶  validate  ─┐
        └──────────┘   └────▲─────┘   └────┬─────┘
                            │  gaps found  │  sufficient
                            └──────────────┘     ▼
                                            ┌──────────┐   ┌────────────┐
                                            │ conflicts │─▶│ synthesize │─▶ report
                                            └──────────┘   └────────────┘
```

| Node | Responsibility |
|------|----------------|
| **decompose** | LLM splits the query into 3–6 focused, non-overlapping sub-questions. |
| **research** | For each open sub-question: Tavily search → persist passages to Qdrant → LLM extracts atomic, source-attributed claims. Each source gets a transparent credibility prior. |
| **validate** | Cluster semantically-equivalent claims (embeddings). A cluster backed by ≥ `MIN_CORROBORATION` **independent domains** is *corroborated*; else *single-source*. Confidence = corroboration breadth blended with source credibility. Then a **gap analysis** decides whether to loop back for another research pass (bounded by `MAX_ITERATIONS`). |
| **conflicts** | Cluster claims by topic (looser threshold) and ask the LLM to find genuine contradictions. Records each side with its sources; marks the underlying evidence *disputed*. |
| **synthesize** | Assigns a stable citation marker per unique source, then writes a structured Markdown report with inline `[n]` citations, a dedicated *Conflicting evidence* section, and a *Confidence & limitations* section. |

### Design choices worth knowing

- **Corroboration counts domains, not claims.** Five quotes of the same press
  release aren't five confirmations — independence is measured across domains.
- **Credibility is a transparent prior**, not a verdict (`utils/credibility.py`).
  It's a rule-based blend of a curated domain list and TLD class, deliberately
  auditable. Corroboration does the heavy lifting.
- **Conflicts are surfaced, not silently resolved.** The report presents both
  sides neutrally unless the evidence clearly favors one.
- **The loop is bounded.** Gap analysis can request more research, but never
  beyond `MAX_ITERATIONS`, so runs terminate.

---

## Quick start (Docker)

Spins up Qdrant + the API. The frontend runs with npm.

```bash
cd backend
cp .env.example .env          # add LLM_API_KEY (Groq) and TAVILY_API_KEY
cd ..
docker compose up --build     # Qdrant :6333, API :8000
```

Then the UI:

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173
```

## Quick start (manual)

```bash
# 1. Backend  (Qdrant runs embedded — no Docker needed)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # add your Groq + Tavily keys
uvicorn app.main:app --port 8000

# 2. Frontend
cd frontend && npm install && npm run dev
```

You need a free **Groq API key** (console.groq.com) and a free **Tavily API
key** (tavily.com). No credit card required for either. To use a different
provider, just change `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL` in `.env` —
the LLM layer is OpenAI-compatible (Ollama, Gemini, OpenAI all work).

---

## API

**`POST /research`** — run to completion, return the full result.

```bash
curl -s localhost:8000/research \
  -H 'content-type: application/json' \
  -d '{"query":"Is nuclear power cost-competitive with solar in 2025?"}' | jq
```

Response: `{ query, report, sub_questions[], evidence[], conflicts[], citations[], iterations }`.

**`GET /research/stream?query=...`** — Server-Sent Events. Emits a `progress`
event as each node finishes and a terminal `result` (or `error`) event. This is
what the UI consumes.

**`GET /health`** — liveness + active model.

---

## Configuration (`backend/.env`)

| Var | Default | Meaning |
|-----|---------|---------|
| `LLM_BASE_URL` | Groq | OpenAI-compatible endpoint (Groq / Ollama / etc.). |
| `LLM_MODEL` | `llama-3.3-70b-versatile` | Any model your provider serves. |
| `SEARCH_RESULTS_PER_QUERY` | `3` | Sources fetched per sub-question. |
| `MAX_ITERATIONS` | `1` | Cap on research↔validate loops. |
| `MIN_CORROBORATION` | `2` | Independent domains needed to mark *corroborated*. |
| `SIMILARITY_THRESHOLD` | `0.78` | Cosine threshold for "same claim" clustering. |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | fastembed model (384-dim). |

---

## Project layout

```
backend/app/
  main.py                 # FastAPI: /research, /research/stream (SSE)
  config.py               # env-driven settings
  models.py               # SubQuestion, Evidence, Conflict, Citation, ...
  graph/
    builder.py            # LangGraph wiring + research loop
    state.py              # shared ResearchState
    nodes/                # decompose, research, validate, conflicts, synthesize
  services/
    llm.py                # OpenAI-compatible LLM wrapper (Groq/Ollama/…)
    search.py             # Tavily
    embeddings.py         # fastembed + cosine/clustering
    vectorstore.py        # Qdrant
  utils/credibility.py    # transparent source-trust priors
frontend/src/
  App.jsx                 # orchestration + SSE
  components/             # TraceRail, Report, EvidencePanel, ConflictPanel
```

---

## Extending it

- **More sources:** add a service alongside `search.py` (e.g. arXiv, PubMed,
  internal docs) and merge results in the `research` node.
- **Swap the LLM/embeddings:** both are isolated in `services/`. The LLM is
  OpenAI-compatible — point `LLM_BASE_URL` at any provider.
- **Stronger validation:** replace the corroboration heuristic in
  `validate.py` with an NLI entailment model for claim-level support/refute.
- **Persistence & resumability:** LangGraph supports checkpointers — attach one
  in `builder.py` to make long investigations resumable.

## Limitations

- Claim extraction and conflict detection rely on the LLM; both can miss or
  over-call. Treat verification labels as signal, not proof.
- Credibility priors are heuristic and English/Western-source biased — tune the
  lists in `utils/credibility.py` for your domain.
- Recency/paywalls depend on what Tavily returns; some sources yield only
  snippets, which weakens extraction.
