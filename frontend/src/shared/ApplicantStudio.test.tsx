import { fireEvent, render, screen } from "@testing-library/react";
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
});
