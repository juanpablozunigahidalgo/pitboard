import { shiftName, siteStamp } from "../format";

interface HeaderProps {
  siteName: string;
  timeZone: string;
}

export function Header({ siteName, timeZone }: HeaderProps) {
  return (
    <header className="top">
      <div className="brand">
        <span className="mark" aria-hidden="true">
          NR
        </span>
        <div>
          <p className="eyebrow">Shift desk</p>
          <h1>Pitboard</h1>
        </div>
      </div>
      <div className="site">
        <p className="site-name">{siteName}</p>
        <p>
          {shiftName(timeZone)} · {siteStamp(timeZone)}
        </p>
        <p className="zone">{timeZone}</p>
      </div>
    </header>
  );
}
