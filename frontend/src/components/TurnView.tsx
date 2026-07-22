import type { Turn } from "../types";
import { ToolCallCard } from "./ToolCallCard";
import { ApprovalPrompt } from "./ApprovalPrompt";

// Renders one conversation turn: user bubble, or an assistant turn with its
// live status, tool calls, streaming answer, approval prompt, and citations.
export function TurnView({
  turn,
  busy,
  onSelect,
  onApprove,
  onReject,
}: {
  turn: Turn;
  busy: boolean;
  onSelect: (nct: string) => void;
  onApprove: () => void;
  onReject: () => void;
}) {
  if (turn.role === "user") {
    return (
      <div className="turn user">
        <div className="avatar" aria-hidden>You</div>
        <div className="body">
          <div className="name">You</div>
          <div className="bubble">
            <div className="answer">{turn.text}</div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="turn assistant">
      <div className="avatar" aria-hidden>AI</div>
      <div className="body">
        <div className="name">Trials Assistant</div>

        {turn.statusLabel && (
          <div className="status-row">
            <span className="spinner" aria-hidden />
            <span>{turn.statusLabel}…</span>
          </div>
        )}

        {turn.toolCalls.map((c) => (
          <ToolCallCard key={c.id} call={c} onSelect={onSelect} />
        ))}

        {turn.approval && (
          <ApprovalPrompt
            approval={turn.approval}
            disabled={busy}
            onApprove={onApprove}
            onReject={onReject}
          />
        )}

        {(turn.text || (!turn.statusLabel && !turn.approval)) && (
          <div className="bubble">
            <div className="answer">
              {turn.text}
              {turn.streaming && turn.text && <span className="cursor" aria-hidden />}
            </div>
            {turn.citations.length > 0 && (
              <div className="citations">
                {turn.citations.map((c) => (
                  <a
                    key={c.nct_id}
                    className="cite"
                    href={`https://clinicaltrials.gov/study/${c.nct_id}`}
                    target="_blank"
                    rel="noreferrer"
                    title={c.title}
                  >
                    {c.nct_id}
                  </a>
                ))}
              </div>
            )}
          </div>
        )}

        {turn.error && <div className="error-box">Error: {turn.error}</div>}
      </div>
    </div>
  );
}
