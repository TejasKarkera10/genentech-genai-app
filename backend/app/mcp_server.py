"""MCP server exposing the clinical-trials tools over the Model Context Protocol.

Wraps the same retrieval logic used by the LangGraph agent (app.rag,
app.tools) so any MCP-compatible client (Claude Desktop, an MCP inspector,
another agent framework) can call search_trials / get_trial /
draft_patient_summary directly, without going through this app's own
FastAPI/LangChain agent loop.

Run with: mcp dev app/mcp_server.py   (or `python -m app.mcp_server` for stdio)
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.rag import get_retriever
from app.tools import GATED_TOOLS, _trial_brief

mcp = FastMCP("clinical-trials-assistant")


@mcp.tool()
def search_trials(query: str, status: str | None = None) -> list[dict]:
    """Search clinical trials by condition, intervention, or free text.

    Optionally filter by recruitment status (e.g. 'RECRUITING'). Returns up
    to five ranked trials as structured records.
    """
    hits = get_retriever().search(query, k=5, status=status)
    return [_trial_brief(t) for t in hits]


@mcp.tool()
def get_trial(nct_id: str) -> dict:
    """Look up a single clinical trial's full details by its NCT id."""
    t = get_retriever().get(nct_id)
    if not t:
        return {"error": f"No trial found with id {nct_id}"}
    return {
        **_trial_brief(t),
        "summary": t.get("summary", ""),
        "eligibility": t.get("eligibility", ""),
        "min_age": t.get("min_age", ""),
        "sex": t.get("sex", ""),
    }


@mcp.tool()
def draft_patient_summary(nct_id: str) -> dict:
    """Draft a plain-language, patient-facing summary of a trial.

    GATED in the app's own agent (requires human approval there); exposed
    here as a plain MCP tool since MCP host apps enforce their own
    approval/consent flow around tool calls.
    """
    assert "draft_patient_summary" in GATED_TOOLS
    t = get_retriever().get(nct_id)
    if not t:
        return {"error": f"No trial found with id {nct_id}"}
    return {
        "nct_id": nct_id,
        "title": t["title"],
        "summary": t.get("summary", ""),
        "eligibility": t.get("eligibility", ""),
    }


if __name__ == "__main__":
    mcp.run()
