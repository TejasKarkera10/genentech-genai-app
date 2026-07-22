import asyncio

import pytest

from app.agent import stream_agent
from app.graph import run as graph_run
from app.planner import plan
from app.rag import get_retriever
from app.tools import TOOLS_BY_NAME


# ------------------------------------------------------------- retrieval
def test_corpus_loaded():
    r = get_retriever()
    assert len(r.trials) > 50
    assert all("nct_id" in t for t in r.trials)


def test_search_is_relevant():
    hits = get_retriever().search("breast cancer immunotherapy", k=5)
    assert hits
    blob = " ".join(
        (h["title"] + " " + h["area"] + " ".join(h.get("conditions", []))).lower()
        for h in hits
    )
    assert "cancer" in blob or "breast" in blob


# --------------------------------------------------------------- planner
def test_plan_routes_nct_to_detail():
    p = plan("Tell me about NCT03606967")
    assert p.intent == "trial_detail"
    assert p.steps[0].tool == "get_trial"


def test_plan_gates_patient_summary():
    p = plan("Give me a plain language patient summary for NCT03606967")
    assert p.intent == "patient_summary"
    assert any(s.gated and s.tool == "draft_patient_summary" for s in p.steps)


def test_plan_defaults_to_search():
    p = plan("recruiting multiple sclerosis trials")
    assert p.intent == "search"
    assert p.steps[0].tool == "search_trials"
    assert p.steps[0].args.get("status") == "RECRUITING"


# ----------------------------------------------------------------- tools
def test_search_tool_returns_structured_records():
    out = TOOLS_BY_NAME["search_trials"].invoke({"query": "lung cancer"})
    assert isinstance(out, list) and out
    assert {"nct_id", "title", "phase"} <= set(out[0])


# ----------------------------------------------------------------- graph
def test_langgraph_run_search():
    state = graph_run("Alzheimer disease trials")
    assert state["intent"] == "search"
    assert state["answer"]
    assert state["results"]


def test_langgraph_gated_run_pauses():
    state = graph_run("patient summary for NCT03606967")
    assert state["pending_approval"] is not None
    assert "approval" in state["answer"].lower()


# ------------------------------------------------------------- streaming
def _collect(gen):
    async def run():
        return [e async for e in gen]
    return asyncio.run(run())


def test_stream_emits_expected_event_types():
    events = _collect(stream_agent("breast cancer trials"))
    types = [e["type"] for e in events]
    assert types[0] == "status"
    assert "tool_call" in types and "tool_result" in types
    assert "token" in types
    assert types[-1] == "done"


def test_stream_gated_requests_approval_then_stops():
    events = _collect(stream_agent("plain language patient summary for NCT03606967"))
    types = [e["type"] for e in events]
    assert "approval_request" in types
    # No answer tokens should stream before approval.
    approval_idx = types.index("approval_request")
    assert "token" not in types[:approval_idx]


def test_stream_approval_continuation_generates_summary():
    events = _collect(stream_agent(
        "approved",
        approve={"tool": "draft_patient_summary", "args": {"nct_id": "NCT03606967"}},
    ))
    types = [e["type"] for e in events]
    assert "tool_result" in types and "token" in types
    text = "".join(e["text"] for e in events if e["type"] == "token")
    assert "not medical advice" in text.lower()
