import { useEffect, useState } from "react";
import {
  ApiError,
  createTask,
  deleteTask,
  getHealth,
  listAssets,
  listTasks,
  replyRadio,
  startRadio,
  summariseShift,
  updateTask,
} from "./api";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { FleetPanel } from "./components/FleetPanel";
import { Header } from "./components/Header";
import { RadioPanel } from "./components/RadioPanel";
import { TaskForm } from "./components/TaskForm";
import { TaskList } from "./components/TaskList";
import { emptyForm, fromTask, toCreate, toPatch } from "./form";
import { isOverdue } from "./format";
import type { FleetAsset, FormValues, Health, RadioTurn, ShiftSummary, Task } from "./types";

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
  const [assets, setAssets] = useState<FleetAsset[]>([]);
  const [filter, setFilter] = useState<Filter>("open");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const [note, setNote] = useState("");
  const [review, setReview] = useState(true);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [turns, setTurns] = useState<RadioTurn[]>([]);
  const [question, setQuestion] = useState<string | null>(null);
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
      const errors: string[] = [];
      try {
        const site = await getHealth();
        if (!cancelled) setHealth(site);
      } catch (err) {
        errors.push(message(err));
      }
      try {
        const data = await listTasks();
        if (!cancelled) setTasks(data);
      } catch (err) {
        errors.push(message(err));
      }
      try {
        const fleet = await listAssets();
        if (!cancelled) setAssets(fleet);
      } catch (err) {
        errors.push(message(err));
      }
      if (!cancelled) {
        if (errors.length) setError(errors[0] ?? null);
        setLoading(false);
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
    const [data, fleet] = await Promise.all([listTasks(), listAssets()]);
    setTasks(data);
    setAssets(fleet);
  }

  function clearRadio() {
    setSessionId(null);
    setTurns([]);
    setQuestion(null);
    setNote("");
    setDraft(null);
  }

  function applyRadio(result: Awaited<ReturnType<typeof startRadio>>) {
    setSessionId(result.session_id);
    setTurns(result.turns);
    setQuestion(result.question);
    setNote("");
    if (result.status === "asking") {
      setDraft(null);
      return;
    }
    if (result.status === "saved") {
      clearRadio();
      setFilter("open");
      return;
    }
    if (result.status === "ready" && result.draft) {
      setEditor(null);
      setConfirmDeleteId(null);
      setDraft({
        values: fromTask(result.draft, timeZone),
        warning: result.warning,
        interpreter: result.interpreter === "llm" ? "llm" : "fallback",
      });
    }
  }

  function onSendRadio() {
    void run(async () => {
      setDrafting(true);
      try {
        const result = sessionId
          ? await replyRadio(sessionId, note)
          : await startRadio(note, review);
        applyRadio(result);
        if (result.status === "saved") {
          await reload();
        }
      } finally {
        setDrafting(false);
      }
    });
  }

  function onAccept() {
    if (!draft || !draft.values.title.trim()) {
      setError("A duty needs a title.");
      return;
    }
    void run(async () => {
      await createTask(toCreate(draft.values));
      clearRadio();
      setFilter("open");
      await reload();
    });
  }

  function onSaveEditor() {
    if (!editor || !editor.values.title.trim()) {
      setError("A duty needs a title.");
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
        <RadioPanel
          note={note}
          review={review}
          busy={busy}
          drafting={drafting}
          timeZone={timeZone}
          turns={turns}
          question={question}
          draft={draft}
          onNote={setNote}
          onReview={setReview}
          onSend={onSendRadio}
          onDraftChange={(values) => setDraft((current) => (current ? { ...current, values } : current))}
          onAccept={onAccept}
          onDiscard={clearRadio}
          onReset={clearRadio}
        />
        <ErrorBoundary label="Pit map">
          <FleetPanel assets={assets} tasks={tasks} />
        </ErrorBoundary>
        <section className="panel" aria-label="Maintenance duties">
          <p className="panel-lead">
            Company number, then model. Duties run from must-attend-now to later work.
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
                {editor?.mode === "create" ? "Close form" : "New duty"}
              </button>
            </div>
          </div>
          {editor ? (
            <TaskForm
              idPrefix="editor"
              heading={editor.mode === "create" ? "New duty" : "Edit duty"}
              values={editor.values}
              timeZone={timeZone}
              submitLabel={editor.mode === "create" ? "Add duty" : "Save changes"}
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
            fleet={assets}
            onToggle={onToggle}
            onEdit={openEdit}
            onDelete={onDelete}
          />
        </section>
      </main>
      <footer className="foot">
        <p>Review first keeps the duty off the board until you accept it. Auto-file saves after the call.</p>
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
