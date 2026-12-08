import type { KeyboardEvent } from "react";
import type { FormValues } from "../types";
import { TaskForm } from "./TaskForm";

interface DraftState {
  values: FormValues;
  warning: string | null;
  interpreter: "llm" | "fallback";
}

interface CapturePanelProps {
  note: string;
  busy: boolean;
  drafting: boolean;
  timeZone: string;
  draft: DraftState | null;
  onNote: (value: string) => void;
  onDraft: () => void;
  onDraftChange: (values: FormValues) => void;
  onAccept: () => void;
  onDiscard: () => void;
}

export function CapturePanel({
  note,
  busy,
  drafting,
  timeZone,
  draft,
  onNote,
  onDraft,
  onDraftChange,
  onAccept,
  onDiscard,
}: CapturePanelProps) {
  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      if (note.trim() && !busy) onDraft();
    }
  }

  const banner = draft
    ? draft.warning ?? "Drafted by the model. Check the fields, then accept."
    : null;

  return (
    <section className="panel" aria-label="Capture a note">
      <div className="panel-head">
        <h2>From the radio</h2>
        <p>Turn a note into a task. Nothing is saved until you accept it.</p>
      </div>
      <label className="wide" htmlFor="radio-note">
        Shift note
        <textarea
          id="radio-note"
          value={note}
          rows={3}
          maxLength={2000}
          placeholder="Night shift — 793F on bench 3, brakes pulling left, before 6am, safety critical"
          onChange={(event) => onNote(event.target.value)}
          onKeyDown={onKeyDown}
        />
      </label>
      <div className="form-actions">
        <button className="button primary" type="button" onClick={onDraft} disabled={busy || !note.trim()}>
          {drafting ? "Drafting…" : "Draft task"}
        </button>
        <p className="hint">Ctrl+Enter</p>
      </div>
      {draft ? (
        <TaskForm
          idPrefix="draft"
          heading="Review draft"
          values={draft.values}
          timeZone={timeZone}
          submitLabel="Accept task"
          cancelLabel="Discard"
          busy={busy}
          banner={banner}
          bannerTone={draft.interpreter === "fallback" ? "warn" : "calm"}
          onChange={onDraftChange}
          onSubmit={onAccept}
          onCancel={onDiscard}
        />
      ) : null}
    </section>
  );
}
