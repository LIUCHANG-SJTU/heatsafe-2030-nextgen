import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { I18nProvider } from "../i18n/I18nProvider";
import { HeatActionPlanner } from "./HeatActionPlanner";

// Component test against the REAL frozen artifact — the planner UI must
// render true frozen numbers (2025 afternoon mean 33.1°C) and honest
// limitation copy, never invented values.
const artifact = JSON.parse(readFileSync(resolve(__dirname, "../../public/research/research_dashboard_v1_1.json"), "utf8"));

const renderPlanner = () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<I18nProvider><QueryClientProvider client={client}><HeatActionPlanner /></QueryClientProvider></I18nProvider>);
};

describe("HeatActionPlanner", () => {
  beforeEach(() => {
    localStorage.setItem("heatsafe-locale", "en");
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, json: async () => artifact }) as unknown as Response));
  });
  afterEach(() => vi.unstubAllGlobals());

  it("renders the frozen 2025 afternoon statistics with the historical-case-study flag", async () => {
    renderPlanner();
    expect(await screen.findByText("Heat Action Planner")).toBeInTheDocument();
    expect(screen.getByText("Historical case study · Not a forecast")).toBeInTheDocument();
    expect(screen.getAllByText("33.1°C").length).toBeGreaterThan(0); // frozen occupational mean (stat tile + ranking)
    expect(screen.getByText("39.2°C")).toBeInTheDocument(); // observed peak
    expect(screen.getByText("182")).toBeInTheDocument();    // hours ≥35°C
  });

  it("shows the cooler-alternative recommendation and the paired-day comparison", async () => {
    renderPlanner();
    await screen.findByText("Heat Action Planner");
    expect(screen.getByText(/Relatively cooler alternative/)).toBeInTheDocument();
    expect(screen.getByText(/paired days/)).toBeInTheDocument();
  });

  it("switches year and window and recomputes from the frozen contract", async () => {
    renderPlanner();
    await screen.findByText("Heat Action Planner");
    fireEvent.click(screen.getByRole("button", { name: "2023" }));
    fireEvent.click(screen.getByRole("button", { name: "Early morning" }));
    await waitFor(() => expect(screen.getAllByText("27.9°C").length).toBeGreaterThan(0)); // 2023 early mean (tile + ranking)
    expect(screen.getAllByText("06:00–10:00").length).toBeGreaterThan(0);
  });

  it("hands a preset question AND structured planner context to the agent", async () => {
    renderPlanner();
    await screen.findByText("Heat Action Planner");
    const handler = vi.fn();
    window.addEventListener("heatsafe:agent-question", handler);
    fireEvent.click(screen.getByRole("button", { name: /Ask the Agent about this window/ }));
    expect(handler).toHaveBeenCalledTimes(1);
    const detail = (handler.mock.calls[0][0] as CustomEvent<{ question: string; planner: { year: string; window: string; scenario: string } }>).detail;
    expect(detail.question).toContain("13:00–17:00"); // window label, not scenario name
    expect(detail.question).toContain("2025");
    // structured context for the agent guard — no string guessing
    expect(detail.planner).toEqual({ year: "2025", window: "afternoon", scenario: "construction" });
    window.removeEventListener("heatsafe:agent-question", handler);
  });

  it("discloses the frozen restrictions and station truth source", async () => {
    renderPlanner();
    await screen.findByText("Heat Action Planner");
    expect(screen.getByText(/No WBGT or any heat-stress index/)).toBeInTheDocument();
    expect(screen.getByText(/Statistics source: station observations/)).toBeInTheDocument();
  });
});

describe("HeatActionPlanner failure honesty", () => {
  beforeEach(() => localStorage.setItem("heatsafe-locale", "en"));
  it("refuses to render numbers when the artifact fails to load", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 500 }) as unknown as Response));
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<I18nProvider><QueryClientProvider client={client}><HeatActionPlanner /></QueryClientProvider></I18nProvider>);
    expect(await screen.findByText(/planner is unavailable/)).toBeInTheDocument();
    expect(document.body.textContent).not.toContain("33.1°C");
    vi.unstubAllGlobals();
  });
});
