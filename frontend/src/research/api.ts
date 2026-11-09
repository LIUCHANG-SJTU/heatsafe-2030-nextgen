// Phase 2.6 — research data loader. Serves the release artifact from
// /research/research_dashboard_v1.json (frontend/public). No hardcoded
// research numbers live in components; everything comes from this contract.
import { useQuery } from "@tanstack/react-query";
import { validateDashboard, type ResearchDashboard } from "./types";

export function useResearchDashboard() {
  return useQuery<ResearchDashboard, string[]>({
    queryKey: ["research-dashboard-v1-1"],
    queryFn: async () => {
      const response = await fetch("/research/research_dashboard_v1_1.json");
      if (!response.ok) throw [`HTTP ${response.status} loading research_dashboard_v1_1.json`];
      const payload: unknown = await response.json();
      const result = validateDashboard(payload);
      if (!result.ok) throw result.errors;
      return result.data;
    },
    staleTime: Infinity,
    retry: false,
  });
}
