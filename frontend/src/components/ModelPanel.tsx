import { useEffect, useState } from "react";
import { ApiError, getLlm, listLocalModels, saveLlm } from "../api";
import type { LlmChoice, LlmSettings } from "../types";

export function ModelPanel({ onChanged }: { onChanged: () => void }) {
  const [current, setCurrent] = useState<LlmSettings | null>(null);
  const [provider, setProvider] = useState<LlmChoice>("ollama");
  const [localModel, setLocalModel] = useState("llama3.2");
  const [localBase, setLocalBase] = useState("http://127.0.0.1:11434");
  const [externalModel, setExternalModel] = useState("gpt-4o-mini");
  const [externalBase, setExternalBase] = useState("https://api.openai.com/v1");
  const [apiKey, setApiKey] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let live = true;
    getLlm()
      .then((settings) => {
        if (!live) return;
        apply(settings);
        if (settings.provider === "ollama") void refreshModels();
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);

  function apply(settings: LlmSettings) {
    setCurrent(settings);
    setProvider(settings.provider);
    setLocalModel(settings.local_model);
    setLocalBase(settings.local_base_url);
    setExternalModel(settings.external_model);
    setExternalBase(settings.external_base_url);
    setApiKey("");
  }

  async function refreshModels() {
    try {
      const listed = await listLocalModels();
      setModels(listed.models);
    } catch {
      setModels([]);
    }
  }

  function choose(next: LlmChoice) {
    setProvider(next);
    setNote(null);
    if (next === "ollama") void refreshModels();
  }

  async function onSave() {
    setSaving(true);
    setNote(null);
    try {
      const saved = await saveLlm({
        provider,
        local_model: localModel.trim(),
        local_base_url: localBase.trim(),
        external_model: externalModel.trim(),
        external_base_url: externalBase.trim(),
        api_key: apiKey.trim() ? apiKey.trim() : null,
      });
      apply(saved);
      onChanged();
      setNote(savedNote(saved));
    } catch (err) {
      setNote(err instanceof ApiError || err instanceof Error ? err.message : "Could not save.");
    } finally {
      setSaving(false);
    }
  }

  const options = unique([localModel, ...models]);

  return (
    <section className="panel model-panel" aria-label="Model">
      <div className="panel-head">
        <h2>Model</h2>
        <p>{current ? choiceLabel(current) : "Loading…"}</p>
      </div>
      <div className="model-form">
          <div className="choice-row" role="radiogroup" aria-label="Where the model runs">
            <Choice current={provider} value="fallback" label="Rules" onChoose={choose} />
            <Choice current={provider} value="ollama" label="Local" onChoose={choose} />
            <Choice current={provider} value="openai" label="External" onChoose={choose} />
          </div>
          {provider === "ollama" ? (
            <>
              <label>
                Local model
                {options.length > 0 ? (
                  <select value={localModel} onChange={(event) => setLocalModel(event.target.value)}>
                    {options.map((name) => (
                      <option key={name} value={name}>
                        {name}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input value={localModel} onChange={(event) => setLocalModel(event.target.value)} />
                )}
              </label>
              <p className="hint">
                {models.length > 0
                  ? "Names from Ollama on this machine."
                  : "Ollama did not answer. Type the model name, or start Ollama and open this again."}
              </p>
              <label>
                Ollama address
                <input value={localBase} onChange={(event) => setLocalBase(event.target.value)} />
              </label>
            </>
          ) : null}
          {provider === "openai" ? (
            <>
              <label>
                External model
                <input
                  value={externalModel}
                  onChange={(event) => setExternalModel(event.target.value)}
                />
              </label>
              <label>
                Address
                <input
                  value={externalBase}
                  onChange={(event) => setExternalBase(event.target.value)}
                />
              </label>
              <label>
                API key
                <input
                  type="password"
                  autoComplete="off"
                  value={apiKey}
                  placeholder={current?.key_set ? "Saved for this session. Leave blank to keep it." : "Required"}
                  onChange={(event) => setApiKey(event.target.value)}
                />
              </label>
            </>
          ) : null}
          {provider === "fallback" ? (
            <p className="hint">Drafts and the shift summary stay on the desk. No network call.</p>
          ) : null}
          <div className="form-actions">
            <button className="button primary" type="button" disabled={saving} onClick={() => void onSave()}>
              {saving ? "Saving…" : "Use this model"}
            </button>
          </div>
          {note ? <p className="hint">{note}</p> : null}
      </div>
    </section>
  );
}

function Choice({
  current,
  value,
  label,
  onChoose,
}: {
  current: LlmChoice;
  value: LlmChoice;
  label: string;
  onChoose: (value: LlmChoice) => void;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={current === value}
      className={current === value ? "choice on" : "choice"}
      onClick={() => onChoose(value)}
    >
      {label}
    </button>
  );
}

function choiceLabel(settings: LlmSettings): string {
  if (settings.capture !== "model" && settings.provider === "fallback") return "Rules. No model call.";
  if (settings.provider === "openai") {
    const key = settings.key_set ? "" : " No key yet, so drafts use the rules.";
    return `External · ${settings.model ?? settings.external_model}.${key}`;
  }
  if (settings.capture !== "model") return "Rules. No model call.";
  return `Local · ${settings.model ?? settings.local_model}.`;
}

function savedNote(settings: LlmSettings): string {
  if (settings.provider === "openai" && !settings.key_set) {
    return "No API key yet. Drafts and the summary will use the rules until a key is set.";
  }
  return `Using ${choiceLabel(settings)}`;
}

function unique(values: string[]): string[] {
  const seen = new Set<string>();
  const names: string[] = [];
  for (const value of values) {
    const name = value.trim();
    if (!name || seen.has(name)) continue;
    seen.add(name);
    names.push(name);
  }
  return names;
}
