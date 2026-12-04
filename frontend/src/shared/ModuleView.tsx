import { useEffect, useState } from "react";
import { api, type Decision, type ModelInfo, type ModuleKey } from "./api";
import { ApplicantStudio } from "./ApplicantStudio";

const titles: Record<ModuleKey, string> = {
  observatory: "Risk observatory",
  applicant: "Applicant intelligence studio",
  models: "Model intelligence lab",
  policy: "Decision policy laboratory",
  explain: "Explainability studio",
  portfolio: "Portfolio explorer",
  governance: "Governance & monitoring",
  methodology: "Data provenance & methodology",
};

export function ModuleView({ active }: { active: ModuleKey }) {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [mode, setMode] = useState("loading");
  const [status, setStatus] = useState("");
  const [explain, setExplain] = useState<{ method: string; warning: string; features: { feature: string; absolute_coefficient: number }[] } | null>(null);
  const [policyInputs, setPolicyInputs] = useState({ probabilities: "0.12, 0.38, 0.76", approve: "0.25", reject: "0.65" });
  const [policyResult, setPolicyResult] = useState<Record<string, number> | null>(null);

  useEffect(() => {
    let alive = true;
    Promise.all([api.models(), api.decisions(), api.ready()])
      .then(([modelData, decisionData, readyData]) => {
        if (!alive) return;
        setModels(modelData.models);
        setDecisions(decisionData.decisions);
        setMode(readyData.data_mode);
      })
      .catch((error: unknown) => {
        if (alive) setStatus(error instanceof Error ? error.message : "Could not load API data.");
      });
    return () => { alive = false; };
  }, [active]);

  useEffect(() => {
    if (active !== "explain") return;
    api.globalExplanation("application_only").then(setExplain).catch((error: unknown) => {
      setStatus(error instanceof Error ? error.message : "Explanation is unavailable.");
    });
  }, [active]);

  async function runPolicy() {
    setStatus("");
    try {
      const probabilities = policyInputs.probabilities.split(",").map((value) => Number(value.trim()));
      const result = await api.policy({
        probabilities,
        approval_threshold: Number(policyInputs.approve),
        rejection_threshold: Number(policyInputs.reject),
      });
      setPolicyResult(result);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Policy simulation failed.");
    }
  }

  return (
    <main className="module-content">
      <header className="page-heading">
        <p className="eyebrow">AUREL / {active.replace("-", " ")}</p>
        <h1>{titles[active]}</h1>
      </header>
      {status && <p role="alert" className="error">{status}</p>}
      {active === "applicant" && <ApplicantStudio />}
      {active === "observatory" && (
        <div className="module-grid">
          <article className="panel hero-panel">
            <p className="eyebrow">SYSTEM STATUS</p><h2>{models.length ? `${models.length} model bundle${models.length === 1 ? "" : "s"} ready` : "Models not ready"}</h2>
            <p>Mode: <strong>{mode}</strong></p>
            {mode === "demo" && <strong className="demo-banner">SYNTHETIC DEMO DATA</strong>}
            <p>Home Credit TARGET is treated as an event label; its observation horizon is not verified.</p>
          </article>
          <article className="panel"><p className="eyebrow">DECISION HISTORY</p><strong className="large-number">{decisions.length}</strong><p>Saved individual assessments</p></article>
          <article className="panel"><p className="eyebrow">PORTFOLIO PERFORMANCE</p><h2>Not reported</h2><p>Requires a labelled, eligible evaluation population. No metrics are fabricated.</p></article>
          <article className="panel"><p className="eyebrow">RECENT ACTIVITY</p><DecisionList decisions={decisions.slice(0, 5)} /></article>
        </div>
      )}
      {active === "models" && (
        <div className="module-grid">
          {models.map((model) => <article className="panel model-card" key={model.name}>
            <p className="eyebrow">{String(model.metadata.training_mode ?? "unknown").toUpperCase()}</p>
            <h2>{model.name.replace("_", " ")}</h2>
            <p>{String(model.metadata.target ?? "Target definition unavailable")}</p>
            <p>Feature contract: {String(model.metadata.feature_count ?? "unknown")} features</p>
            {Object.keys(model.metrics).length ? <pre>{JSON.stringify(model.metrics, null, 2)}</pre> : <p>No evaluation metrics attached to this bundle.</p>}
          </article>)}
          <article className="panel"><h2>Experiment comparisons</h2><p>Only saved measured results are shown. Logistic Regression is the current implemented baseline.</p><p>External model families and feature ablations remain future work.</p></article>
        </div>
      )}
      {active === "policy" && (
        <section className="panel policy-lab">
          <p>Offline decision simulation only. It reports applicant counts, not exposure-weighted booked rates or realized losses.</p>
          <label>Event probabilities, comma separated<input value={policyInputs.probabilities} onChange={(event) => setPolicyInputs({ ...policyInputs, probabilities: event.target.value })} /></label>
          <div className="field-grid">
            <label>Auto-approval threshold<input type="number" min="0" max="1" step="0.01" value={policyInputs.approve} onChange={(event) => setPolicyInputs({ ...policyInputs, approve: event.target.value })} /></label>
            <label>Reject threshold<input type="number" min="0" max="1" step="0.01" value={policyInputs.reject} onChange={(event) => setPolicyInputs({ ...policyInputs, reject: event.target.value })} /></label>
          </div>
          <button onClick={runPolicy}>Simulate policy</button>
          {policyResult && <pre>{JSON.stringify(policyResult, null, 2)}</pre>}
        </section>
      )}
      {active === "explain" && (
        <section className="panel">
          <p className="eyebrow">GLOBAL MODEL INSPECTION</p>
          <h2>{explain?.method ?? "Loading explanation…"}</h2>
          <p>{explain?.warning}</p>
          <ol>{explain?.features.map((item) => <li key={item.feature}>{item.feature}<strong>{item.absolute_coefficient.toFixed(3)}</strong></li>)}</ol>
          <p>These are model coefficients, not SHAP values, causality, or legal adverse-action reasons.</p>
        </section>
      )}
      {active === "portfolio" && (
        <section className="panel">
          <h2>Persisted decision explorer</h2><p>Decision records are shown individually. They are not a representative portfolio sample.</p>
          <DecisionList decisions={decisions} />
        </section>
      )}
      {active === "governance" && (
        <div className="module-grid">
          <article className="panel"><h2>Readiness</h2><p>{mode} mode · {models.length} loaded model(s)</p></article>
          <article className="panel"><h2>Fairness / drift</h2><p>Not calculated from production traffic. PSI, KS drift, group disparities, and mature-outcome monitoring are not implemented.</p></article>
          <article className="panel"><h2>Operational use</h2><p>Educational decision support only. No automated real-world lending or regulatory use.</p></article>
        </div>
      )}
      {active === "methodology" && (
        <section className="panel methodology">
          <h2>Data and limitations</h2>
          <p>Home Credit Default Risk competition tables. The `TARGET` event is not asserted to represent a verified 12-month default horizon.</p>
          <h3>Model contracts</h3><p>Model B is application-only. Model A requires separately engineered historical aggregates; it is never filled from the short form.</p>
          <h3>Financial interpretation</h3><p>Illustrative expected loss = event probability × assumed LGD × requested credit amount as an EAD proxy. No IFRS 9 or CECL claim.</p>
          <h3>Evaluation protocol</h3><p>Applicant-level partitions reserve separate development, calibration, policy-validation, and locked test sets.</p>
          <h3>Privacy</h3><p>Decision history stores a decision ID and result, not raw submitted applicant features.</p>
        </section>
      )}
    </main>
  );
}

function DecisionList({ decisions }: { decisions: Decision[] }) {
  if (!decisions.length) return <p>No saved decisions yet.</p>;
  return <div className="decision-list">{decisions.map((decision) => (
    <article key={decision.decision_id}>
      <strong>{(decision.prediction * 100).toFixed(1)}% event probability</strong>
      <span>{decision.recommendation}</span>
      <span>Expected loss: {decision.expected_loss.toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>
      <small>{new Date(decision.created_at_utc).toLocaleString()} · {decision.data_mode}</small>
    </article>
  ))}</div>;
}
