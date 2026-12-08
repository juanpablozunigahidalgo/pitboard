import { useEffect, useState } from "react";
import { getHealth } from "./api";
import { Header } from "./components/Header";
import { InstructionPanel } from "./components/InstructionPanel";
import { ModelPanel } from "./components/ModelPanel";
import type { Health } from "./types";

const FALLBACK_ZONE = "Australia/Perth";

export function Configure() {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => undefined);
  }, []);

  return (
    <div className="app">
      <Header
        siteName={health?.site_name ?? "North Ridge Open Pit"}
        timeZone={health?.site_timezone ?? FALLBACK_ZONE}
      />
      <main>
        <section className="panel config-lead">
          <p className="eyebrow">LLM configuration</p>
          <h2>Instruction and model</h2>
          <p>
            The instruction is the rule the model follows. The model is who reads it. A draft still
            waits for a person to accept it.
          </p>
          <a className="case-link" href="#desk">
            Back to the desk
          </a>
        </section>
        <InstructionPanel />
        <ModelPanel onChanged={() => getHealth().then(setHealth).catch(() => undefined)} />
      </main>
    </div>
  );
}
