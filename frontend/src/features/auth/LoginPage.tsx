import { useState } from "react";

import { messageOf, post } from "../../api/client";
import type { Demo, User } from "../../api/types";

interface Props {
  demo: Demo;
  expired: boolean;
  onEnter: (user: User) => void;
}

export function LoginPage({ demo, expired, onEnter }: Props) {
  const [error, setError] = useState("");

  async function enter(request: Promise<User>) {
    setError("");
    try {
      onEnter(await request);
    } catch (failure) {
      setError(messageOf(failure));
    }
  }

  function logIn(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void enter(post("/auth/login", Object.fromEntries(form)));
  }

  return (
    <main className="login">
      <h1>Triage</h1>
      <p className="muted">
        Un agente de IA investiga incidentes, cita los manuales y espera tu aprobación antes de
        actuar.
      </p>

      {expired && <p role="status">Tu sesión caducó. Entra de nuevo.</p>}

      {demo.enabled && (
        <section className="card">
          <button className="primary wide" onClick={() => void enter(post("/auth/guest"))}>
            Probar como invitado
          </button>
          <p className="muted small">
            Sin registro. Datos ficticios y acciones simuladas. No escribas información personal.
          </p>
        </section>
      )}

      <details className="card" open={!demo.enabled}>
        <summary>Entrar con una cuenta</summary>
        <form onSubmit={logIn}>
          <label>
            Correo
            <input name="email" type="email" autoComplete="username" required />
          </label>
          <label>
            Contraseña
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          <button type="submit">Entrar</button>
        </form>
      </details>

      {error && <p className="error" role="alert">{error}</p>}
    </main>
  );
}
