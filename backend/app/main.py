"""FastAPI backend: SSE streaming chat, plus structured helper endpoints.

The front-end consumes /api/chat/stream as Server-Sent Events. Each event is
one JSON object from the agent's typed stream (status, tool_call,
tool_result, token, approval_request, citations, done, error).
"""

from __future__ import annotations

import json

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from app.agent import stream_agent
from app.graph import run as graph_run
from app.rag import get_retriever

app = FastAPI(title="Clinical Trials GenAI Assistant")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


class Approval(BaseModel):
    tool: str
    args: dict


class ChatRequest(BaseModel):
    message: str
    approve: Approval | None = None


@app.get("/api/health")
def health():
    return {"status": "ok", "trials": len(get_retriever().trials)}


@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    approve = req.approve.model_dump() if req.approve else None

    async def event_source():
        async for event in stream_agent(req.message, approve=approve):
            yield {"data": json.dumps(event)}

    return EventSourceResponse(event_source())


@app.post("/api/agent/run")
def agent_run(req: ChatRequest):
    """Non-streaming structured run via the LangGraph graph."""
    state = graph_run(req.message)
    return {"intent": state.get("intent"), "answer": state.get("answer"),
            "tool_calls": state.get("tool_calls"),
            "pending_approval": state.get("pending_approval")}


@app.get("/api/trials/{nct_id}")
def trial(nct_id: str):
    t = get_retriever().get(nct_id)
    return t or {"error": "not found"}
