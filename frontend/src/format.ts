import type { Category, Criterion, Priority, Safety, Task } from "./types";

export const PRIORITY_LABEL: Record<Priority, string> = {
  critical: "Must attend now",
  high: "High",
  medium: "Medium",
  low: "Low",
};

export const SAFETY_LABEL: Record<Safety, string> = {
  live_risk: "Live risk",
  high: "High",
  medium: "Medium",
  low: "Low",
};

export const CRITERION_LABEL: Record<Criterion, string> = {
  safety: "Safety",
  environment: "Environment",
  production: "Production",
  cost: "Cost",
  unset: "Not set",
};

export const CATEGORY_LABEL: Record<Category, string> = {
  safety: "Safety",
  maintenance: "Maintenance",
  production: "Production",
  environment: "Environment",
  compliance: "Compliance",
  uncategorized: "Uncategorized",
};

export function shiftName(timeZone: string, now = new Date()): string {
  const hour = Number(part(now, timeZone, "hour"));
  return hour >= 6 && hour < 18 ? "Day shift" : "Night shift";
}

export function siteStamp(timeZone: string, now = new Date()): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone,
    weekday: "long",
    day: "numeric",
    month: "short",
  }).format(now);
}

export function formatWhen(iso: string, timeZone: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone,
    weekday: "short",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(new Date(iso));
}

export function isOverdue(task: Task, now = new Date()): boolean {
  if (task.status !== "open" || !task.due_at) return false;
  return new Date(task.due_at).getTime() < now.getTime();
}

export function toLocalInput(iso: string | null, timeZone: string): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const year = part(date, timeZone, "year");
  const month = part(date, timeZone, "month");
  const day = part(date, timeZone, "day");
  let hour = part(date, timeZone, "hour");
  if (hour === "24") hour = "00";
  const minute = part(date, timeZone, "minute");
  return `${year}-${month}-${day}T${hour}:${minute}`;
}

function part(date: Date, timeZone: string, type: "year" | "month" | "day" | "hour" | "minute"): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  const value = parts.find((item) => item.type === type)?.value ?? "";
  return type === "year" ? value : value.padStart(2, "0");
}
