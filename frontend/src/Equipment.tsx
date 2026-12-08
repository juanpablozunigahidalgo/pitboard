import { useEffect, useState } from "react";
import { ApiError, createAsset, deleteAsset, getHealth, listAssets, updateAsset } from "./api";
import { Header } from "./components/Header";
import { emptySpecs, type AssetSpecs, type FleetAsset } from "./types";

const FALLBACK_ZONE = "Australia/Perth";

type SpecForm = {
  year_manufactured: string;
  payload_tonnes: string;
  bucket_m3: string;
  gross_power_kw: string;
  empty_weight_kg: string;
  max_speed_kmh: string;
  fuel: string;
  drive: string;
  tire_or_undercarriage: string;
  notes: string;
};

type UnitForm = {
  id: string;
  model_name: string;
  kind: string;
  manufacturer: string;
  description: string;
  specs: SpecForm;
};

const emptyForm = (): UnitForm => ({
  id: "",
  model_name: "",
  kind: "Haul truck",
  manufacturer: "Caterpillar",
  description: "",
  specs: {
    year_manufactured: "",
    payload_tonnes: "",
    bucket_m3: "",
    gross_power_kw: "",
    empty_weight_kg: "",
    max_speed_kmh: "",
    fuel: "diesel",
    drive: "",
    tire_or_undercarriage: "",
    notes: "",
  },
});

function fromAsset(asset: FleetAsset): UnitForm {
  const s = asset.specs ?? emptySpecs();
  return {
    id: asset.id,
    model_name: asset.model_name,
    kind: asset.kind,
    manufacturer: asset.manufacturer,
    description: asset.description ?? "",
    specs: {
      year_manufactured: numStr(s.year_manufactured),
      payload_tonnes: numStr(s.payload_tonnes),
      bucket_m3: numStr(s.bucket_m3),
      gross_power_kw: numStr(s.gross_power_kw),
      empty_weight_kg: numStr(s.empty_weight_kg),
      max_speed_kmh: numStr(s.max_speed_kmh),
      fuel: s.fuel ?? "",
      drive: s.drive ?? "",
      tire_or_undercarriage: s.tire_or_undercarriage ?? "",
      notes: s.notes ?? "",
    },
  };
}

function toSpecs(form: SpecForm): AssetSpecs {
  return {
    year_manufactured: intOrNull(form.year_manufactured),
    payload_tonnes: numOrNull(form.payload_tonnes),
    bucket_m3: numOrNull(form.bucket_m3),
    gross_power_kw: numOrNull(form.gross_power_kw),
    empty_weight_kg: numOrNull(form.empty_weight_kg),
    max_speed_kmh: numOrNull(form.max_speed_kmh),
    fuel: form.fuel.trim() || null,
    drive: form.drive.trim() || null,
    tire_or_undercarriage: form.tire_or_undercarriage.trim() || null,
    notes: form.notes.trim() || null,
  };
}

export function Equipment() {
  const [timeZone, setTimeZone] = useState(FALLBACK_ZONE);
  const [siteName, setSiteName] = useState("North Ridge Open Pit");
  const [assets, setAssets] = useState<FleetAsset[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [form, setForm] = useState<UnitForm>(emptyForm());
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [site, fleet] = await Promise.all([getHealth(), listAssets()]);
        if (cancelled) return;
        setTimeZone(site.site_timezone);
        setSiteName(site.site_name);
        setAssets(fleet);
      } catch (err) {
        if (!cancelled) setError(message(err));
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
      setAssets(await listAssets());
    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }

  function startEdit(asset: FleetAsset) {
    setAdding(false);
    setEditing(asset.id);
    setForm(fromAsset(asset));
  }

  function startAdd() {
    setEditing(null);
    setAdding(true);
    setForm(emptyForm());
  }

  function cancelForm() {
    setEditing(null);
    setAdding(false);
    setForm(emptyForm());
  }

  function saveEdit() {
    if (!editing) return;
    void run(async () => {
      await updateAsset(editing, {
        model_name: form.model_name.trim(),
        kind: form.kind.trim(),
        manufacturer: form.manufacturer.trim(),
        description: form.description.trim() || null,
        specs: toSpecs(form.specs),
      });
      cancelForm();
    });
  }

  function saveAdd() {
    void run(async () => {
      await createAsset({
        id: form.id.trim(),
        model_name: form.model_name.trim(),
        kind: form.kind.trim(),
        manufacturer: form.manufacturer.trim(),
        description: form.description.trim() || null,
        specs: toSpecs(form.specs),
      });
      cancelForm();
    });
  }

  return (
    <div className="app">
      <Header siteName={siteName} timeZone={timeZone} />
      {error ? (
        <p className="banner warn" role="alert">
          {error}
        </p>
      ) : null}
      <main>
        <section className="panel" aria-label="Equipment register">
          <div className="panel-head fleet-head">
            <div>
              <h2>Equipment</h2>
              <p>
                Site numbers are OP + year + 4 digits (e.g. OP20203344). Same JSON sheet for every
                unit — haul truck, shovel, drill, grader, water cart.
              </p>
            </div>
            <div className="fleet-actions">
              <a className="button" href="#desk">
                Back to desk
              </a>
              <button className="button primary" type="button" onClick={startAdd} disabled={busy}>
                Add unit
              </button>
            </div>
          </div>

          {adding || editing ? (
            <UnitEditor
              form={form}
              busy={busy}
              isNew={adding}
              onChange={setForm}
              onSave={adding ? saveAdd : saveEdit}
              onCancel={cancelForm}
            />
          ) : null}

          <div className="equip-grid">
            {assets.map((asset) => (
              <article key={asset.id} className="equip-card">
                <header>
                  <div>
                    <h3>{asset.id}</h3>
                    <p>
                      {asset.manufacturer} · {asset.model_name}
                    </p>
                  </div>
                  <span className="equip-kind">{asset.kind}</span>
                </header>
                {asset.description ? <p className="equip-desc">{asset.description}</p> : null}
                <dl className="equip-specs">
                  <Spec label="Built" value={year(asset.specs.year_manufactured)} />
                  <Spec label="Payload" value={tonnes(asset.specs.payload_tonnes)} />
                  <Spec label="Bucket" value={cubic(asset.specs.bucket_m3)} />
                  <Spec label="Power" value={kw(asset.specs.gross_power_kw)} />
                  <Spec label="Empty wt" value={kg(asset.specs.empty_weight_kg)} />
                  <Spec label="Max speed" value={speed(asset.specs.max_speed_kmh)} />
                  <Spec label="Fuel" value={asset.specs.fuel} />
                  <Spec label="Drive" value={asset.specs.drive} />
                  <Spec label="Running gear" value={asset.specs.tire_or_undercarriage} />
                </dl>
                {asset.specs.notes ? <p className="equip-notes">{asset.specs.notes}</p> : null}
                <div className="form-actions">
                  <button className="button" type="button" disabled={busy} onClick={() => startEdit(asset)}>
                    Edit
                  </button>
                  <button
                    className="text"
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      void run(async () => {
                        await deleteAsset(asset.id);
                      })
                    }
                  >
                    Remove
                  </button>
                </div>
              </article>
            ))}
          </div>
          {assets.length === 0 ? <p className="empty">No units on the register yet.</p> : null}
        </section>
      </main>
    </div>
  );
}

function UnitEditor({
  form,
  busy,
  isNew,
  onChange,
  onSave,
  onCancel,
}: {
  form: UnitForm;
  busy: boolean;
  isNew: boolean;
  onChange: (value: UnitForm) => void;
  onSave: () => void;
  onCancel: () => void;
}) {
  function setField<K extends keyof UnitForm>(key: K, value: UnitForm[K]) {
    onChange({ ...form, [key]: value });
  }

  function setSpec<K extends keyof SpecForm>(key: K, value: SpecForm[K]) {
    onChange({ ...form, specs: { ...form.specs, [key]: value } });
  }

  return (
    <div className="editor equip-editor">
      <div className="editor-head">
        <h2>{isNew ? "Add unit" : `Edit ${form.id}`}</h2>
      </div>
      <div className="fields">
        {isNew ? (
          <label>
            Equipment number
            <input
              value={form.id}
              onChange={(e) => setField("id", e.target.value)}
              placeholder="OP20203344"
            />
          </label>
        ) : null}
        <label>
          Model
          <input value={form.model_name} onChange={(e) => setField("model_name", e.target.value)} />
        </label>
        <label>
          Manufacturer
          <input value={form.manufacturer} onChange={(e) => setField("manufacturer", e.target.value)} />
        </label>
        <label>
          Kind
          <input value={form.kind} onChange={(e) => setField("kind", e.target.value)} />
        </label>
        <label className="wide">
          Role on site
          <input value={form.description} onChange={(e) => setField("description", e.target.value)} />
        </label>
        <label>
          Year manufactured
          <input
            inputMode="numeric"
            value={form.specs.year_manufactured}
            onChange={(e) => setSpec("year_manufactured", e.target.value)}
            placeholder="2020"
          />
        </label>
        <label>
          Payload (t)
          <input
            inputMode="decimal"
            value={form.specs.payload_tonnes}
            onChange={(e) => setSpec("payload_tonnes", e.target.value)}
          />
        </label>
        <label>
          Bucket (m³)
          <input
            inputMode="decimal"
            value={form.specs.bucket_m3}
            onChange={(e) => setSpec("bucket_m3", e.target.value)}
          />
        </label>
        <label>
          Power (kW)
          <input
            inputMode="decimal"
            value={form.specs.gross_power_kw}
            onChange={(e) => setSpec("gross_power_kw", e.target.value)}
          />
        </label>
        <label>
          Empty weight (kg)
          <input
            inputMode="decimal"
            value={form.specs.empty_weight_kg}
            onChange={(e) => setSpec("empty_weight_kg", e.target.value)}
          />
        </label>
        <label>
          Max speed (km/h)
          <input
            inputMode="decimal"
            value={form.specs.max_speed_kmh}
            onChange={(e) => setSpec("max_speed_kmh", e.target.value)}
          />
        </label>
        <label>
          Fuel
          <input value={form.specs.fuel} onChange={(e) => setSpec("fuel", e.target.value)} />
        </label>
        <label>
          Drive
          <input value={form.specs.drive} onChange={(e) => setSpec("drive", e.target.value)} />
        </label>
        <label>
          Tires / tracks
          <input
            value={form.specs.tire_or_undercarriage}
            onChange={(e) => setSpec("tire_or_undercarriage", e.target.value)}
          />
        </label>
        <label className="wide">
          Spec notes
          <input value={form.specs.notes} onChange={(e) => setSpec("notes", e.target.value)} />
        </label>
      </div>
      <div className="form-actions">
        <button
          className="button primary"
          type="button"
          disabled={busy || !form.model_name.trim() || !form.kind.trim() || (isNew && !form.id.trim())}
          onClick={onSave}
        >
          {isNew ? "Add to fleet" : "Save unit"}
        </button>
        <button className="text" type="button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </div>
  );
}

function Spec({ label, value }: { label: string; value: string | null | undefined }) {
  if (!value) return null;
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function numStr(value: number | null | undefined): string {
  return value == null ? "" : String(value);
}

function numOrNull(value: string): number | null {
  const text = value.trim();
  if (!text) return null;
  const n = Number(text);
  return Number.isFinite(n) ? n : null;
}

function intOrNull(value: string): number | null {
  const n = numOrNull(value);
  return n == null ? null : Math.trunc(n);
}

function year(value: number | null | undefined): string | null {
  return value == null ? null : String(value);
}

function tonnes(value: number | null | undefined): string | null {
  return value == null ? null : `${value} t`;
}

function cubic(value: number | null | undefined): string | null {
  return value == null ? null : `${value} m³`;
}

function kw(value: number | null | undefined): string | null {
  return value == null ? null : `${value} kW`;
}

function kg(value: number | null | undefined): string | null {
  return value == null ? null : `${Math.round(value).toLocaleString("en-AU")} kg`;
}

function speed(value: number | null | undefined): string | null {
  return value == null ? null : `${value} km/h`;
}

function message(err: unknown): string {
  if (err instanceof ApiError || err instanceof Error) return err.message;
  return "Something went wrong.";
}
