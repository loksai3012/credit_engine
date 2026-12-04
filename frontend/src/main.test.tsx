import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ClassicApp } from "./classic/ClassicApp";
import { InnovativeApp } from "./innovative/InnovativeApp";

function mockApi() {
  vi.stubGlobal("fetch", vi.fn().mockImplementation(async (input: RequestInfo | URL) => {
    const path = String(input);
    const body = path.includes("/health/ready")
      ? { status: "ready", data_mode: "demo", models: ["application_only", "full_history"] }
      : path.includes("/models")
        ? { data_mode: "demo", models: [] }
        : { decisions: [] };
    return { ok: true, json: async () => body };
  }));
}

afterEach(() => vi.unstubAllGlobals());

describe("Classic design", () => {
  it("renders an operational underwriting desk and assessment workflow", () => {
    mockApi();
    render(<ClassicApp />);
    expect(screen.getByRole("navigation", { name: "Application sections" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Credit decision desk" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start an assessment" })).toBeInTheDocument();
    expect(screen.getByText("RECENT DECISION REGISTER")).toBeInTheDocument();
  });
});

describe("Innovative design", () => {
  it("renders a separate analytical cockpit with saved-score telemetry", () => {
    mockApi();
    render(<InnovativeApp />);
    expect(screen.getByRole("heading", { name: "Risk intelligence observatory" })).toBeInTheDocument();
    expect(screen.getByText("Event probability bands")).toBeInTheDocument();
    expect(screen.getByText("POLICY OUTPUT MIX / RECENT RECORDS")).toBeInTheDocument();
  });
});
