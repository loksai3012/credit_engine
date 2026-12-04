import { useEffect, useState } from "react";
import { api, type Decision, type ModelInfo, type ModuleKey } from "./api";
import { ApplicantStudio } from "./ApplicantStudio";

type Experience = "classic" | "innovative";

const titles: Record<Experience, Record<ModuleKey, string>> = {
  classic: {
    observatory: "Credit decision desk",
    applicant: "Applicant assessment",
    models: "Model inventory",
    policy: "Decision policy simulator",
    explain: "Model factors",
    portfolio: "Decision register",
    governance: "Controls & governance",
    methodology: "Data & methodology",
  },
  innovative: {
    observatory: "Risk intelligence observatory",
    applicant: "Applicant signal lab",
    models: "Model intelligence lab",
    policy: "Policy stress laboratory",
    explain: "Coefficient inspection",
    portfolio: "Decision telemetry",
    governance: "Monitoring boundaries",
    methodology: "Data provenance",
  },
};

const defaultPolicyInputs = { probabilities: "0.12, 0.38, 0.76", approve: "0.25", reject: "0.65" };

function summarize(decisions: Decision[]) {
  const recommendations = decisions.reduce<Record<string, number>>((counts, decision) => {
    const key = decision.recommendation.toLowerCase();
    counts[key] = (counts[key] ?? 0) + 1;
    return counts;
  }, {});
  const bands = [0, 0, 0, 0, 0];
  for (const decision of decisions) {
    const band = Math.min(Math.floor(decision.prediction * bands.length), bands.length - 1);
    bands[band] += 1;
  }
  return {
    recommendations,
    bands,
    averageProbability: decisions.length
      ? decisions.reduce((total, item) => total + item.prediction, 0) / decisions.length
      : 0,
    expectedLossTotal: decisions.reduce((total, item) => total + item.expected_loss, 0),
  };
}

export function ModuleView({
  active,
  experience = "classic",
  onNavigate,
}: {
  active: ModuleKey;
  experience?: Experience;
  onNavigate?: (module: ModuleKey) => void;
}) {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const [mode, setMode] = useState("loading");
  const [status, setStatus] = useState("");
  const [explain, setExplain] = useState<{ method: string; warning: string; features: { feature: string; absolute_coefficient: number }[] } | null>(null);
  const [policyInputs, setPolicyInputs] = useState(defaultPolicyInputs);
  const [policyResult, setPolicyResult] = useState<Record<string, number> | null>(null);

  useEffect(() => {
    let alive = true;
    Promise.all([api.models(), api.decisions()])
      .then(([modelData, decisionData]) => {
        if (!alive) return;
        setModels(modelData.models);
        setDecisions(decisionData.decisions);
        setMode(modelData.data_mode);
      })
      .catch((error: unknown) => {
        if (alive) setStatus(error instanceof Error ? error.message : "Could not load API data.");
      });
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    if (active !== "explain") return;
    api.globalExplanation("application_only").then(setExplain).catch((error: unknown) => {
      setStatus(error instanceof Error ? error.message : "Explanation is unavailable.");
    });
  }, [active]);

  async function runPolicy() {
    setStatus("");
    const values = policyInputs.probabilities.split(",").map((value) => value.trim());
    const probabilities = values.map(Number);
    const approvalThreshold = Number(policyInputs.approve);
    const rejectionThreshold = Number(policyInputs.reject);
    if (!values.length || values.some((value) => !value) || probabilities.some((value) => !Number.isFinite(value) || value < 0 || value > 1)) {
      setStatus("Enter comma-separated event probabilities between 0 and 1.");
      return;
    }
    if (!Number.isFinite(approvalThreshold) || !Number.isFinite(rejectionThreshold)
      || approvalThreshold < 0 || approvalThreshold > 1 || rejectionThreshold < 0
      || rejectionThreshold > 1 || approvalThreshold > rejectionThreshold) {
      setStatus("Thresholds must satisfy 0 ≤ auto-approval ≤ rejection ≤ 1.");
      return;
    }
    try {
      const result = await api.policy({
        probabilities,
        approval_threshold: approvalThreshold,
        rejection_threshold: rejectionThreshold,
      });
      setPolicyResult(result);
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "Policy simulation failed.");
    }
  }

  const insight = summarize(decisions);
  const heading = titles[experience][active];

  return (
    <main className="module-content">
      <header className="page-heading">
        <p className="eyebrow">{experience === "classic" ? "AUREL / CREDIT RISK" : "AUREL / RISK SYSTEMS"} · {active.replace("-", " ")}</p>
        <h1>{heading}</h1>
      </header>
      {status && <p role="alert" className="error">{status}</p>}
      {active === "applicant" && <ApplicantStudio experience={experience} />}
      {active === "observatory" && (
        experience === "classic" ? (
          <div className="module-grid classic-dashboard">
            <article className="panel hero-panel classic-welcome">
              <p className="eyebrow">UNDERWRITING WORKSPACE</p>
              <h2>Assess applications with a clear audit trail.</h2>
              <p>{models.length} model bundle{models.length === 1 ? "" : "s"} available · {mode} data mode</p>
              {mode === "demo" && <strong className="demo-banner">SYNTHETIC DEMO — NOT FOR CREDIT DECISIONS</strong>}
              <button type="button" className="primary-action" onClick={() => onNavigate?.("applicant")}>Start an assessment</button>
            </article>
            <article className="panel metric-panel"><p className="eyebrow">RECENT RECORDS</p><strong className="large-number">{decisions.length}</strong><p>Latest saved decisions · maximum 20 records loaded</p></article>
            <article className="panel metric-panel"><p className="eyebrow">MEAN EVENT SCORE</p><strong className="large-number">{(insight.averageProbability * 100).toFixed(1)}%</strong><p>Descriptive average of saved scores, not portfolio default rate</p></article>
            <article className="panel metric-panel"><p className="eyebrow">ILLUSTRATIVE LOSS SUM</p><strong className="large-number">{insight.expectedLossTotal.toLocaleString(undefined, { maximumFractionDigits: 0 })}</strong><p>Recent-record expected-loss proxies; not realized or exposure-weighted loss</p></article>
            <article className="panel classic-queue"><p className="eyebrow">RECENT DECISION REGISTER</p><DecisionList decisions={decisions.slice(0, 5)} /></article>
            <article className="panel"><p className="eyebrow">PERFORMANCE EVIDENCE</p><h2>Not reported</h2><p>Discrimination, calibration, fairness, and outcome monitoring require eligible labelled evaluation data. No performance is inferred from individual decisions.</p></article>
          </div>
        ) : (
          <div className="innovative-dashboard">
            <section className="instrument-strip" aria-label="Recent decision telemetry">
              <article><span>RECORDS / 20</span><strong>{decisions.length.toString().padStart(2, "0")}</strong></article>
              <article><span>MEAN EVENT SCORE</span><strong>{(insight.averageProbability * 100).toFixed(1)}%</strong></article>
              <article><span>EXPECTED-LOSS PROXY SUM</span><strong>{insight.expectedLossTotal.toLocaleString(undefined, { maximumFractionDigits: 0 })}</strong></article>
              <article><span>MODEL BUNDLES</span><strong>{models.length.toString().padStart(2, "0")}</strong></article>
            </section>
            <section className="module-grid">
              <article className="panel hero-panel">
                <p className="eyebrow">SYSTEM / {mode.toUpperCase()}</p>
                <h2>{mode === "demo" ? "Synthetic environment active" : "Decision system status"}</h2>
                <p>{mode === "demo" ? "Scores are generated by explicitly synthetic demo models. Do not use for real lending." : "Home Credit TARGET is an event label; its outcome horizon is not verified."}</p>
                <button type="button" className="primary-action" onClick={() => onNavigate?.("applicant")}>Open signal lab ↗</button>
              </article>
              <article className="panel risk-distribution">
                <p className="eyebrow">SAVED-SCORE DISTRIBUTION / RECENT RECORDS</p>
                <h2>Event probability bands</h2>
                {insight.bands.map((count, index) => (
                  <div className="risk-band" key={index}>
                    <span>{index * 20}–{(index + 1) * 20}%</span>
                    <div><i style={{ width: `${decisions.length ? count / decisions.length * 100 : 0}%` }} /></div>
                    <strong>{count}</strong>
                  </div>
                ))}
                <small>Descriptive counts only; saved decisions are not a representative portfolio sample.</small>
              </article>
              <article className="panel recommendation-mix">
                <p className="eyebrow">POLICY OUTPUT MIX / RECENT RECORDS</p>
                <h2>Recorded recommendations</h2>
                {["approve", "review", "reject"].map((recommendation) => (
                  <p key={recommendation}><span>{recommendation}</span><strong>{insight.recommendations[recommendation] ?? 0}</strong></p>
                ))}
                <small>Recommendations reflect each model bundle's configured threshold.</small>
              </article>
              <article className="panel"><p className="eyebrow">EVIDENCE STATUS</p><h2>Outcomes unavailable</h2><p>Calibration, realized losses, fairness, and drift are not measured from this decision ledger.</p></article>
            </section>
          </div>
        )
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
          <p>Offline threshold simulation over the scores you provide. It reports counts and shares only; it does not estimate realized loss, eligibility, or approval performance.</p>
          <label>Event probabilities, comma separated<input value={policyInputs.probabilities} onChange={(event) => setPolicyInputs({ ...policyInputs, probabilities: event.target.value })} /></label>
          <div className="field-grid">
            <label>Auto-approval threshold<input type="number" min="0" max="1" step="0.01" value={policyInputs.approve} onChange={(event) => setPolicyInputs({ ...policyInputs, approve: event.target.value })} /></label>
            <label>Reject threshold<input type="number" min="0" max="1" step="0.01" value={policyInputs.reject} onChange={(event) => setPolicyInputs({ ...policyInputs, reject: event.target.value })} /></label>
          </div>
          <button onClick={runPolicy}>Simulate policy</button>
          {policyResult && (
            <div className="policy-result" aria-live="polite">
              <div><strong>{policyResult.applicants}</strong><span>applicants simulated</span></div>
              <div><strong>{policyResult.approve}</strong><span>auto-approve · {(policyResult.approval_rate * 100).toFixed(1)}%</span></div>
              <div><strong>{policyResult.manual_review}</strong><span>manual review · {(policyResult.review_rate * 100).toFixed(1)}%</span></div>
              <div><strong>{policyResult.reject}</strong><span>reject · {(policyResult.rejection_rate * 100).toFixed(1)}%</span></div>
              <div className="policy-bar" role="img" aria-label={`${(policyResult.approval_rate * 100).toFixed(1)}% approve, ${(policyResult.review_rate * 100).toFixed(1)}% review, ${(policyResult.rejection_rate * 100).toFixed(1)}% reject`}>
                <i className="approve" style={{ width: `${policyResult.approval_rate * 100}%` }} />
                <i className="review" style={{ width: `${policyResult.review_rate * 100}%` }} />
                <i className="reject" style={{ width: `${policyResult.rejection_rate * 100}%` }} />
              </div>
            </div>
          )}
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
          <h2>Persisted decision explorer</h2>
          <p>{decisions.length} most recent saved records. Aggregate summaries describe this limited decision ledger, not a representative portfolio sample.</p>
          <div className="portfolio-summary">
            <div><span>Mean event score</span><strong>{(insight.averageProbability * 100).toFixed(1)}%</strong></div>
            <div><span>Illustrative expected-loss sum</span><strong>{insight.expectedLossTotal.toLocaleString(undefined, { maximumFractionDigits: 2 })}</strong></div>
            <div><span>Approve / review / reject</span><strong>{insight.recommendations.approve ?? 0} / {insight.recommendations.review ?? 0} / {insight.recommendations.reject ?? 0}</strong></div>
          </div>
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
