import type { Tone } from "../../components/Badge";
import type { Alert, InvestigationStatus, Step } from "../../api/types";

export const SEVERITY: Record<Alert["severity"], [string, Tone]> = {
  low: ["Baja", "neutral"],
  medium: ["Media", "info"],
  high: ["Alta", "warn"],
  critical: ["Crítica", "bad"],
};

export const STATUS: Record<InvestigationStatus, [string, Tone]> = {
  pending: ["En cola", "info"],
  running: ["Investigando", "info"],
  proposed: ["Esperando decisión", "warn"],
  no_action: ["Sin acción respaldada", "neutral"],
  failed: ["La investigación falló", "bad"],
  approved: ["Aprobada", "info"],
  rejected: ["Rechazada", "neutral"],
  expired: ["Caducada", "neutral"],
  executing: ["Ejecutando", "info"],
  executed: ["Ejecutada (simulada)", "good"],
  execution_failed: ["La ejecución falló", "bad"],
};

export const ACTIONS: Record<string, string> = {
  restart_workers: "Reiniciar los workers",
  restart_service: "Reiniciar el servicio",
  rollback_deploy: "Volver a la versión anterior",
  rotate_logs: "Rotar los registros",
  expand_disk: "Ampliar el disco",
};

export const ADMIN_ONLY = ["rollback_deploy", "expand_disk"];

export function describeStep({ tool, arguments: args, result }: Step): string {
  if (result.error) return `Intento rechazado: ${result.error}`;
  if (tool === "search_manuals") {
    const documents = [...new Set(result.fragments?.map((f) => f.document))];
    return `Buscó «${args.query}» en los manuales: ${documents.join(", ") || "sin resultados"}`;
  }
  if (tool === "get_service_status") return "Revisó el estado del servicio (simulado)";
  if (tool === "list_recent_alerts") return "Revisó alertas anteriores del servicio";
  if (tool === "propose_action") return "Propuso una acción citando los manuales";
  return "Decidió no proponer ninguna acción";
}
