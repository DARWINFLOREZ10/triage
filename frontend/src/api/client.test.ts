import { afterEach, describe, expect, it, vi } from "vitest";

import { onSessionExpired, send } from "./client";

describe("expired session", () => {
  const listener = vi.fn();
  onSessionExpired(listener);

  afterEach(() => {
    listener.mockClear();
    vi.unstubAllGlobals();
  });

  const answer401 = () =>
    vi.stubGlobal("fetch", async () => Response.json({ detail: "Invalid session" }, { status: 401 }));

  it("notifies when the server stops recognising the session", async () => {
    answer401();

    await expect(send("/alerts")).rejects.toThrow("Invalid session");
    expect(listener).toHaveBeenCalledOnce();
  });

  it("stays quiet on a wrong password", async () => {
    answer401();

    await expect(send("/auth/login")).rejects.toThrow();
    expect(listener).not.toHaveBeenCalled();
  });
});
