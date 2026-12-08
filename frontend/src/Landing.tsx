const BOARD = [
  {
    registration: "OP20181201",
    model: "Cat 793F · Haul truck",
    duty: "Replace missing wheel chock",
    attend: "Must attend now",
  },
  {
    registration: "OP20191202",
    model: "Cat 793F · Haul truck",
    duty: "Engine fire — hold on north circuit",
    attend: "Must attend now",
  },
  {
    registration: "OP20160508",
    model: "Hitachi EX3600-6 · Excavator",
    duty: "Replace the hydraulic hose on the stick",
    attend: "High",
  },
  {
    registration: "OP20180930",
    model: "Cat 777 water cart",
    duty: "Clear blocked spray nozzles",
    attend: "Medium",
  },
] as const;

export function Landing() {
  return (
    <div className="land">
      <header className="land-bar">
        <a className="land-brand" href="#case">
          <span className="mark" aria-hidden="true">
            NR
          </span>
          <span className="land-word">Pitboard</span>
        </a>
        <nav className="land-nav" aria-label="Page">
          <a href="#product">Product</a>
          <a href="#problem">Problem</a>
          <a href="#radio">Radio</a>
          <a href="#board">Board</a>
          <a className="button primary" href="#desk">
            Open the live desk
          </a>
        </nav>
      </header>

      <section className="land-hero" aria-label="Pitboard">
        <div className="land-hero-stage" aria-hidden="true">
          <img src="/fleet-ops.jpg" alt="" width={1600} height={900} />
          <div className="land-hero-shade" />
        </div>
        <div className="land-hero-copy">
          <h1 className="land-title">Pitboard</h1>
          <p className="land-lede">
            An AI tool to automate maintenance from the mining operation.
          </p>
          <div className="land-hero-actions">
            <a className="button primary" href="#desk">
              Open the live desk
            </a>
            <a className="button ghost" href="#product">
              How it works
            </a>
          </div>
        </div>
      </section>

      <section className="land-section" id="product" aria-labelledby="product-heading">
        <p className="land-kicker">Artificial intelligence tool</p>
        <h2 id="product-heading">Automate maintenance from the operation</h2>
        <p className="land-support">
          Pitboard connects what happens in the pit to the maintenance board. The operator reports
          the failure; AI ranks, orders, and stages the work so the mine keeps moving.
        </p>
        <ul className="land-pains">
          <li>
            <h3>From the operation</h3>
            <p>
              The fault is captured in the moment — by radio or text — without waiting for someone
              to copy it into a notebook or a chat thread.
            </p>
          </li>
          <li>
            <h3>Automatic order</h3>
            <p>
              AI identifies the unit, classifies urgency, and drafts the duty for the desk. Less
              noise, more flow into maintenance.
            </p>
          </li>
          <li>
            <h3>Safety first</h3>
            <p>
              Anything that puts people or equipment at risk rises to the front. Safety is a pillar
              — it is never buried under lesser jobs.
            </p>
          </li>
        </ul>
      </section>

      <section className="land-section" id="problem" aria-labelledby="problem-heading">
        <p className="land-kicker">The problem</p>
        <h2 id="problem-heading">Operational faults must reach maintenance on their own</h2>
        <p className="land-support">
          Today reporting depends on memory, shift handovers, and paper. Pitboard transmits the
          fault automatically and orders the response — so the operation is optimised, and crews
          can be sent immediately when safety margins are at stake.
        </p>
        <ul className="land-pains">
          <li>
            <h3>Automatic transmission</h3>
            <p>
              The operator reports the mechanical failure. In the same act, AI carries it to the
              maintenance board — no middle steps that get lost.
            </p>
          </li>
          <li>
            <h3>Optimise the operation</h3>
            <p>
              AI orders priorities, units, and timing. Maintenance acts on what is critical first;
              the pit keeps running with less friction.
            </p>
          </li>
          <li>
            <h3>Immediate response</h3>
            <p>
              On live risk, correction is dispatched at once: wider safety margins, less exposure
              for people and fleet.
            </p>
          </li>
        </ul>
      </section>

      <section className="land-section land-radio" id="radio" aria-labelledby="radio-heading">
        <div className="land-section-copy">
          <p className="land-kicker">From radio to duty</p>
          <h2 id="radio-heading">The operator speaks. AI orders.</h2>
          <p className="land-support">
            Mic or keyboard. The desk asks only what it needs — OP number, risk — then leaves a
            duty ready to accept or auto-file.
          </p>
        </div>
        <div className="land-thread" aria-label="Example radio dialogue">
          <p className="bubble op">
            <span>Operator</span>
            Caterpillar truck with fire on the north circuit — brakes too. People may be on risk.
            Need it now.
          </p>
          <p className="bubble desk">
            <span>Desk</span>
            Sounds like Caterpillar — possible models: Cat 793F. Which company number (OP…)?
            OP20181201 (park-up); OP20191202 (north circuit).
          </p>
          <p className="bubble op">
            <span>Operator</span>
            The one ending with 02 — OP20191202.
          </p>
          <p className="bubble desk">
            <span>Desk</span>
            Duty ready. Must attend now · live risk · unit held on the pit map.
          </p>
        </div>
      </section>

      <section className="land-section" id="board" aria-labelledby="board-heading">
        <p className="land-kicker">Maintenance board</p>
        <h2 id="board-heading">Company number. Model. From now to later.</h2>
        <p className="land-support">
          Critical work first. Safety and live risk set the order — not the last radio message.
        </p>
        <ol className="land-board">
          {BOARD.map((row) => (
            <li key={row.registration + row.duty}>
              <p className="land-reg">{row.registration}</p>
              <p className="land-model">{row.model}</p>
              <p className="land-duty">{row.duty}</p>
              <p className={`land-attend ${row.attend === "Must attend now" ? "now" : ""}`}>
                {row.attend}
              </p>
            </li>
          ))}
        </ol>
      </section>

      <section className="land-section land-fleet" id="map" aria-labelledby="map-heading">
        <div className="land-section-copy">
          <p className="land-kicker">Live pit map</p>
          <h2 id="map-heading">If it must be attended now, the unit holds on the map.</h2>
          <p className="land-support">
            On the desk, the site plan shows the fleet moving. Live-risk and must-attend units stay
            put — tied to the same board.
          </p>
          <a className="button" href="#desk">
            Watch the map on the desk
          </a>
        </div>
        <figure className="land-fleet-frame">
          <img src="/pit-map.png" alt="North Ridge site plan used by the live pit map" />
          <figcaption>Site plan · held units stay put · moving units keep their beat</figcaption>
        </figure>
      </section>

      <section className="land-section" id="how" aria-labelledby="how-heading">
        <p className="land-kicker">How it works</p>
        <h2 id="how-heading">AI proposes. The desk accepts.</h2>
        <ol className="land-steps">
          <li>
            <h3>Report</h3>
            <p>The operator reports the mechanical failure — spoken or typed.</p>
          </li>
          <li>
            <h3>AI order</h3>
            <p>AI drafts the duty, ranks urgency, and points at the right unit.</p>
          </li>
          <li>
            <h3>Human gate</h3>
            <p>Review first or auto-file. Only accept writes the board.</p>
          </li>
          <li>
            <h3>Action</h3>
            <p>Maintenance sees the order; the map holds what puts the operation at risk.</p>
          </li>
        </ol>
      </section>

      <section className="land-closer">
        <h2>The shift is already running.</h2>
        <p>
          Open the live desk: radio, equipment register, pit map, and the board ordered from must
          attend now to later work — with safety at the front.
        </p>
        <a className="button primary" href="#desk">
          Open the live desk
        </a>
      </section>
    </div>
  );
}
