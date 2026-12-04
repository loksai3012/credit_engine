import { Suspense, lazy, useEffect, useState } from "react";
import { ModuleView } from "../shared/ModuleView";
import { api, type Decision, type ModuleKey } from "../shared/api";
import "./innovative.css";

const RiskScene = lazy(() => import("./RiskScene").then((module) => ({ default: module.RiskScene })));

const modules: [ModuleKey, string][] = [
  ["observatory", "01 / Observatory"], ["applicant", "02 / Applicant"], ["models", "03 / Model lab"],
  ["policy", "04 / Policy lab"], ["explain", "05 / Explainability"], ["portfolio", "06 / Portfolio"],
  ["governance", "07 / Governance"], ["methodology", "08 / Methodology"],
];

export function InnovativeApp() {
  const [active, setActive] = useState<ModuleKey>("observatory");
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [systemStatus, setSystemStatus] = useState("CHECKING API");
  useEffect(() => {
    Promise.allSettled([api.ready(), api.decisions()])
      .then(([ready, ledger]) => {
        if (ledger.status === "fulfilled") setDecisions(ledger.value.decisions);
        if (ready.status === "fulfilled") setSystemStatus(`API READY / ${ready.value.data_mode.toUpperCase()}`);
        else setSystemStatus(ledger.status === "fulfilled" ? "API LIVE / MODEL NOT READY" : "API UNAVAILABLE");
      });
  }, []);
  return (
    <div className="innovative-shell">
      <aside className="innovative-rail">
        <a className="brand-mark" href="#" aria-label="AUREL home">A<span>U</span>REL</a>
        <p className="rail-caption">RISK INTELLIGENCE / 01</p>
        <nav aria-label="Main navigation">
          {modules.map(([key, title]) => <button key={key} className={active === key ? "selected" : ""} onClick={() => setActive(key)}>{title}</button>)}
        </nav>
        <p className="rail-footer">TARGET EVENT<br />NOT REGULATORY PD</p>
      </aside>
      <div className="innovative-main">
        <header className="innovative-topbar"><span>FINANCIAL INTELLIGENCE SYSTEM</span><span className="live-dot">{systemStatus}</span></header>
        {active === "observatory" && (
          <section className="scene-feature">
            <div className="scene-copy"><p className="eyebrow">DECISION FIELD / SAVED RECORDS</p><h2>Navigate<br />the risk surface.</h2><p>Each plotted point is a persisted assessment. No points are fabricated when the decision ledger is empty.</p><small>X: event probability · Y: illustrative expected loss · Z: record sequence</small></div>
            <Suspense fallback={<div className="scene-empty">Loading interactive risk surface…</div>}>
              <RiskScene decisions={decisions} />
            </Suspense>
          </section>
        )}
        <ModuleView active={active} experience="innovative" onNavigate={setActive} />
      </div>
    </div>
  );
}
