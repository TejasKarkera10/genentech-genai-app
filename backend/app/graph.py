"""LangGraph StateGraph of the agent's plan -> act -> respond flow.

The streaming orchestrator (agent.py) powers the live UI; this graph exposes
the same primitives as a compiled LangGraph for structured, non-streaming
runs (the /api/agent/run endpoint) and is what the graph tests exercise.
Both share one planner, one tool set, and one composer, so there is a single
source of truth for agent behavior.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.planner import compose_answer, plan
from app.tools import TOOLS_BY_NAME


class AgentState(TypedDict, total=False):
    message: str
    intent: str
    tool_calls: list[dict]
    results: list
    pending_approval: dict | None
    answer: str


def _plan_node(state: AgentState) -> AgentState:
    p = plan(state["message"])
    return {"intent": p.intent,
            "tool_calls": [{"tool": s.tool, "args": s.args, "gated": s.gated}
                           for s in p.steps]}


def _act_node(state: AgentState) -> AgentState:
    results, pending = [], None
    for call in state["tool_calls"]:
        if call["gated"]:
            pending = call
            continue
        results.append(TOOLS_BY_NAME[call["tool"]].invoke(call["args"]))
    return {"results": results, "pending_approval": pending}


def _respond_node(state: AgentState) -> AgentState:
    if state.get("pending_approval"):
        return {"answer": "[awaiting human approval for a gated action]"}
    return {"answer": compose_answer(state["intent"], state["message"],
                                     state.get("results", []))}


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("plan", _plan_node)
    g.add_node("act", _act_node)
    g.add_node("respond", _respond_node)
    g.set_entry_point("plan")
    g.add_edge("plan", "act")
    g.add_edge("act", "respond")
    g.add_edge("respond", END)
    return g.compile()


_graph = None


def run(message: str) -> AgentState:
    """Run the compiled graph once and return the final state."""
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph.invoke({"message": message})
