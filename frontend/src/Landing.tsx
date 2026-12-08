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
        <h1>AI automated live maintenance</h1>
        <p className="lede">
          Translate operator maintenance requests into automated maintenance procedures. Let AI do
          the maintenance planning work. No time loss. Increase productivity. Bring safety to the
          operations.
        </p>
        <div className="hero-actions">
          <a className="button primary" href="#desk">
            Open the live desk
          </a>
          <a className="button" href="#how">
            How it is built
          </a>
        </div>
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
          <h2 id="build-heading">How it is built</h2>
          <p>Operator report in, ranked duty out. The model proposes. A person accepts.</p>
        </div>
        <div className="logic" role="img" aria-label="Logic diagram of Pitboard and the LLM">
          <div className="logic-row">
            <article className="logic-node">
              <p className="logic-kicker">1 · Desk</p>
              <h3>Operator input</h3>
              <p>Time, machine, description, safety. Typed or spoken.</p>
            </article>
            <span className="logic-arrow" aria-hidden="true" />
            <article className="logic-node">
              <p className="logic-kicker">2 · Process</p>
              <h3>Capture API</h3>
              <p>FastAPI wraps the note as data. Nothing is saved yet.</p>
            </article>
          </div>
          <div className="logic-row logic-branch">
            <article className="logic-node accent">
              <p className="logic-kicker">3a · LLM</p>
              <h3>Local or external model</h3>
              <p>
                Site instruction + fixed prompt. Returns JSON: title, criticality, safety, machine,
                due time.
              </p>
            </article>
            <article className="logic-node">
              <p className="logic-kicker">3b · Fallback</p>
              <h3>On-site rules</h3>
              <p>Used when the model is off, slow, or returns junk. Same draft shape.</p>
            </article>
          </div>
          <div className="logic-join" aria-hidden="true" />
          <div className="logic-row">
            <article className="logic-node">
              <p className="logic-kicker">4 · Confirm</p>
              <h3>Review draft</h3>
              <p>Edit ranks and fields. Accept, or discard. The model cannot write the board.</p>
            </article>
            <span className="logic-arrow" aria-hidden="true" />
            <article className="logic-node">
              <p className="logic-kicker">5 · Board</p>
              <h3>Duty list</h3>
              <p>SQLite locally, Postgres on Render. Sorted by live risk, then must-attend-now.</p>
            </article>
            <span className="logic-arrow" aria-hidden="true" />
            <article className="logic-node">
              <p className="logic-kicker">6 · Summary</p>
              <h3>Shift summary</h3>
              <p>Same LLM path over open or done work. Read-only. Does not change duties.</p>
            </article>
          </div>
          <p className="logic-note">
            LLM configuration holds the site instruction and the model choice. The parser is the
            safety boundary: bad JSON falls back to rules.
          </p>
        </div>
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
