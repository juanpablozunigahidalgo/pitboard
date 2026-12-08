import { useEffect, useState } from "react";
import { Configure } from "./Configure";
import { Desk } from "./Desk";
import { Landing } from "./Landing";

function useHash(): string {
  const [hash, setHash] = useState(() => window.location.hash);
  useEffect(() => {
    const sync = () => setHash(window.location.hash);
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  return hash;
}

export function App() {
  const hash = useHash();
  const view = hash === "#desk" ? "desk" : hash === "#llm" ? "llm" : "case";

  useEffect(() => {
    if (view !== "case") return;
    const id = hash.replace("#", "");
    if (!id || id === "case") {
      window.scrollTo({ top: 0 });
      return;
    }
    document.getElementById(id)?.scrollIntoView();
  }, [view, hash]);

  if (view === "desk") return <Desk />;
  if (view === "llm") return <Configure />;
  return <Landing />;
}
