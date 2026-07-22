import type { ToolCall, TrialBrief } from "../types";
import { TrialCard } from "./TrialCard";

const LABELS: Record<string, string> = {
  search_trials: "Search clinical trials",
  get_trial: "Look up trial",
  draft_patient_summary: "Draft patient summary",
};

// Tool-call visualization: shows the agent's action, its arguments, and -
// for trial results - renders the structured output as generative UI.
export function ToolCallCard({
  call,
  onSelect,
}: {
  call: ToolCall;
  onSelect: (nct: string) => void;
}) {
  // Only the retrieval tools return trial records to render as cards; the
  // patient-summary draft streams as answer text instead.
  const trials =
    call.name === "search_trials" || call.name === "get_trial"
      ? asTrials(call.result)
      : [];
  return (
    <div className="tool">
      <div className="tool-head">
        <span className="tool-icon" aria-hidden>
          {call.name === "search_trials" ? "⌕" : call.name === "get_trial" ? "ℹ" : "✎"}
        </span>
        <span className="tool-name">{LABELS[call.name] ?? call.name}</span>
        <span className="tool-args">{argSummary(call.args)}</span>
        <span className={`tool-badge ${call.status}`}>
          {call.status === "running" ? "running" : "done"}
        </span>
      </div>
      {trials.length > 0 && (
        <div className="trials">
          {trials.map((t) => (
            <TrialCard key={t.nct_id} trial={t} onSelect={onSelect} />
          ))}
        </div>
      )}
    </div>
  );
}

function argSummary(args: Record<string, unknown>): string {
  return Object.entries(args)
    .filter(([, v]) => v !== null && v !== undefined && v !== "")
    .map(([k, v]) => `${k}: ${String(v)}`)
    .join("  ");
}

function asTrials(result: unknown): TrialBrief[] {
  if (Array.isArray(result)) return result as TrialBrief[];
  if (result && typeof result === "object" && "nct_id" in result) {
    return [result as TrialBrief];
  }
  return [];
}
