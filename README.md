# Clinical Trials GenAI Assistant

A front-end-led, full-stack **agentic GenAI application**: a streaming
conversational assistant that plans, calls tools, and returns grounded
answers over real clinical-trial data, with tool-call visualization,
generative UI, and human-in-the-loop approval for higher-stakes actions.

It is the experience layer where reasoning agents, streaming responses, and
generative interfaces meet real users, backed by a LangChain/LangGraph agent.

| Streaming + generative UI | Human-in-the-loop approval | Grounded result |
|---|---|---|
| ![Search](docs/search.png) | ![Approval](docs/approval.png) | ![Summary](docs/approved.png) |

## What it demonstrates

- **AI-native front-end (React + TypeScript).** A real component and design
  system, not throwaway prototype code: streaming answer with a live cursor,
  tool-call cards, generative trial cards, an approval control, accessible
  and theme-aware (light/dark).
- **Real-time streaming interaction.** The agent's work streams token by
  token over Server-Sent Events, with live status ("planning", "calling
  tool", "composing") so long-running steps feel responsive.
- **The UI as an agent surface.** Tool calls and their structured results are
  first-class UI: `search_trials` output renders as interactive trial cards
  (generative UI), and clicking one continues the conversation.
- **Human-in-the-loop by design.** A gated tool (`draft_patient_summary`, a
  higher-stakes patient-facing output) pauses the run and requires explicit
  approval before anything streams - the trust and control pattern a
  regulated setting needs.
- **Agentic backend (LangChain + LangGraph).** A plan -> act -> respond agent
  with LangChain tools over a TF-IDF retriever, exposed two ways: a streaming
  SSE orchestrator for the live UI and a compiled LangGraph `StateGraph` for
  structured runs and tests.
- **Grounded in real data.** 316 real trials pulled from the ClinicalTrials.gov
  v2 API across oncology, immunology, neuroscience, and ophthalmology.
  Answers cite NCT ids that link out.
- **MCP server for the same tools.** `search_trials`, `get_trial`, and
  `draft_patient_summary` are also exposed over the Model Context Protocol
  (`app/mcp_server.py`, via the official `mcp` SDK's `FastMCP`), so any
  MCP-compatible client (Claude Desktop, an MCP inspector, another agent
  framework) can call them directly - independent of this app's own
  FastAPI/LangChain agent loop.

## Architecture

```
React + TypeScript (Vite)                     FastAPI + LangChain/LangGraph
┌──────────────────────────┐   SSE events    ┌──────────────────────────────┐
│ useAgentStream ─ reducer  │◀───────────────│ /api/chat/stream              │
│ TurnView                  │  status /       │   stream_agent (orchestrator) │
│  ├─ ToolCallCard          │  tool_call /    │     plan → act → respond      │
│  │   └─ TrialCard (gen UI)│  tool_result /  │   tools: search_trials,       │
│  ├─ ApprovalPrompt (HITL) │  token /        │          get_trial,           │
│  └─ streamed answer       │  approval /     │          draft_patient_summary│
│                           │  citations      │   RAG over ClinicalTrials.gov │
└──────────────────────────┘                 │   LangGraph StateGraph (/run) │
   two event sources:                         └──────────────────────────────┘
   live SSE  ·  recorded transcripts (offline/static demo)
```

The front-end consumes one typed event protocol; a live FastAPI backend and
recorded transcripts both implement it, so the static build (GitHub Pages)
demonstrates the full experience with no backend, and pointing it at the
running backend gives the live agent - no UI change.

## Run it

```bash
make setup                                   # backend venv + frontend deps

# Terminal 1 - live agent backend (FastAPI + LangChain)
make backend                                 # http://localhost:8000

# Terminal 2 - front-end pointed at the backend
cd frontend && VITE_API_BASE=http://localhost:8000 VITE_BASE=/ npm run dev

make test                                    # 15 backend + 5 front-end tests

# Inspect/run the MCP server directly (needs `mcp[cli]`, see requirements.txt)
cd backend && mcp dev app/mcp_server.py       # opens the MCP Inspector UI
```

Without a backend, the front-end runs in **demo mode**, replaying recorded
agent runs. Set `ANTHROPIC_API_KEY` before starting the backend to have
Claude compose answers via `langchain-anthropic`; otherwise a deterministic,
fully-grounded composer runs, so nothing requires a key.

## Design decisions

- **The UI is a pure function of an event stream.** A small reducer folds
  typed events into turn state, unit-tested independently of React. This is
  what makes live SSE and recorded replay interchangeable.
- **Gating lives in the agent, visualized in the UI.** The backend marks
  `draft_patient_summary` as gated and emits an `approval_request` instead of
  running it; the front-end renders the control and sends the approved
  continuation. Neither side hardcodes the other's behavior.
- **One agent, two entry points.** The streaming orchestrator and the
  LangGraph `StateGraph` share one planner, tool set, and composer - a single
  source of truth for agent behavior.

## Honest scope

- Retrieval is TF-IDF for a dependency-light, offline demo; the retriever
  interface is drop-in replaceable with an embedding vector store.
- The key-free composer is templated and strictly grounded in retrieved
  data (no hallucinated content); the live-LLM path swaps in Claude behind
  the same interface.
- Patient-summary text is illustrative, not medical advice, and the UI says
  so - the point is the human-in-the-loop pattern, not clinical content.

## Project layout

```
backend/
  app/
    fetch_data.py     ClinicalTrials.gov v2 corpus (cached to data/trials.json)
    rag.py            TF-IDF retriever
    tools.py          LangChain tools (search / get / gated draft)
    planner.py        rule-based plan + grounded composer (Claude optional)
    agent.py          streaming SSE orchestrator (typed event protocol)
    graph.py          LangGraph StateGraph (plan → act → respond)
    main.py           FastAPI app (SSE + structured endpoints)
    mcp_server.py     MCP server exposing the same tools (FastMCP)
    record_demo.py    records transcripts for the offline front-end
  tests/              15 tests: retrieval, planner, tools, graph, streaming, MCP
frontend/
  src/
    types.ts          the shared event protocol
    lib/agentClient   live SSE parser + transcript replay
    lib/reducer       pure event -> state fold (tested)
    hooks/useAgentStream
    components/        TurnView, ToolCallCard, TrialCard, ApprovalPrompt
```
