import type { FormEvent } from "react";
import { CATEGORY_LABEL, PRIORITY_LABEL } from "../format";
import type { Category, FormValues, Priority } from "../types";

const PRIORITIES = Object.keys(PRIORITY_LABEL) as Priority[];
const CATEGORIES = Object.keys(CATEGORY_LABEL) as Category[];

interface TaskFormProps {
  idPrefix: string;
  heading: string;
  values: FormValues;
  timeZone: string;
  submitLabel: string;
  cancelLabel: string;
  busy: boolean;
  banner?: string | null;
  bannerTone?: "calm" | "warn";
  onChange: (values: FormValues) => void;
  onSubmit: () => void;
  onCancel: () => void;
}

export function TaskForm({
  idPrefix,
  heading,
  values,
  timeZone,
  submitLabel,
  cancelLabel,
  busy,
  banner,
  bannerTone = "calm",
  onChange,
  onSubmit,
  onCancel,
}: TaskFormProps) {
  function set<K extends keyof FormValues>(key: K, value: FormValues[K]) {
    onChange({ ...values, [key]: value });
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <form className="editor" onSubmit={submit}>
      <div className="editor-head">
        <h2>{heading}</h2>
      </div>
      {banner ? <p className={bannerTone === "warn" ? "banner warn" : "banner"}>{banner}</p> : null}
      <div className="fields">
        <label className="wide" htmlFor={`${idPrefix}-title`}>
          Title
          <input
            id={`${idPrefix}-title`}
            value={values.title}
            maxLength={200}
            required
            onChange={(event) => set("title", event.target.value)}
          />
        </label>
        <label className="wide" htmlFor={`${idPrefix}-notes`}>
          Notes
          <textarea
            id={`${idPrefix}-notes`}
            value={values.notes}
            maxLength={4000}
            rows={3}
            onChange={(event) => set("notes", event.target.value)}
          />
        </label>
        <label htmlFor={`${idPrefix}-priority`}>
          Priority
          <select
            id={`${idPrefix}-priority`}
            value={values.priority}
            onChange={(event) => set("priority", event.target.value as Priority)}
          >
            {PRIORITIES.map((priority) => (
              <option key={priority} value={priority}>
                {PRIORITY_LABEL[priority]}
              </option>
            ))}
          </select>
        </label>
        <label htmlFor={`${idPrefix}-category`}>
          Category
          <select
            id={`${idPrefix}-category`}
            value={values.category}
            onChange={(event) => set("category", event.target.value as Category)}
          >
            {CATEGORIES.map((category) => (
              <option key={category} value={category}>
                {CATEGORY_LABEL[category]}
              </option>
            ))}
          </select>
        </label>
        <label htmlFor={`${idPrefix}-location`}>
          Location
          <input
            id={`${idPrefix}-location`}
            value={values.location}
            maxLength={120}
            onChange={(event) => set("location", event.target.value)}
          />
        </label>
        <label htmlFor={`${idPrefix}-asset`}>
          Asset
          <input
            id={`${idPrefix}-asset`}
            value={values.asset}
            maxLength={80}
            autoComplete="off"
            onChange={(event) => set("asset", event.target.value)}
          />
        </label>
        <label htmlFor={`${idPrefix}-due`}>
          Due ({timeZone})
          <input
            id={`${idPrefix}-due`}
            type="datetime-local"
            value={values.due_at}
            onChange={(event) => set("due_at", event.target.value)}
          />
        </label>
        <label className="checkline" htmlFor={`${idPrefix}-review`}>
          <input
            id={`${idPrefix}-review`}
            type="checkbox"
            checked={values.needs_review}
            onChange={(event) => set("needs_review", event.target.checked)}
          />
          Needs review
        </label>
      </div>
      <div className="form-actions">
        <button className="button primary" type="submit" disabled={busy}>
          {busy ? "Saving…" : submitLabel}
        </button>
        <button className="button" type="button" onClick={onCancel} disabled={busy}>
          {cancelLabel}
        </button>
      </div>
    </form>
  );
}
