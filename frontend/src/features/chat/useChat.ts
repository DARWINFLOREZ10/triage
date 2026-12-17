import { useRef, useState } from "react";

import { messageOf, send } from "../../api/client";
import { readEvents } from "../../api/sse";
import type { Answer, Source } from "../../api/types";

export interface Turn {
  question: string;
  answer: string;
  sources: Source[];
  error?: string;
}

export function useChat() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const conversation = useRef<string | null>(null);

  const update = (change: (turn: Turn) => Turn) =>
    setTurns((all) => [...all.slice(0, -1), change(all[all.length - 1])]);

  async function ask(question: string) {
    setBusy(true);
    setTurns((all) => [...all, { question, answer: "", sources: [] }]);
    try {
      const response = await send("/conversations/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, conversation_id: conversation.current }),
      });
      await readEvents(response, ({ event, data }) => {
        if (event === "token") {
          const { text } = data as { text: string };
          update((turn) => ({ ...turn, answer: turn.answer + text }));
        } else if (event === "done") {
          const done = data as Answer;
          conversation.current = done.conversation_id;
          update((turn) => ({ ...turn, answer: done.answer, sources: done.sources }));
        } else {
          update((turn) => ({ ...turn, error: (data as { detail: string }).detail }));
        }
      });
    } catch (failure) {
      update((turn) => ({ ...turn, error: messageOf(failure) }));
    } finally {
      setBusy(false);
    }
  }

  return { turns, busy, ask };
}
