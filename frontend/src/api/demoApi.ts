import type { DemoGridCollection, DemoGridDetail, DemoSummary, GridActionPlan } from "./types";

const apiBase = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const useFixture = import.meta.env.VITE_USE_FIXTURE === "true";

let gridIndex: Map<string, DemoGridCollection["features"][number]> | null = null;

async function gridsIndex() {
  if (!gridIndex) {
    const collection = await request<DemoGridCollection>("/demo/grids", "grids.geojson");
    gridIndex = new Map(collection.features.map((feature) => [feature.properties.grid_id, feature]));
  }
  return gridIndex;
}

async function request<T>(path: string, fixturePath?: string): Promise<T> {
  if (useFixture && fixturePath) {
    const response = await fetch(`/fixtures/demo_api_v1/${fixturePath}`);
    if (!response.ok) throw new Error(`Fixture request failed (${response.status})`);
    return response.json() as Promise<T>;
  }
  const response = await fetch(`${apiBase}/api/v1${path}`);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try { detail = (await response.json()).detail || detail; } catch { /* preserve status */ }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

let actionPlans: Record<string, GridActionPlan> | null = null;

async function actionsIndex() {
  if (!actionPlans) {
    const response = await fetch("/fixtures/demo_api_v1/grid_actions.json");
    if (!response.ok) throw new Error(`Fixture request failed (${response.status})`);
    actionPlans = (await response.json()) as Record<string, GridActionPlan>;
  }
  return actionPlans;
}

export const demoApi = {
  summary: () => request<DemoSummary>("/demo", "demo.json"),
  grids: () => request<DemoGridCollection>("/demo/grids", "grids.geojson"),
  grid: async (gridId: string) => {
    if (useFixture) {
      // The offline build ships one FeatureCollection; grid detail is taken
      // from the SELECTED feature's real properties — never the example file.
      const feature = (await gridsIndex()).get(gridId);
      if (!feature) throw new Error(`offline demo has no grid ${gridId}`);
      const properties = feature.properties;
      return {
        ...properties,
        geometry: feature.geometry,
      } as unknown as DemoGridDetail;
    }
    return request<DemoGridDetail>(`/demo/grids/${encodeURIComponent(gridId)}`);
  },
  actionsForGrid: async (gridId: string) => {
    if (useFixture) {
      // Offline demo ships real captured action plans for the top hotspots
      // only; other grids fail honestly instead of inventing recommendations.
      const plans = await actionsIndex();
      const plan = plans[gridId];
      if (!plan) throw new Error("OFFLINE_DEMO_ACTIONS_NOT_AVAILABLE");
      return plan;
    }
    return request<GridActionPlan>(`/actions/grid/${encodeURIComponent(gridId)}`);
  },
};

export { useFixture };
