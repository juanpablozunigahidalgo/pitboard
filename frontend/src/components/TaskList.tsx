import { CATEGORY_LABEL, PRIORITY_LABEL, formatWhen, isOverdue } from "../format";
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
    <ul className="tasks">
      {tasks.map((task) => {
        const overdue = isOverdue(task);
        const meta = [
          task.asset,
          task.location,
          task.due_at ? formatWhen(task.due_at, timeZone) : null,
        ].filter((item): item is string => Boolean(item));
        return (
          <li key={task.id} className={task.status === "done" ? "task done" : "task"}>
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
                <span className="pill">{CATEGORY_LABEL[task.category]}</span>
                {overdue ? <span className="pill overdue">Overdue</span> : null}
                {task.needs_review ? <span className="pill review">Review</span> : null}
              </div>
              {meta.length > 0 ? <p className="meta">{meta.join(" · ")}</p> : null}
              {task.notes ? <p className="notes">{task.notes}</p> : null}
            </div>
            <div className="task-actions">
              <button type="button" className="text" disabled={busy} onClick={() => onEdit(task)}>
                Edit
              </button>
              <button type="button" className="text danger" disabled={busy} onClick={() => onDelete(task)}>
                {confirmDeleteId === task.id ? "Confirm delete" : "Delete"}
              </button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
