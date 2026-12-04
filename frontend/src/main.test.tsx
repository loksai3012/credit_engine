import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ClassicApp } from "./classic/ClassicApp";

describe("Classic design", () => {
  it("renders a distinct professional navigation and the shared risk overview", () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: "ready", data_mode: "demo", models: [], decisions: [] }),
    }));
    render(<ClassicApp />);
    expect(screen.getByRole("navigation", { name: "Application sections" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Risk observatory" })).toBeInTheDocument();
    vi.unstubAllGlobals();
  });
});
