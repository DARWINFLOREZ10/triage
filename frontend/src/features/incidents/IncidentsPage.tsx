import { useState } from "react";

import { messageOf, post } from "../../api/client";
import type { Alert, Demo, User } from "../../api/types";
import { usePolling } from "../../api/usePolling";
import { Badge } from "../../components/Badge";
import { AlertDetail } from "./AlertDetail";
import { SEVERITY } from "./labels";

export function IncidentsPage({ user, demo }: { user: User; demo: Demo }) {
  const { data: alerts, error, reload } = usePolling<Alert[]>("/alerts");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [failure, setFailure] = useState("");
  const selected = alerts?.find((a) => a.id === selectedId) ?? alerts?.[0];

  async function simulate(scenario: string) {
    setFailure("");
    try {
      const alert = await post<Alert>("/demo/incidents", { scenario });
      await reload();
      setSelectedId(alert.id);
    } catch (problem) {
      setFailure(messageOf(problem));
    }
  }

  return (
    <>
      {demo.enabled && (
        <section className="card">
          <h3>Simular un incidente</h3>
          <div className="row">
            {demo.scenarios.map((scenario) => (
              <button key={scenario.id} onClick={() => void simulate(scenario.id)}>
                {scenario.label}
              </button>
            ))}
          </div>
          {failure && <p className="error" role="alert">{failure}</p>}
        </section>
      )}
      {error && <p className="error">{error}</p>}

      <div className="split">
        <ul className="list">
          {alerts?.map((alert) => {
            const [label, tone] = SEVERITY[alert.severity];
            return (
              <li key={alert.id}>
                <button
                  aria-pressed={alert.id === selected?.id}
                  onClick={() => setSelectedId(alert.id)}
                >
                  <Badge tone={tone}>{label}</Badge>
                  <span>{alert.title}</span>
                </button>
              </li>
            );
          })}
        </ul>
        {selected ? (
          <AlertDetail key={selected.id} alert={selected} user={user} />
        ) : (
          <p className="muted">{alerts ? "No hay incidentes todavía." : "Cargando…"}</p>
        )}
      </div>
    </>
  );
}
