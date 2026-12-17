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
        An AI agent investigates incidents, cites the runbooks and waits for your approval
        before acting.
      </p>

      {expired && <p role="status">Your session expired. Sign in again.</p>}

      {demo.enabled && (
        <section className="card">
          <button className="primary wide" onClick={() => void enter(post("/auth/guest"))}>
            Try it as a guest
          </button>
          <p className="muted small">
            No sign-up. Fictional data and simulated actions. Do not type personal information.
          </p>
        </section>
      )}

      <details className="card" open={!demo.enabled}>
        <summary>Sign in with an account</summary>
        <form onSubmit={logIn}>
          <label>
            Email
            <input name="email" type="email" autoComplete="username" required />
          </label>
          <label>
            Password
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          <button type="submit">Sign in</button>
        </form>
      </details>

      {error && <p className="error" role="alert">{error}</p>}
    </main>
  );
}
