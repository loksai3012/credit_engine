import { useState, type FormEvent } from "react";
import { api, type ScoreResult } from "./api";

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

export function ApplicantStudio() {
  const [values, setValues] = useState<Record<string, string>>({});
  const [result, setResult] = useState<ScoreResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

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
        <p className="eyebrow">MODEL B · APPLICATION-ONLY</p>
        <h2>Applicant intelligence</h2>
        <p>Enter the application fields available at decision time. Blank fields are explicit unknowns and are handled by the fitted pipeline.</p>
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
          <div className="result-grid">
            <div><span>TARGET-event probability</span><strong>{(result.target_event_probability * 100).toFixed(1)}%</strong></div>
            <div><span>Recommendation</span><strong>{result.recommendation}</strong></div>
            <div><span>Illustrative expected loss</span><strong>{result.expected_loss.toLocaleString(undefined, { maximumFractionDigits: 2 })}</strong></div>
          </div>
          <small>Assumed LGD {(result.financial_assumptions.lgd * 100).toFixed(0)}%; requested credit is an EAD proxy. Not a regulatory PD/ECL.</small>
          <small>Decision record: {result.decision_id}</small>
        </div>
      )}
    </section>
  );
}
