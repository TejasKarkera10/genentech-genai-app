import { describe, expect, it } from "vitest";
import { applyEvent, newAssistantTurn } from "./reducer";
import type { AgentEvent } from "../types";

const fold = (events: AgentEvent[]) =>
  events.reduce((t, e) => applyEvent(t, e), newAssistantTurn("t1"));

describe("reducer", () => {
  it("accumulates streamed tokens into the answer", () => {
    const t = fold([
      { type: "token", text: "hello " },
      { type: "token", text: "world" },
    ]);
    expect(t.text).toBe("hello world");
  });

  it("marks a tool call done when its result arrives", () => {
    const t = fold([
      { type: "tool_call", id: "a", name: "search_trials", args: { query: "x" } },
      { type: "tool_result", id: "a", name: "search_trials", data: [] },
    ]);
    expect(t.toolCalls[0].status).toBe("done");
  });

  it("captures an approval request and holds back the answer", () => {
    const t = fold([
      { type: "approval_request", id: "z", tool: "draft_patient_summary", args: { nct_id: "NCT1" }, detail: "gated" },
    ]);
    expect(t.approval?.tool).toBe("draft_patient_summary");
    expect(t.text).toBe("");
  });

  it("ends streaming and clears status on done", () => {
    const t = fold([
      { type: "status", phase: "planning", label: "Planning" },
      { type: "done" },
    ]);
    expect(t.streaming).toBe(false);
    expect(t.statusLabel).toBeUndefined();
  });

  it("records citations", () => {
    const t = fold([
      { type: "citations", items: [{ nct_id: "NCT1", title: "T" }] },
    ]);
    expect(t.citations).toHaveLength(1);
  });
});
