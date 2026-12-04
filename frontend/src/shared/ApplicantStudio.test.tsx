import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApplicantStudio } from "./ApplicantStudio";

describe("ApplicantStudio", () => {
  it("requires income and credit before sending an assessment", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<ApplicantStudio />);
    fireEvent.click(screen.getByRole("button", { name: "Assess applicant" }));
    expect(screen.getByLabelText("Annual income *")).toBeInvalid();
    expect(fetchMock).not.toHaveBeenCalled();
    vi.unstubAllGlobals();
  });

  it("shows the model policy threshold and exposure assumptions after scoring", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        decision_id: "decision-123",
        target_event_probability: 0.4,
        risk_threshold: 0.25,
        recommendation: "reject",
        expected_loss: 900,
        data_mode: "real",
        synthetic_demo: false,
        financial_assumptions: { lgd: 0.45, ead_proxy: 5000, formula: "illustrative", regulatory_measure: false },
      }),
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<ApplicantStudio />);
    fireEvent.change(screen.getByLabelText("Annual income *"), { target: { value: "50000" } });
    fireEvent.change(screen.getByLabelText("Requested credit *"), { target: { value: "5000" } });
    fireEvent.click(screen.getByRole("button", { name: "Assess applicant" }));
    expect(await screen.findByText(/Model policy threshold: 25\.0%/)).toBeInTheDocument();
    expect(screen.getByText("Credit exposure proxy")).toBeInTheDocument();
    expect(screen.getByText(/Saved record: decision-123 · real mode/)).toBeInTheDocument();
    await waitFor(() => expect(fetchMock).toHaveBeenCalledOnce());
    vi.unstubAllGlobals();
  });
});
