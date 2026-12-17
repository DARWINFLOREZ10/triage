import { useCallback, useEffect, useState } from "react";

import { get, messageOf } from "./client";

/** Carga un recurso y lo vuelve a pedir cada `interval` milisegundos. */
export function usePolling<T>(path: string | null, interval = 3000) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    if (!path) return;
    try {
      setData(await get<T>(path));
      setError("");
    } catch (failure) {
      setError(messageOf(failure));
    }
  }, [path]);

  useEffect(() => {
    setData(null);
    void reload();
    const timer = setInterval(() => void reload(), interval);
    return () => clearInterval(timer);
  }, [reload, interval]);

  return { data, error, reload };
}
