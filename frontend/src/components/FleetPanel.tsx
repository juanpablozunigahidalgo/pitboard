import { useEffect, useMemo, useRef, useState } from "react";
import { isOverdue, PRIORITY_LABEL } from "../format";
import type { FleetAsset, Task } from "../types";

type UnitStatus = "clear" | "working" | "attention" | "alert";
type IconKind = "truck" | "shovel" | "drill" | "grader" | "water" | "machine";

interface Point {
  x: number;
  y: number;
}

interface Route {
  place: string;
  points: Point[];
  period: number;
}

interface RosterUnit {
  asset: FleetAsset;
  route: Route;
  status: UnitStatus;
  dutyTitle: string | null;
  modelTag: string;
  icon: IconKind;
  phase: number;
  hold: boolean;
  holdPoint: Point;
  holdPlace: string;
}

interface FleetPanelProps {
  assets: FleetAsset[];
  tasks: Task[];
}

const STATUS_LABEL: Record<UnitStatus, string> = {
  clear: "Clear",
  working: "On duty",
  attention: "Needs attend",
  alert: "Must attend · held",
};

export function FleetPanel({ assets, tasks }: FleetPanelProps) {
  const [selected, setSelected] = useState<string | null>(null);
  const [live, setLive] = useState(true);
  const pinRefs = useRef<Record<string, SVGGElement | null>>({});
  const roster = useMemo(() => buildRoster(assets, tasks), [assets, tasks]);

  const held = roster.filter((unit) => unit.hold).length;
  const moving = roster.length - held;
  const clear = roster.filter((unit) => unit.status === "clear").length;
  const active = roster.find((unit) => unit.asset.id === selected) ?? null;

  useEffect(() => {
    if (!live || roster.length === 0) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setLive(false);
      return;
    }

    let frame = 0;
    let lastPaint = 0;
    const started = performance.now();

    const tick = (now: number) => {
      if (now - lastPaint >= 120) {
        lastPaint = now;
        const clock = (now - started) / 1000;
        for (const unit of roster) {
          const node = pinRefs.current[unit.asset.id];
          if (!node) continue;
          const pose = poseFor(unit, clock);
          node.setAttribute("transform", `translate(${pose.x} ${pose.y})`);
        }
      }
      frame = window.requestAnimationFrame(tick);
    };

    frame = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(frame);
  }, [live, roster]);

  return (
    <section className="panel fleet-panel" aria-label="Pit map">
      <div className="panel-head fleet-head">
        <div>
          <h2>Pit map</h2>
          <p>
            Fake live sim on the site plan. Must-attend / live-risk units from the duty list stay
            put; the rest crawl the roads.
          </p>
        </div>
        <div className="fleet-actions">
          <button
            className={live ? "button primary" : "button"}
            type="button"
            aria-pressed={live}
            onClick={() => setLive((value) => !value)}
          >
            {live ? "Sim live" : "Sim paused"}
          </button>
          <a className="button" href="#equipment">
            Equipment register
          </a>
        </div>
      </div>

      <div className="pit-legend" aria-label="Status legend">
        <span className="flag alert">Held {held}</span>
        <span className="flag working">Moving {moving}</span>
        <span className="flag clear">Clear {clear}</span>
      </div>

      {roster.length === 0 ? (
        <p className="empty">
          No fleet loaded yet. Open the equipment register or refresh the desk.
        </p>
      ) : (
        <div className="pit-stage">
          <div className="pit-map-wrap">
            <img
              className="pit-map-bg"
              src="/pit-map.png"
              alt=""
              width={960}
              height={528}
              draggable={false}
            />
            <svg
              className="pit-svg overlay"
              viewBox="0 0 960 528"
              role="img"
              aria-label="Site plan with fleet simulation"
            >
              {live ? (
                <g className="pit-pulse" aria-hidden="true">
                  <circle cx="36" cy="28" r="5" fill="#166534" />
                  <text x="48" y="32" className="pit-live-text">
                    LIVE SIM
                  </text>
                </g>
              ) : null}

              {roster.map((unit) => {
                const pose = poseFor(unit, 0);
                return (
                  <g
                    key={unit.asset.id}
                    ref={(node) => {
                      pinRefs.current[unit.asset.id] = node;
                    }}
                    className={`pit-pin status-${unit.status}${selected === unit.asset.id ? " on" : ""}${unit.hold ? " held" : " moving"}`}
                    transform={`translate(${pose.x} ${pose.y})`}
                    role="button"
                    tabIndex={0}
                    aria-label={`${unit.asset.id}, ${unit.asset.model_name}, ${STATUS_LABEL[unit.status]}`}
                    onClick={() => setSelected(unit.asset.id)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        setSelected(unit.asset.id);
                      }
                    }}
                  >
                    <title>
                      {unit.asset.id} · {unit.asset.model_name} · {STATUS_LABEL[unit.status]}
                    </title>
                    <circle className="pin-halo" r="22" />
                    <MachineIcon kind={unit.icon} />
                    <g className="pin-flag" transform="translate(16 -26)">
                      <line x1="0" y1="8" x2="0" y2="26" stroke="#111" strokeWidth="1.6" />
                      <path className="flag-cloth" d="M0 8 L18 12 L0 16 Z" />
                    </g>
                    <text className="pin-model" x="0" y="28" textAnchor="middle">
                      {unit.modelTag}
                    </text>
                    <text className="pin-id" x="0" y="40" textAnchor="middle">
                      {unit.asset.id}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          <aside className="pit-card" aria-live="polite">
            {active ? (
              <>
                <p className={`flag ${active.status}`}>{STATUS_LABEL[active.status]}</p>
                <h3>{active.asset.id}</h3>
                <p className="pit-card-model">{active.asset.model_name}</p>
                <p className="pit-card-meta">
                  {active.asset.kind} · {active.hold ? active.holdPlace : active.route.place}
                </p>
                {active.dutyTitle ? (
                  <p className="pit-card-duty">
                    Duty list: {active.dutyTitle}
                    {active.hold ? " — held on map" : ""}
                  </p>
                ) : (
                  <p>No open must-attend duty. Free to move.</p>
                )}
                <p className="pit-card-coords">
                  {active.hold ? "Static — must attend / live risk" : "Moving on site roads"}
                  {live ? " · fake live" : " · paused"}
                </p>
              </>
            ) : (
              <>
                <h3>Duty list ↔ map</h3>
                <p>
                  Tap a machine. Must-attend and live-risk duties hold that unit. Clear units keep
                  rolling.
                </p>
              </>
            )}
          </aside>
        </div>
      )}
    </section>
  );
}

function poseFor(unit: RosterUnit, clock: number): Point {
  if (unit.hold) return unit.holdPoint;
  const period = unit.status === "attention" ? unit.route.period * 1.4 : unit.route.period;
  const t = (clock / period + unit.phase) % 1;
  return samplePath(unit.route.points, t);
}

function MachineIcon({ kind }: { kind: IconKind }) {
  if (kind === "truck") {
    return (
      <g className="machine-icon" transform="translate(-14 -10)">
        <rect x="0" y="6" width="20" height="10" rx="2" />
        <rect x="14" y="2" width="10" height="10" rx="1.5" />
        <circle cx="6" cy="17" r="3" />
        <circle cx="18" cy="17" r="3" />
      </g>
    );
  }
  if (kind === "shovel") {
    return (
      <g className="machine-icon" transform="translate(-12 -12)">
        <rect x="4" y="10" width="14" height="8" rx="1.5" />
        <path d="M18 12 L28 4 L30 8 L20 14 Z" />
        <circle cx="8" cy="20" r="3" />
        <circle cx="16" cy="20" r="3" />
      </g>
    );
  }
  if (kind === "drill") {
    return (
      <g className="machine-icon" transform="translate(-10 -14)">
        <rect x="4" y="10" width="12" height="8" rx="1.5" />
        <line x1="10" y1="10" x2="10" y2="0" stroke="#1f1a17" strokeWidth="2" />
        <line x1="7" y1="0" x2="13" y2="0" stroke="#1f1a17" strokeWidth="2" />
        <circle cx="8" cy="20" r="2.5" />
        <circle cx="14" cy="20" r="2.5" />
      </g>
    );
  }
  if (kind === "grader") {
    return (
      <g className="machine-icon" transform="translate(-14 -8)">
        <rect x="0" y="4" width="24" height="8" rx="2" />
        <path d="M6 12 L18 12 L20 16 L4 16 Z" />
        <circle cx="6" cy="16" r="2.5" />
        <circle cx="18" cy="16" r="2.5" />
      </g>
    );
  }
  if (kind === "water") {
    return (
      <g className="machine-icon" transform="translate(-14 -10)">
        <rect x="0" y="4" width="22" height="12" rx="3" />
        <path d="M4 10 H18" />
        <circle cx="6" cy="18" r="3" />
        <circle cx="16" cy="18" r="3" />
      </g>
    );
  }
  return (
    <g className="machine-icon" transform="translate(-8 -8)">
      <rect x="0" y="0" width="16" height="12" rx="2" />
      <circle cx="4" cy="14" r="2.5" />
      <circle cx="12" cy="14" r="2.5" />
    </g>
  );
}

function buildRoster(assets: FleetAsset[], tasks: Task[]): RosterUnit[] {
  return assets.map((asset, index) => {
    const open = tasksForUnit(asset, tasks).filter((task) => task.status === "open");
    const worst = [...open].sort(bySeverity)[0] ?? null;
    const status = statusFor(open, worst);
    const hold = mustHold(worst);
    const route = routeFor(asset, index);
    const parked = holdSpot(worst?.location, route);
    return {
      asset,
      route,
      status,
      dutyTitle: worst ? `${PRIORITY_LABEL[worst.priority]} · ${worst.title}` : null,
      modelTag: modelTag(asset),
      icon: iconFor(asset),
      phase: hashPhase(asset.id),
      hold,
      holdPoint: parked.point,
      holdPlace: parked.place,
    };
  });
}

function mustHold(task: Task | null): boolean {
  if (!task) return false;
  return task.priority === "critical" || task.safety === "live_risk";
}

function statusFor(open: Task[], worst: Task | null): UnitStatus {
  if (!worst) return "clear";
  if (mustHold(worst)) return "alert";
  if (worst.priority === "high" || open.some((task) => isOverdue(task))) return "attention";
  return "working";
}

function tasksForUnit(asset: FleetAsset, tasks: Task[]): Task[] {
  const aliases = unitAliases(asset);
  return tasks.filter((task) => {
    if (!task.asset) return false;
    return aliases.has(task.asset.trim().toUpperCase());
  });
}

function unitAliases(asset: FleetAsset): Set<string> {
  const set = new Set<string>([asset.id.toUpperCase()]);
  const model = asset.model_name.toUpperCase();
  const nick = model.replace(/^(CAT|KOMATSU|HITACHI|LIEBHERR)\s+/i, "").split(/\s+/)[0];
  if (nick) {
    set.add(nick);
    set.add(nick.split(/[-/]/)[0]);
  }
  if (/793F/.test(model)) set.add("793F");
  if (/930E/.test(model)) set.add("930E");
  if (/EX3600/.test(model)) {
    set.add("EX3600");
    set.add("SH-02");
  }
  if (/PC8000/.test(model)) set.add("PC8000");
  if (/16M/.test(model)) {
    set.add("16M");
    set.add("GR-04");
  }
  if (/WATER|777/.test(model) && /water/i.test(asset.kind)) {
    set.add("WT-7");
    set.add("WT-777");
  }
  if (/MD6420/.test(model)) set.add("MD6420");
  return set;
}

function modelTag(asset: FleetAsset): string {
  const raw = asset.model_name.replace(/^(Cat|Komatsu|Hitachi)\s+/i, "");
  return raw.length > 14 ? raw.slice(0, 14) : raw;
}

function iconFor(asset: FleetAsset): IconKind {
  const kind = asset.kind.toLowerCase();
  if (/water/.test(kind)) return "water";
  if (/grader/.test(kind)) return "grader";
  if (/drill/.test(kind)) return "drill";
  if (/shovel|excavator/.test(kind)) return "shovel";
  if (/truck|haul/.test(kind)) return "truck";
  return "machine";
}

function holdSpot(
  location: string | null | undefined,
  route: Route,
): { point: Point; place: string } {
  const text = (location ?? "").toLowerCase();
  if (/workshop|plant/.test(text)) {
    return { point: { x: 760, y: 90 }, place: "Process plant / workshop (held)" };
  }
  if (/park-?up/.test(text)) {
    return { point: { x: 500, y: 340 }, place: "Park-up (held)" };
  }
  if (/bench 4/.test(text)) {
    return { point: { x: 560, y: 210 }, place: "Bench 4 (held)" };
  }
  if (/bench 2/.test(text)) {
    return { point: { x: 580, y: 280 }, place: "Bench 2 (held)" };
  }
  if (/haul road/.test(text)) {
    return { point: { x: 420, y: 270 }, place: "Haul road (held)" };
  }
  return {
    point: route.points[0] ?? { x: 580, y: 280 },
    place: `${route.place} (held)`,
  };
}

function routeFor(asset: FleetAsset, index: number): Route {
  const text = `${asset.description ?? ""} ${asset.kind} ${asset.model_name}`.toLowerCase();

  if (/park-?up|primary ore|793f/.test(text)) {
    return {
      place: "Pit → stockpile",
      points: [
        { x: 560, y: 290 },
        { x: 620, y: 240 },
        { x: 700, y: 200 },
        { x: 640, y: 250 },
      ],
      period: 40,
    };
  }
  if (/north circuit/.test(text)) {
    return {
      place: "North circuit",
      points: [
        { x: 500, y: 210 },
        { x: 430, y: 200 },
        { x: 360, y: 230 },
        { x: 430, y: 250 },
      ],
      period: 36,
    };
  }
  if (/south ramp|waste|930e/.test(text)) {
    return {
      place: "Pit → north cell",
      points: [
        { x: 540, y: 310 },
        { x: 420, y: 290 },
        { x: 280, y: 260 },
        { x: 200, y: 240 },
        { x: 280, y: 260 },
        { x: 420, y: 290 },
      ],
      period: 48,
    };
  }
  if (/west face|ex3600|excavator/.test(text)) {
    return {
      place: "West pit face",
      points: [
        { x: 520, y: 300 },
        { x: 500, y: 320 },
        { x: 515, y: 340 },
        { x: 535, y: 315 },
      ],
      period: 34,
    };
  }
  if (/bench 2|shovel|pc8000/.test(text)) {
    return {
      place: "Main pit bench",
      points: [
        { x: 580, y: 270 },
        { x: 600, y: 290 },
        { x: 575, y: 305 },
        { x: 555, y: 280 },
      ],
      period: 36,
    };
  }
  if (/bench 4|drill|md6420/.test(text)) {
    return {
      place: "Phase 1 / bench",
      points: [
        { x: 560, y: 200 },
        { x: 580, y: 215 },
        { x: 555, y: 230 },
        { x: 540, y: 210 },
      ],
      period: 38,
    };
  }
  if (/grader|windrow|16m/.test(text)) {
    return {
      place: "Plant haul road",
      points: [
        { x: 650, y: 160 },
        { x: 720, y: 130 },
        { x: 780, y: 110 },
        { x: 720, y: 140 },
      ],
      period: 42,
    };
  }
  if (/dust|water|haul road/.test(text)) {
    return {
      place: "Site roads",
      points: [
        { x: 480, y: 260 },
        { x: 560, y: 240 },
        { x: 640, y: 210 },
        { x: 700, y: 180 },
        { x: 640, y: 220 },
        { x: 560, y: 250 },
      ],
      period: 44,
    };
  }

  const angle = index * 0.85;
  const base = { x: 580 + Math.cos(angle) * 50, y: 280 + Math.sin(angle) * 35 };
  return {
    place: "Main open pit",
    points: [
      base,
      { x: base.x + 20, y: base.y + 8 },
      { x: base.x + 6, y: base.y + 18 },
      { x: base.x - 14, y: base.y + 6 },
    ],
    period: 32,
  };
}

function samplePath(points: Point[], t: number): Point {
  if (points.length === 0) return { x: 580, y: 280 };
  if (points.length === 1) return points[0];
  const lengths: number[] = [];
  let total = 0;
  for (let i = 0; i < points.length; i += 1) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    const len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
    lengths.push(len);
    total += len;
  }
  let remain = (((t % 1) + 1) % 1) * total;
  for (let i = 0; i < points.length; i += 1) {
    const len = lengths[i];
    if (remain <= len) {
      const u = remain / len;
      const a = points[i];
      const b = points[(i + 1) % points.length];
      return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u };
    }
    remain -= len;
  }
  return points[0];
}

function bySeverity(a: Task, b: Task): number {
  return severity(b) - severity(a);
}

function severity(task: Task): number {
  let score = 0;
  if (task.safety === "live_risk") score += 40;
  if (task.priority === "critical") score += 30;
  if (task.priority === "high") score += 20;
  if (isOverdue(task)) score += 15;
  if (task.safety === "high") score += 10;
  return score;
}

function hashPhase(id: string): number {
  let n = 0;
  for (let i = 0; i < id.length; i += 1) n = (n * 33 + id.charCodeAt(i)) % 997;
  return n / 997;
}
