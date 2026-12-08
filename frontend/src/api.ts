import type {
  CaptureResult,
  FleetAsset,
  FleetAssetIn,
  FleetAssetPatch,
  Health,
  LlmSettings,
  LlmUpdate,
  RadioResult,
  ShiftSummary,
  SiteInstruction,
  Task,
  TaskInput,
  TaskPatch,
} from "./types";

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError("The desk API is not running. Start it, then refresh this page.");
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status}).`;
    try {
      const body: unknown = await response.json();
      if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // A validation error is a list. The status line is enough to show.
    }
    throw new ApiError(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

const json = (body: unknown): RequestInit => ({
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export function getHealth(): Promise<Health> {
  return request<Health>("/api/health");
}

export function listTasks(): Promise<Task[]> {
  return request<Task[]>("/api/tasks");
}

export function createTask(input: TaskInput): Promise<Task> {
  return request<Task>("/api/tasks", { method: "POST", ...json(input) });
}

export function updateTask(id: string, patch: TaskPatch): Promise<Task> {
  return request<Task>(`/api/tasks/${id}`, { method: "PATCH", ...json(patch) });
}

export function deleteTask(id: string): Promise<void> {
  return request<void>(`/api/tasks/${id}`, { method: "DELETE" });
}

export function captureNote(text: string): Promise<CaptureResult> {
  return request<CaptureResult>("/api/capture", { method: "POST", ...json({ text }) });
}

export function listAssets(): Promise<FleetAsset[]> {
  return request<FleetAsset[]>("/api/assets");
}

export function createAsset(input: FleetAssetIn): Promise<FleetAsset> {
  return request<FleetAsset>("/api/assets", { method: "POST", ...json(input) });
}

export function updateAsset(id: string, patch: FleetAssetPatch): Promise<FleetAsset> {
  return request<FleetAsset>(`/api/assets/${encodeURIComponent(id)}`, {
    method: "PATCH",
    ...json(patch),
  });
}

export function deleteAsset(id: string): Promise<void> {
  return request<void>(`/api/assets/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function startRadio(text: string, review: boolean): Promise<RadioResult> {
  return request<RadioResult>("/api/radio/start", {
    method: "POST",
    ...json({ text, review }),
  });
}

export function replyRadio(sessionId: string, text: string): Promise<RadioResult> {
  return request<RadioResult>(`/api/radio/${sessionId}/reply`, {
    method: "POST",
    ...json({ text }),
  });
}

export function getInstruction(): Promise<SiteInstruction> {
  return request<SiteInstruction>("/api/instruction");
}

export function saveInstruction(body: string): Promise<SiteInstruction> {
  return request<SiteInstruction>("/api/instruction", { method: "PUT", ...json({ body }) });
}

export function resetInstruction(): Promise<SiteInstruction> {
  return request<SiteInstruction>("/api/instruction/reset", { method: "POST" });
}

export function getLlm(): Promise<LlmSettings> {
  return request<LlmSettings>("/api/llm");
}

export function saveLlm(update: LlmUpdate): Promise<LlmSettings> {
  return request<LlmSettings>("/api/llm", { method: "PUT", ...json(update) });
}

export function listLocalModels(): Promise<{ models: string[] }> {
  return request<{ models: string[] }>("/api/llm/models");
}

export function summariseShift(scope: "open" | "done" | "all"): Promise<ShiftSummary> {
  return request<ShiftSummary>(`/api/summary?scope=${scope}`, { method: "POST" });
}
