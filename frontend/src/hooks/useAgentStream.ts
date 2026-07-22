import { useCallback, useEffect, useState } from "react";
import type { AgentEvent, Turn } from "../types";
import { applyEvent, newAssistantTurn } from "../lib/reducer";
import {
  backendHealthy,
  replayTranscript,
  streamFromBackend,
  type Approval,
} from "../lib/agentClient";

let counter = 0;
const nextId = () => `t${++counter}`;

export function useAgentStream() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState(false);

  useEffect(() => {
    backendHealthy().then(setLive);
  }, []);

  const drive = useCallback(
    async (message: string, approve: Approval | null) => {
      const assistantId = nextId();
      setTurns((prev) => [...prev, newAssistantTurn(assistantId)]);
      setBusy(true);

      // Bind the updater to this turn's id. Closing over the id (not a
      // mutable ref) means late-flushed React updates still target the
      // right turn after the run completes.
      const onEvent = (ev: AgentEvent) =>
        setTurns((prev) =>
          prev.map((t) => (t.id === assistantId ? applyEvent(t, ev) : t)),
        );

      const runner = live ? streamFromBackend : replayTranscript;
      try {
        await runner(message, approve, onEvent);
      } catch (err) {
        onEvent({ type: "error", message: (err as Error).message });
        onEvent({ type: "done" });
      } finally {
        setBusy(false);
      }
    },
    [live],
  );

  const send = useCallback(
    (message: string) => {
      setTurns((prev) => [
        ...prev,
        { id: nextId(), role: "user", text: message, toolCalls: [],
          citations: [], streaming: false },
      ]);
      return drive(message, null);
    },
    [drive],
  );

  const approve = useCallback(
    (approval: Approval) => drive("approved", approval),
    [drive],
  );

  return { turns, busy, live, send, approve };
}
