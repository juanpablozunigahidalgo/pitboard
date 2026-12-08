import { useEffect, useRef, useState, type KeyboardEvent } from "react";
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

interface SpeechSession {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: ((event: SpeechResultEvent) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

interface SpeechResultEvent {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
}

type SpeechCtor = new () => SpeechSession;

function MicIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
      <path
        fill="currentColor"
        d="M12 14.2a3.2 3.2 0 0 0 3.2-3.2V6.2a3.2 3.2 0 1 0-6.4 0v4.8a3.2 3.2 0 0 0 3.2 3.2z"
      />
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        d="M6.4 11.2a5.6 5.6 0 0 0 11.2 0M12 16.8V20.2M8.4 20.2h7.2"
      />
    </svg>
  );
}

function speechCtor(): SpeechCtor | null {
  const host = window as Window & {
    SpeechRecognition?: SpeechCtor;
    webkitSpeechRecognition?: SpeechCtor;
  };
  return host.SpeechRecognition ?? host.webkitSpeechRecognition ?? null;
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
  const [listening, setListening] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const canSpeak = speechCtor() !== null;
  const noteRef = useRef(note);
  const sessionRef = useRef<SpeechSession | null>(null);
  noteRef.current = note;

  useEffect(() => {
    return () => sessionRef.current?.stop();
  }, []);

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      if (note.trim() && !busy) onDraft();
    }
  }

  function stopListening() {
    sessionRef.current?.stop();
    sessionRef.current = null;
    setListening(false);
  }

  function toggleSpeech() {
    if (listening) {
      stopListening();
      return;
    }
    const Ctor = speechCtor();
    if (!Ctor) return;
    const session = new Ctor();
    session.lang = "en-AU";
    session.interimResults = false;
    session.continuous = false;
    session.onresult = (event) => {
      const heard = event.results[0]?.[0]?.transcript.trim();
      if (!heard) return;
      const current = noteRef.current.trim();
      onNote(current ? `${current} ${heard}` : heard);
      setVoiceNote(null);
    };
    session.onerror = () => {
      setListening(false);
      setVoiceNote("The microphone did not start. Type the note.");
    };
    session.onend = () => {
      sessionRef.current = null;
      setListening(false);
    };
    try {
      session.start();
      sessionRef.current = session;
      setListening(true);
      setVoiceNote(null);
    } catch {
      setVoiceNote("The microphone did not start. Type the note.");
    }
  }

  const banner = draft
    ? draft.warning ?? "Drafted by the model. Check the four lines, then accept."
    : null;

  return (
    <section className="panel" aria-label="Operator input">
      <div className="panel-head">
        <h2>Operator input</h2>
        <p>Maintenance report input</p>
        <p className="report-guide" aria-label="What to include">
          <span>Time</span>
          <span>Machine number</span>
          <span>Description</span>
          <span>Safety concerns</span>
        </p>
      </div>
      <label className="wide" htmlFor="radio-note">
        <span className="sr-only">Maintenance report</span>
        <textarea
          id="radio-note"
          value={note}
          rows={3}
          maxLength={2000}
          aria-label="Maintenance report"
          placeholder="Before 6am. 793F. Brakes pulling left on bench 3. Safety critical."
          onChange={(event) => {
            onNote(event.target.value);
            setVoiceNote(null);
          }}
          onKeyDown={onKeyDown}
        />
      </label>
      <div className="form-actions">
        {canSpeak ? (
          <button
            className={listening ? "button icon-button listening" : "button icon-button"}
            type="button"
            aria-pressed={listening}
            aria-label={listening ? "Stop listening" : "Speak the report"}
            onClick={toggleSpeech}
            disabled={busy}
          >
            <MicIcon />
          </button>
        ) : null}
        <button className="button primary" type="button" onClick={onDraft} disabled={busy || !note.trim()}>
          {drafting ? "Processing…" : "Process"}
        </button>
        <p className="hint">{voiceNote ?? "Ctrl+Enter"}</p>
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
