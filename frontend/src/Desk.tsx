import { useEffect, useState } from "react";
import { ApiError, captureNote, createTask, deleteTask, getHealth, listTasks, summariseShift, updateTask } from "./api";
import { CapturePanel } from "./components/CapturePanel";
import { Header } from "./components/Header";
import { TaskForm } from "./components/TaskForm";
import { TaskList } from "./components/TaskList";
import { emptyForm, fromTask, toCreate, toPatch } from "./form";
import { isOverdue } from "./format";
import type { FormValues, Health, ShiftSummary, Task } from "./types";

type Filter = "open" | "done" | "all";

interface EditorState {
  mode: "create" | "edit";
  id?: string;
  values: FormValues;
}

interface DraftState {
  values: FormValues;
  warning: string | null;
  interpreter: "llm" | "fallback";
}

const FALLBACK_ZONE = "Australia/Perth";

export function Desk() {
  const [health, setHealth] = useState<Health | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [filter, setFilter] = useState<Filter>("open");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const [note, setNote] = useState("");
  const [draft, setDraft] = useState<DraftState | null>(null);
  const [editor, setEditor] = useState<EditorState | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [summary, setSummary] = useState<ShiftSummary | null>(null);
  const [summarising, setSummarising] = useState(false);

  const timeZone = health?.site_timezone ?? FALLBACK_ZONE;
  const siteName = health?.site_name ?? "North Ridge Open Pit";

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [site, data] = await Promise.all([getHealth(), listTasks()]);
        if (cancelled) return;
        setHealth(site);
        setTasks(data);
      } catch (err) {
        if (!cancelled) setError(message(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }

  async function reload() {
    setTasks(await listTasks());
  }

  function onDraftNote() {
    void run(async () => {
      setDrafting(true);
      try {
        const result = await captureNote(note);
        setEditor(null);
        setConfirmDeleteId(null);
        setDraft({
          values: fromTask(result.draft, timeZone),
          warning: result.warning,
          interpreter: result.interpreter,
        });
      } finally {
        setDrafting(false);
      }
    });
  }

  function onAccept() {
    if (!draft || !draft.values.title.trim()) {
      setError("A task needs a title.");
      return;
    }
    void run(async () => {
      await createTask(toCreate(draft.values));
      setDraft(null);
      setNote("");
      setFilter("open");
      await reload();
    });
  }

  function onSaveEditor() {
    if (!editor || !editor.values.title.trim()) {
      setError("A task needs a title.");
      return;
    }
    void run(async () => {
      if (editor.mode === "create") {
        await createTask(toCreate(editor.values));
      } else if (editor.id) {
        await updateTask(editor.id, toPatch(editor.values));
      }
      setEditor(null);
      await reload();
    });
  }

  function onToggle(task: Task) {
    void run(async () => {
      await updateTask(task.id, { status: task.status === "done" ? "open" : "done" });
      await reload();
    });
  }

  function onDelete(task: Task) {
    if (confirmDeleteId !== task.id) {
      setConfirmDeleteId(task.id);
      return;
    }
    void run(async () => {
      await deleteTask(task.id);
      setConfirmDeleteId(null);
      if (editor?.id === task.id) setEditor(null);
      await reload();
    });
  }

  async function onSummarise() {
    setError(null);
    setSummarising(true);
    try {
      setSummary(await summariseShift(filter));
    } catch (err) {
      setError(message(err));
    } finally {
      setSummarising(false);
    }
  }

  function openCreate() {
    setConfirmDeleteId(null);
    setDraft(null);
    setEditor((current) =>
      current?.mode === "create" ? null : { mode: "create", values: emptyForm() },
    );
  }

  function openEdit(task: Task) {
    setConfirmDeleteId(null);
    setDraft(null);
    setEditor({ mode: "edit", id: task.id, values: fromTask(task, timeZone) });
  }

  const visible = tasks.filter((task) => filter === "all" || task.status === filter);
  const openCount = tasks.filter((task) => task.status === "open").length;
  const doneCount = tasks.length - openCount;
  const overdueCount = tasks.filter((task) => isOverdue(task)).length;

  return (
    <div className="app">
      <Header siteName={siteName} timeZone={timeZone} />
      {error ? (
        <p className="banner warn" role="alert">
          {error}
        </p>
      ) : null}
      <main>
        <CapturePanel
          note={note}
          busy={busy}
          drafting={drafting}
          timeZone={timeZone}
          draft={draft}
          onNote={setNote}
          onDraft={onDraftNote}
          onDraftChange={(values) => setDraft((current) => (current ? { ...current, values } : current))}
          onAccept={onAccept}
          onDiscard={() => setDraft(null)}
        />
        <section className="panel" aria-label="Maintenance duties">
          <p className="panel-lead">
            Ordered by safety, then by how soon the job must be attended.
          </p>
          <div className="toolbar">
            <div className="filters" role="tablist" aria-label="Filter tasks">
              <FilterButton current={filter} value="open" count={openCount} onSelect={setFilter} />
              <FilterButton current={filter} value="done" count={doneCount} onSelect={setFilter} />
              <FilterButton current={filter} value="all" count={tasks.length} onSelect={setFilter} />
            </div>
            <div className="toolbar-side">
              {overdueCount > 0 ? <span className="overdue-count">{overdueCount} overdue</span> : null}
              <button className="button" type="button" disabled={busy || summarising} onClick={() => void onSummarise()}>
                {summarising ? "Summarising…" : "Summarise"}
              </button>
              <button className="button" type="button" onClick={openCreate}>
                {editor?.mode === "create" ? "Close form" : "New task"}
              </button>
            </div>
          </div>
          {editor ? (
            <TaskForm
              idPrefix="editor"
              heading={editor.mode === "create" ? "New task" : "Edit task"}
              values={editor.values}
              timeZone={timeZone}
              submitLabel={editor.mode === "create" ? "Add task" : "Save changes"}
              cancelLabel="Cancel"
              busy={busy}
              onChange={(values) => setEditor((current) => (current ? { ...current, values } : current))}
              onSubmit={onSaveEditor}
              onCancel={() => setEditor(null)}
            />
          ) : null}
          {summary ? (
            <section className="summary" aria-live="polite">
              <div className="summary-head">
                <h2>Shift summary</h2>
                <button className="text" type="button" onClick={() => setSummary(null)}>
                  Dismiss
                </button>
              </div>
              {summary.warning ? <p className="banner warn">{summary.warning}</p> : <p className="banner">Written by the model. Nothing was saved.</p>}
              <p>{summary.text}</p>
            </section>
          ) : null}
          {loading ? <p className="empty">Loading the shift…</p> : null}
          {!loading && visible.length === 0 ? (
            <p className="empty">
              {filter === "done"
                ? "Nothing closed yet."
                : filter === "all"
                  ? "The board is empty."
                  : "Nothing open this shift."}
            </p>
          ) : null}
          <TaskList
            tasks={visible}
            timeZone={timeZone}
            busy={busy}
            confirmDeleteId={confirmDeleteId}
            onToggle={onToggle}
            onEdit={openEdit}
            onDelete={onDelete}
          />
        </section>
      </main>
      <footer className="foot">
        <p>A draft stays off the board until you accept it.</p>
        <p>{captureLine(health)}</p>
      </footer>
    </div>
  );
}

function FilterButton({
  current,
  value,
  count,
  onSelect,
}: {
  current: Filter;
  value: Filter;
  count: number;
  onSelect: (value: Filter) => void;
}) {
  const label = value === "open" ? "Open" : value === "done" ? "Done" : "All";
  return (
    <button
      type="button"
      role="tab"
      aria-selected={current === value}
      className={current === value ? "filter on" : "filter"}
      onClick={() => onSelect(value)}
    >
      {label} <span>{count}</span>
    </button>
  );
}

function captureLine(health: Health | null): string {
  if (!health) return "Waiting for the desk API.";
  if (health.capture === "model") {
    const where = health.llm_provider === "openai" ? "External" : "Local";
    const model = health.llm_model ? ` · ${health.llm_model}` : "";
    return `${where}${model}. If it fails, drafts and the summary use the on-site rules.`;
  }
  if (health.llm_provider === "openai") {
    return "External model has no key. Drafts and the summary use the on-site rules.";
  }
  return "Model is off. Drafts and the summary use the on-site rules.";
}

function message(err: unknown): string {
  if (err instanceof ApiError || err instanceof Error) return err.message;
  return "Something went wrong.";
}
