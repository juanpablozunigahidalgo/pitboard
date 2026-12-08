import { PRIORITY_LABEL, SAFETY_LABEL, formatWhen, isOverdue } from "../format";
import type { FleetAsset, Priority, Safety, Task } from "../types";

interface TaskListProps {
  tasks: Task[];
  timeZone: string;
  busy: boolean;
  confirmDeleteId: string | null;
  fleet?: FleetAsset[];
  onToggle: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
}

interface MachineGroup {
  key: string;
  /** Company registration / OP number when known. */
  registration: string;
  model: string;
  kind: string;
  tasks: Task[];
  urgency: number;
}

export function TaskList({
  tasks,
  timeZone,
  busy,
  confirmDeleteId,
  fleet = [],
  onToggle,
  onEdit,
  onDelete,
}: TaskListProps) {
  if (tasks.length === 0) {
    return null;
  }

  const groups = groupByRegistration(tasks, fleet);

  return (
    <div className="machines">
      {groups.map((group) => (
        <section key={group.key} className="machine" aria-label={group.registration}>
          <header className="machine-head">
            <div>
              <h2>{group.registration}</h2>
              <p>
                {group.model}
                {group.kind ? ` · ${group.kind}` : ""}
              </p>
            </div>
            <span>{group.tasks.length}</span>
          </header>
          <ul className="tasks">
            {group.tasks.map((task) => (
              <TaskRow
                key={task.id}
                task={task}
                timeZone={timeZone}
                busy={busy}
                confirming={confirmDeleteId === task.id}
                onToggle={onToggle}
                onEdit={onEdit}
                onDelete={onDelete}
              />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

function TaskRow({
  task,
  timeZone,
  busy,
  confirming,
  onToggle,
  onEdit,
  onDelete,
}: {
  task: Task;
  timeZone: string;
  busy: boolean;
  confirming: boolean;
  onToggle: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
}) {
  const overdue = isOverdue(task);
  const meta = [task.location, task.due_at ? formatWhen(task.due_at, timeZone) : null].filter(
    (item): item is string => Boolean(item),
  );

  return (
    <li className={task.status === "done" ? "task done" : "task"}>
      <button
        type="button"
        className={task.status === "done" ? "tick on" : "tick"}
        aria-pressed={task.status === "done"}
        aria-label={task.status === "done" ? `Reopen ${task.title}` : `Mark done: ${task.title}`}
        disabled={busy}
        onClick={() => onToggle(task)}
      >
        {task.status === "done" ? "✓" : ""}
      </button>
      <div className="task-body">
        <div className="title-row">
          <h3>{task.title}</h3>
          <span className={`pill ${task.priority}`}>{PRIORITY_LABEL[task.priority]}</span>
          <span className={`pill safety-${task.safety}`}>
            {task.safety === "live_risk"
              ? "Live risk"
              : `Safety ${SAFETY_LABEL[task.safety].toLowerCase()}`}
          </span>
          {overdue ? <span className="pill overdue">Overdue</span> : null}
          {task.needs_review ? <span className="pill review">Review</span> : null}
        </div>
        {meta.length > 0 ? <p className="meta">{meta.join(" · ")}</p> : null}
        {task.reason ? <p className="reason">{task.reason}</p> : null}
        {task.guide ? (
          <p className="guide">
            {task.guide_heading ? `${task.guide_heading}. ` : ""}
            {task.guide}
            {task.estimate_hours != null ? ` (${task.estimate_hours} h)` : ""}
          </p>
        ) : null}
        {task.notes ? <p className="notes">{task.notes}</p> : null}
      </div>
      <div className="task-actions">
        <button type="button" className="text" disabled={busy} onClick={() => onEdit(task)}>
          Edit
        </button>
        <button type="button" className="text danger" disabled={busy} onClick={() => onDelete(task)}>
          {confirming ? "Confirm delete" : "Delete"}
        </button>
      </div>
    </li>
  );
}

function groupByRegistration(tasks: Task[], fleet: FleetAsset[]): MachineGroup[] {
  const buckets = new Map<string, MachineGroup>();

  for (const task of tasks) {
    const resolved = resolveRegistration(task.asset, fleet);
    const key = resolved.registration;
    const current = buckets.get(key);
    if (current) {
      current.tasks.push(task);
      current.urgency = Math.min(current.urgency, attendRank(task));
    } else {
      buckets.set(key, {
        key,
        registration: resolved.registration,
        model: resolved.model,
        kind: resolved.kind,
        tasks: [task],
        urgency: attendRank(task),
      });
    }
  }

  const groups = [...buckets.values()];
  for (const group of groups) {
    group.tasks.sort(byAttendance);
  }
  groups.sort((a, b) => {
    if (a.urgency !== b.urgency) return a.urgency - b.urgency;
    return a.registration.localeCompare(b.registration);
  });
  return groups;
}

/** Map legacy nicknames (793F, SH-02) onto fleet OP numbers when possible. */
function resolveRegistration(
  asset: string | null,
  fleet: FleetAsset[],
): { registration: string; model: string; kind: string } {
  if (!asset) {
    return { registration: "No company number", model: "Unassigned", kind: "" };
  }
  const code = asset.trim().toUpperCase();
  const exact = fleet.find((unit) => unit.id.toUpperCase() === code);
  if (exact) {
    return { registration: exact.id, model: exact.model_name, kind: exact.kind };
  }

  const matches = fleet.filter((unit) => unitAliases(unit).has(code));
  if (matches.length >= 1) {
    const unit = pickPrimary(matches, code);
    return { registration: unit.id, model: unit.model_name, kind: unit.kind };
  }

  // Last-resort nicknames from the first North Ridge seed.
  const fallback: Record<string, { registration: string; model: string; kind: string }> = {
    "793F": { registration: "OP20181201", model: "Cat 793F", kind: "Haul truck" },
    "SH-02": {
      registration: "OP20160508",
      model: "Hitachi EX3600-6",
      kind: "Hydraulic excavator",
    },
    "WT-7": { registration: "OP20180930", model: "Cat 777 water cart", kind: "Water cart" },
    "GR-04": { registration: "OP20150822", model: "Cat 16M", kind: "Motor grader" },
  };
  if (fallback[code]) return fallback[code];

  return { registration: code, model: "Equipment", kind: "" };
}

function pickPrimary(matches: FleetAsset[], code: string): FleetAsset {
  const preferred: Record<string, string> = {
    "793F": "OP20181201",
    "SH-02": "OP20160508",
    EX3600: "OP20160508",
    "WT-7": "OP20180930",
    "GR-04": "OP20150822",
  };
  const want = preferred[code];
  if (want) {
    const hit = matches.find((unit) => unit.id.toUpperCase() === want);
    if (hit) return hit;
  }
  const primary = matches.find((unit) => /primary|park-?up/i.test(unit.description ?? ""));
  if (primary) return primary;
  return [...matches].sort((a, b) => a.id.localeCompare(b.id))[0];
}

function unitAliases(unit: FleetAsset): Set<string> {
  const set = new Set<string>([unit.id.toUpperCase()]);
  const model = unit.model_name.toUpperCase();
  const nick = model.replace(/^(CAT|KOMATSU|HITACHI|LIEBHERR)\s+/i, "").split(/\s+/)[0];
  if (nick) {
    set.add(nick);
    set.add(nick.split(/[-/]/)[0]);
  }
  if (/793F/.test(model)) set.add("793F");
  if (/930E/.test(model)) set.add("930E");
  if (/EX3600/.test(model)) {
    set.add("EX3600");
    set.add("SH-02");
  }
  if (/PC8000/.test(model)) set.add("PC8000");
  if (/16M/.test(model)) {
    set.add("16M");
    set.add("GR-04");
  }
  if (/WATER|777/.test(model) && /water/i.test(unit.kind)) {
    set.add("WT-7");
    set.add("WT-777");
  }
  if (/MD6420/.test(model)) set.add("MD6420");
  return set;
}

/** Lower = attend sooner. Must-attend / live risk first, then due time. */
function attendRank(task: Task): number {
  if (task.status === "done") return 900;
  let score = priorityScore(task.priority) + safetyScore(task.safety);
  if (isOverdue(task)) score -= 5;
  if (task.due_at) {
    const due = new Date(task.due_at).getTime();
    if (!Number.isNaN(due)) score += Math.min(40, Math.max(0, (due - Date.now()) / 3_600_000));
  } else {
    score += 50;
  }
  return score;
}

function priorityScore(priority: Priority): number {
  switch (priority) {
    case "critical":
      return 0;
    case "high":
      return 20;
    case "medium":
      return 40;
    case "low":
      return 60;
    default:
      return 40;
  }
}

function safetyScore(safety: Safety): number {
  switch (safety) {
    case "live_risk":
      return 0;
    case "high":
      return 8;
    case "medium":
      return 16;
    case "low":
      return 24;
    default:
      return 16;
  }
}

function byAttendance(a: Task, b: Task): number {
  const diff = attendRank(a) - attendRank(b);
  if (diff !== 0) return diff;
  return a.title.localeCompare(b.title);
}
