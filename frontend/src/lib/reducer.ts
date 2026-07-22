// Pure reducer that folds the agent event stream into the current
// assistant turn. Kept separate from React so it is unit-testable.

import type { AgentEvent, ToolCall, Turn } from "../types";

export function applyEvent(turn: Turn, ev: AgentEvent): Turn {
  switch (ev.type) {
    case "status":
      return { ...turn, phase: ev.phase, statusLabel: ev.label };
    case "tool_call": {
      const call: ToolCall = { id: ev.id, name: ev.name, args: ev.args, status: "running" };
      return { ...turn, toolCalls: [...turn.toolCalls, call] };
    }
    case "tool_result":
      return {
        ...turn,
        toolCalls: turn.toolCalls.map((c) =>
          c.id === ev.id ? { ...c, result: ev.data, status: "done" } : c,
        ),
      };
    case "token":
      return { ...turn, text: turn.text + ev.text };
    case "approval_request":
      return {
        ...turn,
        statusLabel: undefined,
        phase: undefined,
        approval: { id: ev.id, tool: ev.tool, args: ev.args, detail: ev.detail },
      };
    case "citations":
      return { ...turn, citations: ev.items };
    case "error":
      return { ...turn, error: ev.message };
    case "done":
      return { ...turn, streaming: false, phase: undefined, statusLabel: undefined };
    default:
      return turn;
  }
}

export function newAssistantTurn(id: string): Turn {
  return { id, role: "assistant", text: "", toolCalls: [], citations: [], streaming: true };
}
