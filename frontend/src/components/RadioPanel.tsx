import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import type { FormValues, RadioTurn } from "../types";
import { TaskForm } from "./TaskForm";

interface DraftState {
  values: FormValues;
  warning: string | null;
  interpreter: "llm" | "fallback";
}

interface RadioPanelProps {
  note: string;
  review: boolean;
  busy: boolean;
  drafting: boolean;
  timeZone: string;
  turns: RadioTurn[];
  question: string | null;
  draft: DraftState | null;
  onNote: (value: string) => void;
  onReview: (value: boolean) => void;
  onSend: () => void;
  onDraftChange: (values: FormValues) => void;
  onAccept: () => void;
  onDiscard: () => void;
  onReset: () => void;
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
  resultIndex: number;
  results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal?: boolean }>;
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

export function RadioPanel({
  note,
  review,
  busy,
  drafting,
  timeZone,
  turns,
  question,
  draft,
  onNote,
  onReview,
  onSend,
  onDraftChange,
  onAccept,
  onDiscard,
  onReset,
}: RadioPanelProps) {
  const [listening, setListening] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const canSpeak = speechCtor() !== null;
  const noteRef = useRef(note);
  const sessionRef = useRef<SpeechSession | null>(null);
  const prefixRef = useRef("");
  const committedRef = useRef("");
  const threadRef = useRef<HTMLDivElement | null>(null);
  noteRef.current = note;
  const inDialogue = turns.length > 0;

  useEffect(() => {
    return () => sessionRef.current?.stop();
  }, []);

  useEffect(() => {
    threadRef.current?.scrollTo({ top: threadRef.current.scrollHeight });
  }, [turns]);

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      if (note.trim() && !busy) onSend();
    }
  }

  function stopListening() {
    const session = sessionRef.current;
    sessionRef.current = null;
    session?.stop();
    setListening(false);
  }

  function toggleSpeech() {
    if (listening) {
      stopListening();
      setVoiceNote("Listening stopped. Edit the text if needed, then Send.");
      return;
    }
    const Ctor = speechCtor();
    if (!Ctor) return;
    const session = new Ctor();
    session.lang = "en-AU";
    // Continuous + interim keeps the mic open for slower speakers.
    // Tap the mic again when finished — do not rely on silence cut-off.
    session.interimResults = true;
    session.continuous = true;
    prefixRef.current = noteRef.current.trim();
    committedRef.current = "";
    session.onresult = (event) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i]?.[0]?.transcript ?? "";
        if (event.results[i]?.isFinal) {
          committedRef.current = `${committedRef.current} ${piece}`.trim();
        } else {
          interim = `${interim} ${piece}`.trim();
        }
      }
      const spoken = [committedRef.current, interim].filter(Boolean).join(" ").trim();
      const prefix = prefixRef.current;
      onNote(prefix ? (spoken ? `${prefix} ${spoken}` : prefix) : spoken);
      setVoiceNote(
        interim
          ? "Listening… keep talking, tap mic when done."
          : "Listening… tap mic when done.",
      );
    };
    session.onerror = () => {
      if (sessionRef.current !== session) return;
      sessionRef.current = null;
      setListening(false);
      setVoiceNote("The microphone paused. Tap mic to continue, or type.");
    };
    session.onend = () => {
      // Browsers often end continuous sessions early; restart while armed.
      if (sessionRef.current !== session) return;
      try {
        session.start();
      } catch {
        sessionRef.current = null;
        setListening(false);
        setVoiceNote("Listening stopped. Tap mic to continue.");
      }
    };
    try {
      session.start();
      sessionRef.current = session;
      setListening(true);
      setVoiceNote("Listening… speak at your pace, tap mic when done.");
    } catch {
      setVoiceNote("The microphone did not start. Type the call.");
    }
  }

  const banner = draft
    ? draft.warning ?? "Drafted by the model. Check the four lines, then accept."
    : null;
  const placeholder = question
    ? "Answer the desk…"
    : "Brakes pulling left on OP20181201, Cat 793F, bench 3, safety critical.";

  return (
    <section className="panel radio-panel" aria-label="Radio desk">
      <div className="panel-head">
        <h2>Radio</h2>
        <p>
          Speak or type the call. Say Caterpillar, 793F, or the OP number — the desk proposes
          units and asks for the company number if it is unclear.
        </p>
      </div>

      <div className="mode-row" role="group" aria-label="Save mode">
        <button
          type="button"
          className={review ? "mode on" : "mode"}
          aria-pressed={review}
          onClick={() => onReview(true)}
          disabled={busy || inDialogue}
        >
          Review first
        </button>
        <button
          type="button"
          className={!review ? "mode on" : "mode"}
          aria-pressed={!review}
          onClick={() => onReview(false)}
          disabled={busy || inDialogue}
        >
          Auto-file
        </button>
      </div>

      {turns.length > 0 ? (
        <div className="radio-thread" ref={threadRef} aria-live="polite">
          {turns.map((turn, index) => (
            <p
              key={`${turn.role}-${index}`}
              className={turn.role === "desk" ? "bubble desk" : "bubble op"}
            >
              <span>{turn.role === "desk" ? "Desk" : "Operator"}</span>
              {turn.text}
            </p>
          ))}
        </div>
      ) : null}

      {!draft ? (
        <>
          <label className="wide" htmlFor="radio-note">
            <span className="sr-only">Radio call</span>
            <textarea
              id="radio-note"
              value={note}
              rows={3}
              maxLength={2000}
              aria-label="Radio call"
              placeholder={placeholder}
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
                aria-label={listening ? "Stop listening" : "Speak the call"}
                onClick={toggleSpeech}
                disabled={busy}
              >
                <MicIcon />
              </button>
            ) : null}
            <button
              className="button primary"
              type="button"
              onClick={onSend}
              disabled={busy || !note.trim()}
            >
              {drafting ? "Listening…" : question ? "Reply" : "Send"}
            </button>
            {inDialogue ? (
              <button className="text" type="button" onClick={onReset} disabled={busy}>
                Clear call
              </button>
            ) : null}
            <p className="hint">{voiceNote ?? "Ctrl+Enter"}</p>
          </div>
        </>
      ) : null}

      {draft ? (
        <TaskForm
          idPrefix="draft"
          heading="Review duty"
          values={draft.values}
          timeZone={timeZone}
          submitLabel="Accept duty"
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
