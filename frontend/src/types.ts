export type Status = "open" | "done";
export type Priority = "low" | "medium" | "high" | "critical";
export type Category =
  | "safety"
  | "maintenance"
  | "production"
  | "environment"
  | "compliance"
  | "uncategorized";
export type Source = "manual" | "capture";
export type Criterion = "safety" | "environment" | "production" | "cost" | "unset";
export type Safety = "live_risk" | "high" | "medium" | "low";

export interface Task {
  id: string;
  title: string;
  notes: string | null;
  status: Status;
  priority: Priority;
  category: Category;
  location: string | null;
  asset: string | null;
  due_at: string | null;
  needs_review: boolean;
  source: Source;
  criterion: Criterion;
  safety: Safety;
  reason: string | null;
  guide: string | null;
  guide_heading: string | null;
  estimate_hours: number | null;
  created_at: string;
  updated_at: string;
}

export interface TaskInput {
  title: string;
  notes: string | null;
  status: Status;
  priority: Priority;
  category: Category;
  location: string | null;
  asset: string | null;
  due_at: string | null;
  needs_review: boolean;
  source: Source;
  criterion: Criterion;
  safety: Safety;
  reason: string | null;
  guide: string | null;
  guide_heading: string | null;
  estimate_hours: number | null;
}

export interface TaskPatch {
  title?: string;
  notes?: string | null;
  status?: Status;
  priority?: Priority;
  category?: Category;
  location?: string | null;
  asset?: string | null;
  due_at?: string | null;
  needs_review?: boolean;
  criterion?: Criterion;
  safety?: Safety;
  reason?: string | null;
  guide?: string | null;
  guide_heading?: string | null;
  estimate_hours?: number | null;
}

export interface SiteInstruction {
  body: string;
  is_default: boolean;
}

export interface CaptureResult {
  draft: TaskInput;
  interpreter: "llm" | "fallback";
  warning: string | null;
}

export type LlmChoice = "ollama" | "openai" | "fallback";

export interface LlmSettings {
  provider: LlmChoice;
  model: string | null;
  base_url: string;
  local_model: string;
  local_base_url: string;
  external_model: string;
  external_base_url: string;
  key_set: boolean;
  capture: string;
}

export interface LlmUpdate {
  provider: LlmChoice;
  local_model: string;
  local_base_url: string;
  external_model: string;
  external_base_url: string;
  api_key: string | null;
}

export interface ShiftSummary {
  text: string;
  interpreter: "llm" | "fallback";
  warning: string | null;
}

export interface Health {
  status: string;
  site_name: string;
  site_timezone: string;
  llm_provider: string;
  llm_model: string | null;
  capture: string;
}

export interface FormValues {
  title: string;
  notes: string;
  priority: Priority;
  category: Category;
  location: string;
  asset: string;
  due_at: string;
  needs_review: boolean;
  status: Status;
  source: Source;
  criterion: Criterion;
  safety: Safety;
  reason: string;
  guide: string;
  guide_heading: string;
  estimate_hours: string;
}
