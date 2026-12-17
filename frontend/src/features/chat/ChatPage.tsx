import { useState } from "react";

import { useChat } from "./useChat";

const EXAMPLES = [
  "La cola de correos no para de crecer, ¿qué hago?",
  "¿Cuándo conviene volver a la versión anterior?",
];

export function ChatPage({ chat }: { chat: ReturnType<typeof useChat> }) {
  const [question, setQuestion] = useState("");

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (question.trim().length < 3 || chat.busy) return;
    void chat.ask(question.trim());
    setQuestion("");
  }

  return (
    <section>
      {chat.turns.length === 0 && (
        <div className="row">
          {EXAMPLES.map((example) => (
            <button key={example} onClick={() => void chat.ask(example)}>
              {example}
            </button>
          ))}
        </div>
      )}

      {chat.turns.map((turn, index) => (
        <article key={index} className="card">
          <p className="question">{turn.question}</p>
          <p className="answer">{turn.answer || (turn.error ? "" : "Buscando en los manuales…")}</p>
          {turn.sources.map((source) => (
            <details key={source.number} className="small">
              <summary>
                [{source.number}] {source.filename}
              </summary>
              <p className="muted answer">{source.excerpt}</p>
            </details>
          ))}
          {turn.error && <p className="error">{turn.error}</p>}
        </article>
      ))}

      <form onSubmit={submit} className="row">
        <input
          className="grow"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Pregunta sobre los manuales"
          aria-label="Pregunta"
          maxLength={1000}
        />
        <button className="primary" disabled={chat.busy}>
          Preguntar
        </button>
      </form>
    </section>
  );
}
