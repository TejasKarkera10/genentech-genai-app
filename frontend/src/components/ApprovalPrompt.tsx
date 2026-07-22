import type { ApprovalRequest } from "../types";

// Human-in-the-loop control: a gated tool cannot run until the user
// approves it. Nothing streams until a choice is made.
export function ApprovalPrompt({
  approval,
  disabled,
  onApprove,
  onReject,
}: {
  approval: ApprovalRequest;
  disabled: boolean;
  onApprove: () => void;
  onReject: () => void;
}) {
  return (
    <div className="approval" role="alertdialog" aria-label="Action needs approval">
      <div className="approval-title">
        <span aria-hidden>&#9888;</span> Approval required
      </div>
      <div className="approval-detail">
        {approval.detail}
        <br />
        Action: <strong>{approval.tool}</strong>
        {approval.args.nct_id ? ` on ${String(approval.args.nct_id)}` : ""}
      </div>
      <div className="approval-actions">
        <button className="btn primary" onClick={onApprove} disabled={disabled}>
          Approve &amp; run
        </button>
        <button className="btn ghost" onClick={onReject} disabled={disabled}>
          Decline
        </button>
      </div>
    </div>
  );
}
