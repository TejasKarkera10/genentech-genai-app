import type { TrialBrief } from "../types";

// Generative UI: structured tool output rendered as a rich, interactive
// card instead of raw text. Clicking asks the agent to go deeper.
export function TrialCard({
  trial,
  onSelect,
}: {
  trial: TrialBrief;
  onSelect: (nct: string) => void;
}) {
  const status = trial.status ?? "";
  const recruiting = status === "RECRUITING";
  return (
    <div
      className="trial"
      role="button"
      tabIndex={0}
      onClick={() => onSelect(trial.nct_id)}
      onKeyDown={(e) => (e.key === "Enter" ? onSelect(trial.nct_id) : null)}
    >
      <div className="trial-top">
        <span className="nct">{trial.nct_id}</span>
        {trial.phase && trial.phase !== "N/A" && (
          <span className="chip phase">{trial.phase.replace("PHASE", "Phase ")}</span>
        )}
        {status && (
          <span className={`chip ${recruiting ? "recruiting" : ""}`}>
            {status.toLowerCase().replace(/_/g, " ")}
          </span>
        )}
        {typeof trial.score === "number" && (
          <span className="chip" title="retrieval relevance">
            {Math.round(trial.score * 100)}% match
          </span>
        )}
      </div>
      <div className="trial-title">{trial.title}</div>
      <div className="trial-meta">
        {trial.sponsor}
        {trial.enrollment ? ` · ${trial.enrollment.toLocaleString()} enrolled` : ""}
        {trial.interventions?.length ? ` · ${trial.interventions.slice(0, 2).join(", ")}` : ""}
      </div>
    </div>
  );
}
