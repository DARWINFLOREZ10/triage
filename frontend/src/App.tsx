import { useEffect, useState } from "react";

import { get, onSessionExpired, post } from "./api/client";
import type { Demo, User } from "./api/types";
import { LoginPage } from "./features/auth/LoginPage";
import { ChatPage } from "./features/chat/ChatPage";
import { useChat } from "./features/chat/useChat";
import { DocumentsPage } from "./features/documents/DocumentsPage";
import { IncidentsPage } from "./features/incidents/IncidentsPage";

const TABS = ["Incidentes", "Preguntar", "Manuales"] as const;

export function App() {
  const [user, setUser] = useState<User | null>(null);
  const [demo, setDemo] = useState<Demo | null>(null);
  const [checked, setChecked] = useState(false);
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    onSessionExpired(() => {
      setUser(null);
      setExpired(true);
    });
    void get<Demo>("/demo")
      .then(setDemo)
      .catch(() => setDemo({ enabled: false, scenarios: [] }));
    void get<User>("/auth/me")
      .then(setUser)
      .catch(() => undefined)
      .finally(() => setChecked(true));
  }, []);

  async function logOut() {
    await post("/auth/logout");
    setUser(null);
  }

  if (!demo || !checked) return <p className="muted center">Cargando…</p>;
  if (!user) {
    const enter = (next: User) => {
      setExpired(false);
      setUser(next);
    };
    return <LoginPage demo={demo} expired={expired} onEnter={enter} />;
  }
  return <Workspace key={user.id} user={user} demo={demo} onLogOut={() => void logOut()} />;
}

function Workspace({ user, demo, onLogOut }: { user: User; demo: Demo; onLogOut: () => void }) {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Incidentes");
  // Vive aquí para que la conversación no se pierda al cambiar de pestaña.
  const chat = useChat();

  return (
    <>
      <header>
        <strong>Triage</strong>
        <nav>
          {TABS.map((name) => (
            <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)}>
              {name}
            </button>
          ))}
        </nav>
        <span className="muted small">{user.role === "guest" ? "Invitado" : user.email}</span>
        <button onClick={onLogOut}>Salir</button>
      </header>
      {user.role === "guest" && (
        <p className="notice">
          Demo con datos ficticios y acciones simuladas. No escribas información personal.
        </p>
      )}
      <main>
        {tab === "Incidentes" && <IncidentsPage user={user} demo={demo} />}
        {tab === "Preguntar" && <ChatPage chat={chat} />}
        {tab === "Manuales" && <DocumentsPage user={user} />}
      </main>
    </>
  );
}
