import { useEffect, useState } from "react";
import { ModuleView } from "../shared/ModuleView";
import { api, type Decision, type ModuleKey } from "../shared/api";
import "./classic.css";

const modules: [ModuleKey, string][] = [
  ["observatory", "Overview"], ["applicant", "Applicant assessment"], ["models", "Model comparison"],
  ["policy", "Policy simulator"], ["explain", "Model explanation"], ["portfolio", "Decision history"],
  ["governance", "Governance"], ["methodology", "Data & methodology"],
];

export function ClassicApp() {
  const [active, setActive] = useState<ModuleKey>("observatory");
  const [status, setStatus] = useState("Checking API…");
  const [decisions, setDecisions] = useState<Decision[]>([]);
  useEffect(() => {
    Promise.all([api.ready(), api.decisions()])
      .then(([ready, ledger]) => {
        setStatus(ready.status === "ready" ? `API ready · ${ready.data_mode}` : "API live · model not ready");
        setDecisions(ledger.decisions);
      })
      .catch(() => setStatus("API unavailable · check backend at 127.0.0.1:8000"));
  }, [active]);
  return (
    <div className="classic-shell">
      <header className="classic-header">
        <a className="classic-brand" href="#"><span>AUREL</span><small>Credit risk intelligence</small></a>
        <div className="classic-status"><i />{status}{status.includes("demo") && <b>SYNTHETIC DEMO</b>}</div>
      </header>
      <div className="classic-layout">
        <nav className="classic-nav" aria-label="Application sections">
          <p>WORKSPACE</p>
          {modules.map(([key, title]) => <button key={key} aria-current={active === key ? "page" : undefined} onClick={() => setActive(key)}>{title}</button>)}
          <div className="classic-ledger-count"><span>Saved decisions</span><strong>{decisions.length}</strong></div>
        </nav>
        <ModuleView active={active} />
      </div>
    </div>
  );
}
