export type ModuleKey =
  | "observatory"
  | "applicant"
  | "models"
  | "policy"
  | "explain"
  | "portfolio"
  | "governance"
  | "methodology";

export interface Decision {
  decision_id: string;
  model_name: string;
  prediction: number;
  expected_loss: number;
  recommendation: string;
  data_mode: string;
  created_at_utc: string;
}

export interface ModelInfo {
  name: string;
  metadata: Record<string, string | number>;
  metrics: Record<string, number>;
}

export interface ScoreResult {
  decision_id: string;
  target_event_probability: number;
  risk_threshold: number;
  recommendation: string;
  expected_loss: number;
  data_mode: string;
  synthetic_demo: boolean;
  financial_assumptions: {
    lgd: number;
    ead_proxy: number;
    formula: string;
    regulatory_measure: boolean;
  };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ? JSON.stringify(body.detail) : `API request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  ready: () => request<{ status: string; data_mode: string; models: string[]; synthetic_demo: boolean }>(
    "/api/v1/health/ready",
  ),
  models: () => request<{ data_mode: string; models: ModelInfo[] }>("/api/v1/models"),
  decisions: () => request<{ decisions: Decision[] }>("/api/v1/decisions"),
  portfolio: () => request<{ data_mode: string; synthetic_demo: boolean; message: string; metrics: object }>(
    "/api/v1/portfolio/summary",
  ),
  scoreApplication: (payload: Record<string, string | number | null>) =>
    request<ScoreResult>("/api/v1/score/application", { method: "POST", body: JSON.stringify(payload) }),
  policy: (payload: { probabilities: number[]; approval_threshold: number; rejection_threshold: number }) =>
    request<Record<string, number>>("/api/v1/policy/simulate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  globalExplanation: (model: string) =>
    request<{ method: string; warning: string; features: { feature: string; absolute_coefficient: number }[] }>(
      `/api/v1/explain/global?model_name=${encodeURIComponent(model)}`,
    ),
};
