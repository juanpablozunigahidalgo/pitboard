import { useEffect, useState } from "react";

interface HeaderProps {
  siteName: string;
  timeZone: string;
}

// Fictional North Ridge pit, Hamersley Range, Pilbara, Western Australia.
const PIT_LAT = "22.5800° S";
const PIT_LNG = "118.1200° E";

export function Header({ siteName, timeZone }: HeaderProps) {
  const onConfig = window.location.hash === "#llm";
  const clock = usePitClock(timeZone);
  return (
    <header className="top">
      <div className="brand">
        <span className="mark" aria-hidden="true">
          NR
        </span>
        <div>
          <p className="eyebrow">Maintenance desk</p>
          <h1>Pitboard</h1>
        </div>
      </div>
      <div className="site">
        <a className="button" href="#equipment">
          Equipment
        </a>
        <a className="button primary llm-config" href="#llm" aria-current={onConfig ? "page" : undefined}>
          LLM configuration
        </a>
        <div className="fix">
          <PitMap />
          <div className="fix-meta">
            <p className="site-name">{siteName}</p>
            <p className="coords">
              {PIT_LAT} · {PIT_LNG}
            </p>
            <p className="fix-time">
              <span className="live-dot" aria-hidden="true" />
              <time dateTime={clock.iso}>{clock.time}</time>
              <span>{clock.zone}</span>
            </p>
          </div>
        </div>
      </div>
    </header>
  );
}

function usePitClock(timeZone: string) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(id);
  }, []);
  const time = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).format(now);
  const iso = new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).format(now);
  return { time, iso, zone: timeZone === "Australia/Perth" ? "AWST" : timeZone };
}

function PitMap() {
  return (
    <div className="pit-map">
      <svg
        viewBox="0 0 160 112"
        role="img"
        aria-label="North Ridge open pit, Hamersley Range, Western Australia"
      >
        <defs>
          <linearGradient id="nr-ground" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#e4d3b4" />
            <stop offset="0.55" stopColor="#c4a574" />
            <stop offset="1" stopColor="#8d6844" />
          </linearGradient>
        </defs>
        <rect width="160" height="112" fill="url(#nr-ground)" />
        <path
          d="M0 28 C 36 18, 70 40, 110 22 S 150 34, 160 18"
          fill="none"
          stroke="#8d6b45"
          strokeOpacity="0.45"
        />
        <path
          d="M0 96 C 40 84, 78 108, 120 90 S 150 96, 160 82"
          fill="none"
          stroke="#8d6b45"
          strokeOpacity="0.35"
        />
        <ellipse cx="28" cy="22" rx="16" ry="7" fill="#7d8a68" opacity="0.45" />
        <ellipse cx="132" cy="24" rx="18" ry="6" fill="#6f7d5c" opacity="0.35" />
        <ellipse cx="78" cy="58" rx="48" ry="30" fill="#a87848" />
        <ellipse cx="80" cy="60" rx="34" ry="20" fill="#8a5e36" />
        <ellipse cx="82" cy="62" rx="20" ry="11" fill="#5c3b24" />
        <path
          d="M8 74 C 36 66, 58 82, 92 70 S 140 78, 160 60"
          fill="none"
          stroke="#f3eadb"
          strokeWidth="3.2"
          strokeLinecap="round"
        />
        <path
          d="M92 70 C 108 86, 126 96, 154 100"
          fill="none"
          stroke="#f3eadb"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
        <circle className="gps-ring" cx="82" cy="62" r="7" />
        <circle cx="82" cy="62" r="3.1" fill="#fffdf8" />
        <circle cx="82" cy="62" r="1.5" fill="#9f1239" />
        <path d="M146 14 V28" stroke="#1f1a17" strokeWidth="1.2" />
        <path d="M146 14 L142.5 20 H149.5 Z" fill="#1f1a17" />
        <text
          x="146"
          y="38"
          textAnchor="middle"
          fontSize="7"
          fill="#1f1a17"
          fontFamily="IBM Plex Sans, Segoe UI, sans-serif"
        >
          N
        </text>
      </svg>
    </div>
  );
}

