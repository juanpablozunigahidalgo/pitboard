import { MACHINE_ROLE } from "./machines";

const FLEET = [
  {
    asset: "793F",
    duties: ["Brake inspection, pull to the left", "Wheel chocks at the park-up"],
  },
  {
    asset: "SH-02",
    duties: ["Hydraulic hose on the stick", "Bucket teeth before day shift"],
  },
  {
    asset: "WT-7",
    duties: ["Spray nozzles", "Refuel at the workshop"],
  },
  {
    asset: "GR-04",
    duties: ["Mouldboard edge wear", "Prestart walk-around"],
  },
] as const;

export function Landing() {
  return (
    <div className="case">
      <header className="case-bar">
        <a className="brand brand-link" href="#case">
          <span className="mark" aria-hidden="true">
            NR
          </span>
          <span>
            <span className="eyebrow">North Ridge</span>
            <span className="wordmark">Pitboard</span>
          </span>
        </a>
        <a className="button primary" href="#desk">
          Open the live desk
        </a>
      </header>

      <section className="hero">
        <p className="eyebrow">Open-pit maintenance</p>
        <h1>Each machine has a duty list. The radio does not.</h1>
        <p className="lede">
          At North Ridge, haul trucks, shovels, and support gear carry the shift. Maintenance is
          called in as a sentence and then lost between day shift and night shift. Pitboard puts
          that sentence on the right machine, with a priority and a label, and waits for a person
          to accept it.
        </p>
        <div className="hero-actions">
          <a className="button primary" href="#desk">
            Open the live desk
          </a>
          <a className="button" href="#how">
            How it is built
          </a>
        </div>
        <p className="hint">Fictional iron-ore pit in the Pilbara. One desk. No login.</p>
      </section>

      <section className="block" aria-labelledby="fleet-heading">
        <div className="block-head">
          <h2 id="fleet-heading">A duty list per machine</h2>
          <p>The live board is grouped the same way. Open work sits on the unit that owns it.</p>
        </div>
        <ul className="fleet">
          {FLEET.map((machine) => (
            <li key={machine.asset}>
              <p className="asset">{machine.asset}</p>
              <p className="role">{MACHINE_ROLE[machine.asset]}</p>
              <ul>
                {machine.duties.map((duty) => (
                  <li key={duty}>{duty}</li>
                ))}
              </ul>
            </li>
          ))}
        </ul>
      </section>

      <section className="block" aria-labelledby="model-heading">
        <div className="block-head">
          <h2 id="model-heading">The note becomes a labeled duty</h2>
          <p>
            The model does one job: read the sentence and propose priority, a label, the machine,
            and a due time. It does not close work, and it does not save anything.
          </p>
        </div>
        <div className="split">
          <figure>
            <figcaption>What the supervisor says</figcaption>
            <blockquote>
              Night shift, get the 793F on bench 3 looked at, brakes pulling left, before 6am,
              safety critical.
            </blockquote>
          </figure>
          <figure>
            <figcaption>What the desk proposes</figcaption>
            <dl className="draft-preview">
              <div>
                <dt>Machine</dt>
                <dd>793F · Haul truck</dd>
              </div>
              <div>
                <dt>Priority</dt>
                <dd>Critical</dd>
              </div>
              <div>
                <dt>Label</dt>
                <dd>Maintenance</dd>
              </div>
              <div>
                <dt>Place</dt>
                <dd>Bench 3</dd>
              </div>
              <div>
                <dt>Due</dt>
                <dd>06:00 site time</dd>
              </div>
            </dl>
          </figure>
        </div>
        <p className="fine">
          If the model is down or returns junk, the same screen still drafts from a few on-site
          rules and asks you to review it. Accept, edit, or discard. Only accept writes the duty.
        </p>
      </section>

      <section className="block" id="how" aria-labelledby="build-heading">
        <div className="block-head">
          <h2 id="build-heading">How this slice is built</h2>
          <p>Small on purpose. The boundaries are what you would keep if the pit asked for more.</p>
        </div>
        <ol className="build">
          <li>
            <h3>The desk</h3>
            <p>
              React. Add, edit, delete, and mark a duty done. Times show in the pit’s clock, not
              the laptop’s.
            </p>
          </li>
          <li>
            <h3>The API</h3>
            <p>
              FastAPI checks every field. Tasks live in SQLite behind one repository, so the routes
              never speak SQL.
            </p>
          </li>
          <li>
            <h3>The model</h3>
            <p>
              The desk has an editable site instruction: the criticality rule for a surface
              fleet. A call returns JSON: a ranked draft, or a short shift summary. Switch
              between a local model, an external host, or the rules. A bad answer, a timeout,
              or no key falls back.
            </p>
          </li>
        </ol>
      </section>

      <section className="closer">
        <h2>The shift is already on the board.</h2>
        <p>Seven open duties across four machines, including one overdue chock on the 793F.</p>
        <a className="button primary" href="#desk">
          Open the live desk
        </a>
      </section>
    </div>
  );
}
