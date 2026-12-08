import { PRIORITY_LABEL, SAFETY_LABEL, formatWhen, isOverdue } from "../format";
import { machineRole } from "../machines";
import type { Task } from "../types";

interface TaskListProps {
  tasks: Task[];
  timeZone: string;
  busy: boolean;
  confirmDeleteId: string | null;
  onToggle: (task: Task) => void;
  onEdit: (task: Task) => void;
  onDelete: (task: Task) => void;
}

export function TaskList({
  tasks,
  timeZone,
  busy,
  confirmDeleteId,
  onToggle,
  onEdit,
  onDelete,
}: TaskListProps) {
  if (tasks.length === 0) {
    return null;
  }

  return (
    <div className="machines">
      {groupByMachine(tasks).map((group) => (
        <section key={group.key} className="machine" aria-label={group.title}>
          <header className="machine-head">
            <div>
              <h2>{group.title}</h2>
              <p>{group.role}</p>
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
            {task.safety === "live_risk" ? "Live risk" : `Safety ${SAFETY_LABEL[task.safety].toLowerCase()}`}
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

function groupByMachine(tasks: Task[]): { key: string; title: string; role: string; tasks: Task[] }[] {
  const order: string[] = [];
  const buckets = new Map<string, Task[]>();
  for (const task of tasks) {
    const key = task.asset ?? "";
    const bucket = buckets.get(key);
    if (bucket) {
      bucket.push(task);
    } else {
      buckets.set(key, [task]);
      order.push(key);
    }
  }
  return order.map((key) => ({
    key: key || "unassigned",
    title: key || "No machine",
    role: machineRole(key || null),
    tasks: buckets.get(key) ?? [],
  }));
}
