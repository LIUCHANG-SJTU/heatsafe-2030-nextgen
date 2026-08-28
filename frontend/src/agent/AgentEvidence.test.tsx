import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AgentEvidence } from "./AgentEvidence";

describe("AgentEvidence", () => {
  it("renders grounded source cards and map action", async () => {
    const onGridClick = vi.fn();
    render(<AgentEvidence items={[{ evidence_id: "E1", metric: "risk_score", label: "Risk score", value: 77.4727, unit: "/100", grid_id: "GRID-1", source_component: "RISK_MODEL", source_ref: "heatsafe_demo_v1_2026", data_mode: "REAL" }]} onGridClick={onGridClick} />);
    expect(screen.getByText("Risk score")).toBeInTheDocument();
    expect(screen.getByText("77.5")).toBeInTheDocument();
    screen.getByRole("button").click();
    expect(onGridClick).toHaveBeenCalledWith("GRID-1");
  });
});
