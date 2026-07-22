// Two interchangeable sources for the agent event stream:
//  - streamFromBackend: real FastAPI SSE (POST + ReadableStream parsing).
//  - replayTranscript:  recorded runs, so the static build demos the full
//                       experience with no backend (GitHub Pages).
// Both push AgentEvents to onEvent; the UI never knows which is running.

import type { AgentEvent } from "../types";
import transcripts from "../demo/transcripts.json";

export interface Approval {
  tool: string;
  args: Record<string, unknown>;
}

const TOKEN_DELAY_MS = 18;
const STEP_DELAY_MS = 260;

export function apiBase(): string {
  return (import.meta.env.VITE_API_BASE as string) ?? "";
}

export async function backendHealthy(): Promise<boolean> {
  const base = apiBase();
  if (!base) return false;
  try {
    const res = await fetch(`${base}/api/health`, { signal: AbortSignal.timeout(2500) });
    return res.ok;
  } catch {
    return false;
  }
}

// ---- real backend: parse SSE from a POST response body -------------------
export async function streamFromBackend(
  message: string,
  approve: Approval | null,
  onEvent: (e: AgentEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${apiBase()}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, approve }),
    signal,
  });
  if (!res.body) throw new Error("No response body");
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    // Normalize CRLF so event framing is separator-agnostic (sse-starlette
    // emits \r\n\r\n between events).
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const line = part.split("\n").find((l) => l.startsWith("data:"));
      if (!line) continue;
      onEvent(JSON.parse(line.slice(5).trim()) as AgentEvent);
    }
  }
}

// ---- demo replay: pick the closest recorded scenario ---------------------
interface Transcript {
  id: string;
  label: string;
  message: string;
  events: AgentEvent[];
  approval?: Approval;
  approvedEvents?: AgentEvent[];
}

const TRANSCRIPTS = transcripts as unknown as Transcript[];

export function demoScenarios(): { id: string; label: string; message: string }[] {
  return TRANSCRIPTS.map((t) => ({ id: t.id, label: t.label, message: t.message }));
}

function pickTranscript(message: string): Transcript {
  const m = message.toLowerCase();
  if (/nct\d{8}/i.test(message) && /(summary|plain|patient)/.test(m)) {
    return TRANSCRIPTS.find((t) => t.id === "gated")!;
  }
  if (/nct\d{8}/i.test(message)) return TRANSCRIPTS.find((t) => t.id === "detail")!;
  if (m.includes("recruit")) return TRANSCRIPTS.find((t) => t.id === "recruiting")!;
  if (/(summary|plain|patient)/.test(m)) return TRANSCRIPTS.find((t) => t.id === "gated")!;
  return TRANSCRIPTS.find((t) => t.id === "search")!;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function emit(events: AgentEvent[], onEvent: (e: AgentEvent) => void) {
  for (const ev of events) {
    onEvent(ev);
    if (ev.type === "token") await sleep(TOKEN_DELAY_MS);
    else if (ev.type === "tool_call" || ev.type === "status") await sleep(STEP_DELAY_MS);
  }
}

export async function replayTranscript(
  message: string,
  approve: Approval | null,
  onEvent: (e: AgentEvent) => void,
): Promise<void> {
  if (approve) {
    const t =
      TRANSCRIPTS.find((x) => x.approval?.args.nct_id === approve.args.nct_id) ??
      TRANSCRIPTS.find((x) => x.id === "gated")!;
    await emit(t.approvedEvents ?? [], onEvent);
    return;
  }
  await emit(pickTranscript(message).events, onEvent);
}
