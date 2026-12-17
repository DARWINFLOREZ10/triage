import { useState } from "react";

import { messageOf, post } from "../../api/client";
import type { Alert, Investigation, User } from "../../api/types";
import { usePolling } from "../../api/usePolling";
import { InvestigationView } from "./InvestigationView";

const CLOSED = ["no_action", "failed", "rejected", "expired", "executed", "execution_failed"];

export function AlertDetail({ alert, user }: { alert: Alert; user: User }) {
  const { data, error, reload } = usePolling<Investigation[]>(
    `/alerts/${alert.id}/investigations`,
    2000,
  );
  const [failure, setFailure] = useState("");
  const latest = data?.[0];
  const canInvestigate = user.role !== "guest" && data && (!latest || CLOSED.includes(latest.status));

  async function investigate() {
    setFailure("");
    try {
      await post(`/alerts/${alert.id}/investigate`);
    } catch (problem) {
      setFailure(messageOf(problem));
    }
    void reload();
  }

  return (
    <article className="card">
      <h2>{alert.title}</h2>
      <p className="muted small">
        {alert.service} · {new Date(alert.created_at).toLocaleString("en-US")}
      </p>
      <p>{alert.description}</p>

      {latest && (
        <InvestigationView
          alert={alert}
          investigation={latest}
          user={user}
          onChange={() => void reload()}
        />
      )}
      {data && !latest && <p className="muted">This alert has not been investigated yet.</p>}
      {canInvestigate && <button onClick={() => void investigate()}>Investigate</button>}
      {(error || failure) && <p className="error">{error || failure}</p>}
    </article>
  );
}
