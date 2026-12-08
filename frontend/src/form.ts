import type { FormValues, Task, TaskInput, TaskPatch } from "./types";
import { toLocalInput } from "./format";

/** A datetime-local value is site wall time. The API attaches the site offset. */

export function emptyForm(): FormValues {
  return {
    title: "",
    notes: "",
    priority: "medium",
    category: "uncategorized",
    location: "",
    asset: "",
    due_at: "",
    needs_review: false,
    status: "open",
    source: "manual",
    criterion: "unset",
    safety: "medium",
    reason: "",
    guide: "",
    guide_heading: "",
    estimate_hours: "",
  };
}

export function fromTask(task: Pick<Task, keyof FormValues>, timeZone: string): FormValues {
  return {
    title: task.title,
    notes: task.notes ?? "",
    priority: task.priority,
    category: task.category,
    location: task.location ?? "",
    asset: task.asset ?? "",
    due_at: toLocalInput(task.due_at, timeZone),
    needs_review: task.needs_review,
    status: task.status,
    source: task.source,
    criterion: task.criterion ?? "unset",
    safety: task.safety ?? "medium",
    reason: task.reason ?? "",
    guide: task.guide ?? "",
    guide_heading: task.guide_heading ?? "",
    estimate_hours: task.estimate_hours == null ? "" : String(task.estimate_hours),
  };
}

function cleaned(values: FormValues): Omit<TaskInput, "source"> {
  return {
    title: values.title.trim(),
    notes: values.notes.trim() || null,
    status: values.status,
    priority: values.priority,
    category: values.category,
    location: values.location.trim() || null,
    asset: values.asset.trim() || null,
    due_at: values.due_at || null,
    needs_review: values.needs_review,
    criterion: values.criterion,
    safety: values.safety,
    reason: values.reason.trim() || null,
    guide: values.guide.trim() || null,
    guide_heading: values.guide_heading.trim() || null,
    estimate_hours: hours(values.estimate_hours),
  };
}

function hours(value: string): number | null {
  const text = value.trim();
  if (!text) return null;
  const number = Number(text);
  return Number.isFinite(number) ? number : null;
}

export function toPatch(values: FormValues): TaskPatch {
  return cleaned(values);
}

export function toCreate(values: FormValues): TaskInput {
  return { ...cleaned(values), source: values.source };
}
