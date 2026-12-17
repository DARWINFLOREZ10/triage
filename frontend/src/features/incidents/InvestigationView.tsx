import { useState } from "react";

import { messageOf, post } from "../../api/client";
import type { Alert, Investigation, User } from "../../api/types";
import { Badge } from "../../components/Badge";
import { ACTIONS, ADMIN_ONLY, describeStep, STATUS } from "./labels";

interface Props {
  alert: Alert;
  investigation: Investigation;
  user: User;
  onChange: () => void;
}

export function InvestigationView({ alert, investigation, user, onChange }: Props) {
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [label, tone] = STATUS[investigation.status];

  const needsAdmin = ADMIN_ONLY.includes(investigation.action ?? "") && user.role !== "admin";
  const notFromDemo = user.role === "guest" && alert.source !== "demo";

  async function decide(verb: "approve" | "reject") {
    setError("");
    try {
      await post(`/investigations/${investigation.id}/${verb}`, { note });
    } catch (failure) {
      setError(messageOf(failure));
    }
    onChange();
  }

  return (
    <>
      <Badge tone={tone}>{label}</Badge>

      {investigation.steps.length > 0 && (
        <section>
          <h3>What the agent did</h3>
          <ol className="steps">
            {investigation.steps.map((step, index) => (
              <li key={index}>{describeStep(step)}</li>
            ))}
          </ol>
        </section>
      )}

      {investigation.action && (
        <section className="card proposal">
          <h3>
            {ACTIONS[investigation.action] ?? investigation.action} · {investigation.target}
          </h3>
          <p>{investigation.reason}</p>
          <p className="small muted">
            Sources: {investigation.sources.map((s) => `[${s.number}] ${s.filename}`).join(", ")}
          </p>

          {investigation.status === "proposed" &&
            (notFromDemo ? (
              <p className="muted">As a guest you can only decide on simulated incidents.</p>
            ) : needsAdmin ? (
              <p className="muted">Only an administrator can approve this action.</p>
            ) : (
              <>
                {user.role !== "guest" && (
                  <input
                    value={note}
                    onChange={(event) => setNote(event.target.value)}
                    placeholder="Note (optional)"
                    maxLength={500}
                  />
                )}
                <div className="row">
                  <button className="primary" onClick={() => void decide("approve")}>
                    Approve
                  </button>
                  <button onClick={() => void decide("reject")}>Reject</button>
                </div>
              </>
            ))}
          {investigation.execution_result && <p>✓ {investigation.execution_result}</p>}
          {error && <p className="error" role="alert">{error}</p>}
        </section>
      )}

      {!investigation.action && investigation.reason && <p>{investigation.reason}</p>}
      {investigation.error && <p className="error">{investigation.error}</p>}
    </>
  );
}
