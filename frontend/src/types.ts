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

export interface AssetSpecs {
  year_manufactured: number | null;
  payload_tonnes: number | null;
  bucket_m3: number | null;
  gross_power_kw: number | null;
  empty_weight_kg: number | null;
  max_speed_kmh: number | null;
  fuel: string | null;
  drive: string | null;
  tire_or_undercarriage: string | null;
  notes: string | null;
}

export interface FleetAsset {
  id: string;
  model_name: string;
  kind: string;
  manufacturer: string;
  description: string | null;
  specs: AssetSpecs;
}

export interface FleetAssetIn {
  id: string;
  model_name: string;
  kind: string;
  manufacturer: string;
  description: string | null;
  specs: AssetSpecs;
}

export interface FleetAssetPatch {
  model_name?: string;
  kind?: string;
  manufacturer?: string;
  description?: string | null;
  specs?: AssetSpecs;
}

export interface RadioTurn {
  role: string;
  text: string;
}

export interface RadioResult {
  session_id: string;
  status: "asking" | "ready" | "saved" | string;
  review: boolean;
  turns: RadioTurn[];
  question: string | null;
  draft: TaskInput | null;
  task_id: string | null;
  warning: string | null;
  interpreter: "llm" | "fallback" | string | null;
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

export function emptySpecs(): AssetSpecs {
  return {
    year_manufactured: null,
    payload_tonnes: null,
    bucket_m3: null,
    gross_power_kw: null,
    empty_weight_kg: null,
    max_speed_kmh: null,
    fuel: null,
    drive: null,
    tire_or_undercarriage: null,
    notes: null,
  };
}
