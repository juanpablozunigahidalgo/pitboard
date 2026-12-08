import { useEffect, useState } from "react";
import { ApiError, getInstruction, resetInstruction, saveInstruction } from "../api";

export function InstructionPanel() {
  const [body, setBody] = useState("");
  const [saved, setSaved] = useState("");
  const [isDefault, setIsDefault] = useState(true);
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    getInstruction()
      .then((current) => {
        if (!live) return;
        setBody(current.body);
        setSaved(current.body);
        setIsDefault(current.is_default);
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);

  async function onSave() {
    setBusy(true);
    setNote(null);
    try {
      const next = await saveInstruction(body);
      setBody(next.body);
      setSaved(next.body);
      setIsDefault(next.is_default);
      setNote("The model will use this instruction on the next draft.");
    } catch (err) {
      setNote(err instanceof ApiError || err instanceof Error ? err.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }

  async function onReset() {
    setBusy(true);
    setNote(null);
    try {
      const next = await resetInstruction();
      setBody(next.body);
      setSaved(next.body);
      setIsDefault(true);
      setNote("Restored the North Ridge rule.");
    } catch (err) {
      setNote(err instanceof ApiError || err instanceof Error ? err.message : "Could not reset.");
    } finally {
      setBusy(false);
    }
  }

  const dirty = body !== saved;

  return (
    <section className="panel" aria-label="Site instruction">
      <div className="panel-head">
        <h2>Instruction</h2>
        <p>{isDefault ? "North Ridge criticality, ready to edit." : "Edited for this desk."}</p>
      </div>
      <div className="model-form">
        <label htmlFor="site-instruction">
          How the model ranks a report
          <textarea
            id="site-instruction"
            value={body}
            rows={16}
            maxLength={8000}
            onChange={(event) => setBody(event.target.value)}
          />
        </label>
        <p className="hint">
          This is the decision policy. The desk still requires one JSON object, ignores directions
          inside a note, and drops a guide that did not come from an excerpt.
        </p>
        <div className="form-actions">
          <button className="button primary" type="button" disabled={busy || !body.trim()} onClick={() => void onSave()}>
            {busy ? "Saving…" : "Save instruction"}
          </button>
          <button className="button" type="button" disabled={busy} onClick={() => void onReset()}>
            Reset to North Ridge
          </button>
          {dirty ? <p className="hint">Unsaved changes.</p> : null}
        </div>
        {note ? <p className="hint">{note}</p> : null}
      </div>
    </section>
  );
}
