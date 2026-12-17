import { afterEach, describe, expect, it, vi } from "vitest";

import { onSessionExpired, send } from "./client";

describe("sesión caducada", () => {
  const listener = vi.fn();
  onSessionExpired(listener);

  afterEach(() => {
    listener.mockClear();
    vi.unstubAllGlobals();
  });

  const answer401 = () =>
    vi.stubGlobal("fetch", async () => Response.json({ detail: "Sesión no válida" }, { status: 401 }));

  it("avisa cuando el servidor deja de reconocer la sesión", async () => {
    answer401();

    await expect(send("/alerts")).rejects.toThrow("Sesión no válida");
    expect(listener).toHaveBeenCalledOnce();
  });

  it("no avisa por una clave incorrecta", async () => {
    answer401();

    await expect(send("/auth/login")).rejects.toThrow();
    expect(listener).not.toHaveBeenCalled();
  });
});
