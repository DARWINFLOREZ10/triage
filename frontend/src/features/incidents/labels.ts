import type { Tone } from "../../components/Badge";
import type { Alert, InvestigationStatus, Step } from "../../api/types";

export const SEVERITY: Record<Alert["severity"], [string, Tone]> = {
  low: ["Low", "neutral"],
  medium: ["Medium", "info"],
  high: ["High", "warn"],
  critical: ["Critical", "bad"],
};

export const STATUS: Record<InvestigationStatus, [string, Tone]> = {
  pending: ["Queued", "info"],
  running: ["Investigating", "info"],
  proposed: ["Waiting for a decision", "warn"],
  no_action: ["No supported action", "neutral"],
  failed: ["Investigation failed", "bad"],
  approved: ["Approved", "info"],
  rejected: ["Rejected", "neutral"],
  expired: ["Expired", "neutral"],
  executing: ["Running", "info"],
  executed: ["Executed (simulated)", "good"],
  execution_failed: ["Execution failed", "bad"],
};

export const ACTIONS: Record<string, string> = {
  restart_workers: "Restart the workers",
  restart_service: "Restart the service",
  rollback_deploy: "Roll back the release",
  rotate_logs: "Rotate the logs",
  expand_disk: "Expand the disk",
};

export const ADMIN_ONLY = ["rollback_deploy", "expand_disk"];

export function describeStep({ tool, arguments: args, result }: Step): string {
  if (result.error) return `Rejected attempt: ${result.error}`;
  if (tool === "search_manuals") {
    const documents = [...new Set(result.fragments?.map((f) => f.document))];
    return `Searched the runbooks for “${args.query}”: ${documents.join(", ") || "no results"}`;
  }
  if (tool === "get_service_status") return "Checked the service status (simulated)";
  if (tool === "list_recent_alerts") return "Checked earlier alerts for the service";
  if (tool === "propose_action") return "Proposed an action citing the runbooks";
  return "Decided not to propose any action";
}
