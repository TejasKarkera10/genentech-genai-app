// The typed event protocol shared with the backend (app/agent.py). The UI
// is a pure function of this stream.

export interface TrialBrief {
  nct_id: string;
  title: string;
  area: string;
  phase: string;
  status: string;
  conditions?: string[];
  interventions?: string[];
  sponsor?: string;
  enrollment?: number | null;
  score?: number;
  summary?: string;
  eligibility?: string;
}

export type AgentEvent =
  | { type: "status"; phase: string; label: string }
  | { type: "tool_call"; id: string; name: string; args: Record<string, unknown> }
  | { type: "tool_result"; id: string; name: string; data: unknown }
  | { type: "token"; text: string }
  | {
      type: "approval_request";
      id: string;
      tool: string;
      args: Record<string, unknown>;
      detail: string;
    }
  | { type: "citations"; items: { nct_id: string; title: string }[] }
  | { type: "done" }
  | { type: "error"; message: string };

export interface ToolCall {
  id: string;
  name: string;
  args: Record<string, unknown>;
  result?: unknown;
  status: "running" | "done";
}

export interface ApprovalRequest {
  id: string;
  tool: string;
  args: Record<string, unknown>;
  detail: string;
}

export interface Turn {
  id: string;
  role: "user" | "assistant";
  text: string;
  statusLabel?: string;
  phase?: string;
  toolCalls: ToolCall[];
  citations: { nct_id: string; title: string }[];
  approval?: ApprovalRequest;
  streaming: boolean;
  error?: string;
}
