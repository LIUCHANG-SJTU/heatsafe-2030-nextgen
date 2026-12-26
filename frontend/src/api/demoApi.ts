import type { DemoGridCollection, DemoGridDetail, DemoSummary, GridActionPlan } from "./types";

const apiBase = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const useFixture = import.meta.env.VITE_USE_FIXTURE === "true";

let gridIndex: Map<string, DemoGridCollection["features"][number]> | null = null;

async function gridsIndex() {
  if (!gridIndex) {
    const collection = await request<DemoGridCollection>("/grids", "grids.geojson");
    gridIndex = new Map(collection.features.map((feature) => [feature.properties.grid_id, feature]));
  }
  return gridIndex;
}

async function request<T>(path: string, fixturePath?: string): Promise<T> {
  if (useFixture && fixturePath) {
    const response = await fetch(`/fixtures/hangzhou/${fixturePath}`);
    if (!response.ok) throw new Error(`Fixture request failed (${response.status})`);
    return response.json() as Promise<T>;
  }
  const response = await fetch(`${apiBase}/api${path}`);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      detail = (await response.json()).detail || detail;
    } catch {
      /* preserve status */
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

let actionPlans: Record<string, GridActionPlan> | null = null;

async function actionsIndex() {
  if (!actionPlans) {
    const response = await fetch("/fixtures/hangzhou/grid_actions.json");
    if (!response.ok) throw new Error(`Fixture request failed (${response.status})`);
    actionPlans = (await response.json()) as Record<string, GridActionPlan>;
  }
  return actionPlans;
}

export const demoApi = {
  summary: () => request<DemoSummary>("/summary", "demo.json"),
  grids: () => request<DemoGridCollection>("/grids", "grids.geojson"),
  grid: async (gridId: string) => {
    if (useFixture) {
      const feature = (await gridsIndex()).get(gridId);
      if (!feature) throw new Error(`Offline bundle has no cell ${gridId}`);
      return { ...feature.properties, geometry: feature.geometry } as unknown as DemoGridDetail;
    }
    return request<DemoGridDetail>(`/grids/${encodeURIComponent(gridId)}`);
  },
  actionsForGrid: async (gridId: string) => {
    if (useFixture) {
      const plans = await actionsIndex();
      const plan = plans[gridId];
      if (!plan) throw new Error("OFFLINE_DEMO_ACTIONS_NOT_AVAILABLE");
      return plan;
    }
    return request<GridActionPlan>(`/actions/grid/${encodeURIComponent(gridId)}`);
  },
};

export { useFixture };
