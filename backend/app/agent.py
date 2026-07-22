"""Streaming agent orchestrator.

Drives the plan -> act -> respond loop and yields a typed event stream that
the front-end renders live: status changes, tool calls and their results,
token-by-token answer text, human-in-the-loop approval requests, and
citations. Read-only tools run automatically; a gated tool pauses the run
and asks the UI for approval.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import AsyncGenerator

from app.planner import compose_answer, plan
from app.tools import TOOLS_BY_NAME

TOKEN_DELAY_S = 0.02  # pacing so streaming is visible in the UI


def _eid() -> str:
    return uuid.uuid4().hex[:8]


async def _stream_text(text: str) -> AsyncGenerator[dict, None]:
    for word in text.split(" "):
        yield {"type": "token", "text": word + " "}
        await asyncio.sleep(TOKEN_DELAY_S)


def _citations(results: list) -> list[dict]:
    items, seen = [], set()
    for r in results:
        rows = r if isinstance(r, list) else [r]
        for row in rows:
            if isinstance(row, dict) and row.get("nct_id") and row["nct_id"] not in seen:
                seen.add(row["nct_id"])
                items.append({"nct_id": row["nct_id"], "title": row.get("title", "")})
    return items


async def stream_agent(
    message: str, approve: dict | None = None
) -> AsyncGenerator[dict, None]:
    """Yield the agent's event stream for one turn."""
    try:
        # --- continuation: a previously gated tool was approved -----------
        if approve:
            name, args = approve["tool"], approve["args"]
            call_id = _eid()
            yield {"type": "status", "phase": "generating",
                   "label": f"Approved - running {name}"}
            yield {"type": "tool_call", "id": call_id, "name": name, "args": args}
            result = TOOLS_BY_NAME[name].invoke(args)
            yield {"type": "tool_result", "id": call_id, "name": name, "data": result}
            answer = compose_answer("patient_summary", message, [result])
            async for ev in _stream_text(answer):
                yield ev
            yield {"type": "citations", "items": _citations([result])}
            yield {"type": "done"}
            return

        # --- fresh turn ---------------------------------------------------
        yield {"type": "status", "phase": "planning", "label": "Planning"}
        await asyncio.sleep(0.15)
        p = plan(message)

        results = []
        gated_step = None
        for step in p.steps:
            if step.gated:
                gated_step = step
                continue
            call_id = _eid()
            yield {"type": "status", "phase": "retrieving",
                   "label": f"Calling {step.tool}"}
            yield {"type": "tool_call", "id": call_id, "name": step.tool,
                   "args": step.args}
            await asyncio.sleep(0.1)
            result = TOOLS_BY_NAME[step.tool].invoke(step.args)
            results.append(result)
            yield {"type": "tool_result", "id": call_id, "name": step.tool,
                   "data": result}

        # Gated tool -> resolve its target and ask the human to approve.
        if gated_step is not None:
            nct = gated_step.args.get("nct_id")
            if not nct and results:
                first = results[0]
                rows = first if isinstance(first, list) else [first]
                nct = rows[0].get("nct_id") if rows else None
            yield {
                "type": "approval_request",
                "id": _eid(),
                "tool": gated_step.tool,
                "args": {"nct_id": nct},
                "detail": ("Drafting a patient-facing summary is a higher-stakes "
                           "action and needs your approval before it runs."),
            }
            yield {"type": "done"}
            return

        yield {"type": "status", "phase": "generating", "label": "Composing answer"}
        answer = compose_answer(p.intent, message, results)
        async for ev in _stream_text(answer):
            yield ev
        yield {"type": "citations", "items": _citations(results)}
        yield {"type": "done"}

    except Exception as exc:  # surface errors to the UI rather than hanging
        yield {"type": "error", "message": str(exc)}
        yield {"type": "done"}
