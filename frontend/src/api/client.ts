import { InterruptedStream } from "./sse";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

let sessionExpired: () => void = () => {};

export function onSessionExpired(listener: () => void) {
  sessionExpired = listener;
}

export async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const response = await fetch(`/api${path}`, init);
  if (!response.ok) {
    // En /auth un 401 significa "sin sesión" o "clave incorrecta", no sesión caducada.
    if (response.status === 401 && !path.startsWith("/auth/")) sessionExpired();
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : "Revisa los datos enviados";
    throw new ApiError(response.status, detail);
  }
  return response;
}

export async function get<T>(path: string): Promise<T> {
  return (await send(path)).json() as Promise<T>;
}

export async function post<T>(path: string, body?: unknown): Promise<T> {
  const response = await send(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export function messageOf(error: unknown): string {
  if (error instanceof InterruptedStream) return "La respuesta se interrumpió. Vuelve a preguntar.";
  return error instanceof ApiError ? error.message : "No se pudo conectar con el servidor";
}
