export type Role = "admin" | "operator" | "guest";

export interface User {
  id: string;
  email: string;
  role: Role;
}

export interface Scenario {
  id: string;
  label: string;
}

export interface Demo {
  enabled: boolean;
  scenarios: Scenario[];
}

export interface Alert {
  id: string;
  source: string;
  title: string;
  description: string;
  severity: "low" | "medium" | "high" | "critical";
  service: string;
  created_at: string;
}

export type InvestigationStatus =
  | "pending"
  | "running"
  | "proposed"
  | "no_action"
  | "failed"
  | "approved"
  | "rejected"
  | "expired"
  | "executing"
  | "executed"
  | "execution_failed";

export interface Source {
  number: number;
  filename: string;
  excerpt?: string;
}

export interface Step {
  tool: string;
  arguments: { query?: string };
  result: { fragments?: { number: number; document: string }[]; error?: string };
}

export interface Investigation {
  id: string;
  status: InvestigationStatus;
  action: string | null;
  target: string | null;
  reason: string | null;
  sources: Source[];
  steps: Step[];
  error: string | null;
  decision_note: string | null;
  execution_result: string | null;
}

export interface Document {
  id: string;
  filename: string;
  size_bytes: number;
  status: "pending" | "processing" | "ready" | "failed";
  error: string | null;
}

export interface Answer {
  conversation_id: string;
  answer: string;
  sources: Source[];
  grounded: boolean;
}
