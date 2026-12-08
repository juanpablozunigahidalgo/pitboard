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
}

export interface CaptureResult {
  draft: TaskInput;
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
}
