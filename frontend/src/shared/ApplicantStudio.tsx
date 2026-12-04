import { useState, type FormEvent } from "react";
import { api, type ScoreResult } from "./api";

type Experience = "classic" | "innovative";

const numericFields = [
  ["AMT_INCOME_TOTAL", "Annual income", true],
  ["AMT_CREDIT", "Requested credit", true],
  ["AMT_ANNUITY", "Annuity", false],
  ["AMT_GOODS_PRICE", "Goods price", false],
  ["CNT_CHILDREN", "Number of children", false],
  ["DAYS_BIRTH", "Age in days", false],
  ["DAYS_EMPLOYED", "Employment days", false],
  ["DAYS_REGISTRATION", "Registration days", false],
  ["DAYS_ID_PUBLISH", "ID publication days", false],
  ["OWN_CAR_AGE", "Car age", false],
  ["REGION_POPULATION_RELATIVE", "Region population ratio", false],
  ["EXT_SOURCE_1", "External score 1", false],
  ["EXT_SOURCE_2", "External score 2", false],
  ["EXT_SOURCE_3", "External score 3", false],
] as const;
const categoricalFields = [
  ["NAME_CONTRACT_TYPE", "Contract type"],
  ["CODE_GENDER", "Gender code"],
  ["FLAG_OWN_CAR", "Owns a car"],
  ["FLAG_OWN_REALTY", "Owns realty"],
  ["NAME_INCOME_TYPE", "Income type"],
  ["NAME_EDUCATION_TYPE", "Education"],
  ["NAME_FAMILY_STATUS", "Family status"],
  ["NAME_HOUSING_TYPE", "Housing"],
] as const;

export function ApplicantStudio({ experience = "classic" }: { experience?: Experience }) {
  const [values, setValues] = useState<Record<string, string>>({});
  const [result, setResult] = useState<ScoreResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const completedFields = numericFields.filter(([name]) => values[name]?.trim()).length
    + categoricalFields.filter(([name]) => values[name]?.trim()).length;
  const creditToIncome = Number(values.AMT_CREDIT) / Number(values.AMT_INCOME_TOTAL);
  const monthlyBurden = Number(values.AMT_ANNUITY) * 12 / Number(values.AMT_INCOME_TOTAL);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setResult(null);
    setBusy(true);
    const payload: Record<string, string | number | null> = {};
    for (const [name] of numericFields) payload[name] = values[name] ? Number(values[name]) : null;
    for (const [name] of categoricalFields) payload[name] = values[name] || null;
    try {
      setResult(await api.scoreApplication(payload));
    } catch (issue) {
      setError(issue instanceof Error ? issue.message : "Scoring failed.");
    } finally {
      setBusy(false);
    }
  }

  const update = (name: string, value: string) => setValues((current) => ({ ...current, [name]: value }));

  return (
    <section className="applicant-studio">
      <div>
        <p className="eyebrow">{experience === "classic" ? "APPLICATION-ONLY MODEL" : "MODEL B / LIVE SIGNAL INTAKE"}</p>
        <h2>{experience === "classic" ? "Applicant assessment" : "Build an applicant signal"}</h2>
        <p>Required: annual income and requested credit. Optional application fields are passed as unknown when blank and imputed by the fitted pipeline.</p>
        {experience === "innovative" ? (
          <div className="signal-context" aria-live="polite">
            <strong>{completedFields} / {numericFields.length + categoricalFields.length}</strong>
            <span>application fields supplied</span>
            {Number.isFinite(creditToIncome) && creditToIncome > 0 && (
              <span>Credit / annual income: {creditToIncome.toFixed(2)}×</span>
            )}
            {Number.isFinite(monthlyBurden) && monthlyBurden > 0 && (
              <span>Annualized annuity / income: {(monthlyBurden * 100).toFixed(1)}%</span>
            )}
            <small>Context ratios are descriptive only; they are not independent approval rules.</small>
          </div>
        ) : (
          <p className="classic-input-note">Only the application-only model is used here. Historical account activity is not inferred from this form.</p>
        )}
      </div>
      <form onSubmit={submit}>
        <fieldset>
          <legend>Financial profile</legend>
          <div className="field-grid">
            {numericFields.slice(0, 4).map(([name, label, required]) => (
              <label key={name}>
                {label}{required && <span aria-label="required"> *</span>}
                <input
                  type="number"
                  step="any"
                  min={name === "AMT_INCOME_TOTAL" || name === "AMT_CREDIT" ? "0.01" : undefined}
                  required={required}
                  value={values[name] ?? ""}
                  onChange={(event) => update(name, event.target.value)}
                />
              </label>
            ))}
          </div>
        </fieldset>
        <details>
          <summary>Additional application fields (optional / unknown if blank)</summary>
          <div className="field-grid">
            {numericFields.slice(4).map(([name, label]) => (
              <label key={name}>{label}<input type="number" step="any" value={values[name] ?? ""} onChange={(event) => update(name, event.target.value)} /></label>
            ))}
            {categoricalFields.map(([name, label]) => (
              <label key={name}>{label}<input value={values[name] ?? ""} onChange={(event) => update(name, event.target.value)} /></label>
            ))}
          </div>
        </details>
        <button type="submit" disabled={busy}>{busy ? "Scoring…" : "Assess applicant"}</button>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {result && (
        <div className="score-result" aria-live="polite">
          {result.synthetic_demo && <strong className="demo-banner">SYNTHETIC DEMO · NOT A REAL CREDIT ASSESSMENT</strong>}
          <div className="score-gauge">
            <div className="score-gauge-heading"><span>Target-event probability</span><strong>{(result.target_event_probability * 100).toFixed(1)}%</strong></div>
            <div
              className="score-gauge-track"
              role="meter"
              aria-label="Target-event probability"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Number((result.target_event_probability * 100).toFixed(1))}
            >
              <span style={{ width: `${Math.min(Math.max(result.target_event_probability * 100, 0), 100)}%` }} />
              <i style={{ left: `${Math.min(Math.max(result.risk_threshold * 100, 0), 100)}%` }} />
            </div>
            <small>Model policy threshold: {(result.risk_threshold * 100).toFixed(1)}% · threshold marker is not a universal lending standard.</small>
          </div>
          <div className="result-grid">
            <div><span>Recommendation</span><strong>{result.recommendation}</strong></div>
            <div><span>Illustrative expected loss</span><strong>{result.expected_loss.toLocaleString(undefined, { maximumFractionDigits: 2 })}</strong></div>
            <div><span>Credit exposure proxy</span><strong>{result.financial_assumptions.ead_proxy.toLocaleString(undefined, { maximumFractionDigits: 2 })}</strong></div>
          </div>
          <small>Calculation: {(result.target_event_probability * 100).toFixed(1)}% event probability × {(result.financial_assumptions.lgd * 100).toFixed(0)}% assumed LGD × {result.financial_assumptions.ead_proxy.toLocaleString()} exposure proxy. Not regulatory PD/ECL.</small>
          <small>Saved record: {result.decision_id} · {result.data_mode} mode</small>
        </div>
      )}
    </section>
  );
}
