import { useState } from "react";

import { messageOf, send } from "../../api/client";
import type { Document, User } from "../../api/types";
import { usePolling } from "../../api/usePolling";
import { Badge, type Tone } from "../../components/Badge";

const STATUS: Record<Document["status"], [string, Tone]> = {
  pending: ["En cola", "info"],
  processing: ["Procesando", "info"],
  ready: ["Listo", "good"],
  failed: ["Falló", "bad"],
};

export function DocumentsPage({ user }: { user: User }) {
  const { data, error, reload } = usePolling<Document[]>("/documents");
  const [failure, setFailure] = useState("");

  async function upload(event: React.ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    setFailure("");
    try {
      await send("/documents", { method: "POST", body });
    } catch (problem) {
      setFailure(messageOf(problem));
    }
    input.value = "";
    void reload();
  }

  return (
    <section>
      {user.role === "admin" ? (
        <label className="card">
          Subir un manual (PDF, DOCX, TXT o Markdown, hasta 5 MB)
          <input type="file" accept=".pdf,.docx,.txt,.md" onChange={(e) => void upload(e)} />
        </label>
      ) : (
        <p className="muted">Estos son los manuales que consulta el agente.</p>
      )}
      {(error || failure) && <p className="error" role="alert">{error || failure}</p>}

      <ul className="list">
        {data?.map((document) => {
          const [label, tone] = STATUS[document.status];
          return (
            <li key={document.id} className="card row">
              <Badge tone={tone}>{label}</Badge>
              <span className="grow">{document.filename}</span>
              <span className="muted small">{Math.ceil(document.size_bytes / 1024)} KB</span>
              {document.error && <span className="error">{document.error}</span>}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
