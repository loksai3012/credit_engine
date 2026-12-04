import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ModuleView } from "./ModuleView";

describe("Decision policy simulator", () => {
  it("rejects out-of-range thresholds before sending a simulation", async () => {
    const fetchMock = vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
      const path = String(input);
      const body = path.includes("/models") ? { data_mode: "demo", models: [] } : { decisions: [] };
      return { ok: true, json: async () => body };
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<ModuleView active="policy" />);
    fireEvent.change(screen.getByLabelText("Auto-approval threshold"), { target: { value: "1.2" } });
    fireEvent.change(screen.getByLabelText("Reject threshold"), { target: { value: "0.8" } });
    fireEvent.click(screen.getByRole("button", { name: "Simulate policy" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Thresholds must satisfy");
    expect(fetchMock.mock.calls.some(([input]) => String(input).includes("/policy/simulate"))).toBe(false);
  });
});
