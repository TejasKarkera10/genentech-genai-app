import { useEffect, useRef, useState } from "react";
import { useAgentStream } from "./hooks/useAgentStream";
import { TurnView } from "./components/TurnView";
import { demoScenarios } from "./lib/agentClient";
import type { Turn } from "./types";

export default function App() {
  const { turns, busy, live, send, approve } = useAgentStream();
  const [draft, setDraft] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns]);

  const submit = (text: string) => {
    const t = text.trim();
    if (!t || busy) return;
    setDraft("");
    void send(t);
  };

  const lastAssistant = [...turns].reverse().find((t) => t.role === "assistant");
  const pendingApproval = lastAssistant?.approval && !busy ? lastAssistant : undefined;

  const onApprove = () => {
    const turn = pendingApproval as Turn | undefined;
    if (turn?.approval) {
      void approve({ tool: turn.approval.tool, args: turn.approval.args });
    }
  };

  return (
    <div className="app">
      <header className="header">
        <div className="logo" aria-hidden>◇</div>
        <div>
          <h1>Clinical Trials GenAI Assistant</h1>
          <p>Agentic, streaming, human-in-the-loop · grounded in ClinicalTrials.gov</p>
        </div>
        <span className="mode-pill" title={live ? "Connected to the live agent backend" : "Replaying recorded agent runs"}>
          <span className={`dot ${live ? "live" : "demo"}`} />
          {live ? "Live agent" : "Demo mode"}
        </span>
      </header>

      <div className="conversation" ref={scrollRef}>
        {turns.length === 0 ? (
          <div className="empty">
            <h2>Ask about clinical trials</h2>
            <p>
              This assistant plans, calls tools, and streams grounded answers over
              316 real trials in oncology, immunology, neuroscience, and
              ophthalmology. Watch the tool calls, structured results, and
              human-in-the-loop approval as it works.
            </p>
          </div>
        ) : (
          turns.map((t) => (
            <TurnView
              key={t.id}
              turn={t}
              busy={busy}
              onSelect={(nct) => submit(`Tell me about ${nct}`)}
              onApprove={onApprove}
              onReject={() => submit("Declined the summary. Show the trial details instead.")}
            />
          ))
        )}
      </div>

      <div className="composer">
        <div className="suggestions">
          {demoScenarios().map((s) => (
            <button key={s.id} className="suggestion" onClick={() => submit(s.message)} disabled={busy}>
              {s.label}
            </button>
          ))}
        </div>
        <div className="input-row">
          <textarea
            aria-label="Message"
            placeholder="Ask about a condition, a trial (NCT id), or request a patient summary…"
            rows={1}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit(draft);
              }
            }}
          />
          <button className="send" onClick={() => submit(draft)} disabled={busy || !draft.trim()} aria-label="Send">
            ↑
          </button>
        </div>
      </div>
    </div>
  );
}
