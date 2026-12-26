import { useQuery } from "@tanstack/react-query";
import { validateDashboard, type ResearchDashboard } from "./types";

export function useResearchDashboard() {
  return useQuery<ResearchDashboard, string[]>({
    queryKey: ["calibration-archive"],
    queryFn: async () => {
      const response = await fetch("/research/calibration.json");
      if (!response.ok) throw [`HTTP ${response.status} loading calibration archive`];
      const payload: unknown = await response.json();
      const result = validateDashboard(payload);
      if (!result.ok) throw result.errors;
      return result.data;
    },
    staleTime: Infinity,
    retry: false,
  });
}
