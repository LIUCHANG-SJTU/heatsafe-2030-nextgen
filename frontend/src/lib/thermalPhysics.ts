// Radiation-aware outdoor thermal comfort physics (Scenario Proxy).
// Aligns with ISO 7243 (WBGT sun vs. shade), Stull (2011) wet-bulb approximation,
// Thorsson (2007) linearized solar Mean Radiant Temperature (Tmrt), and a
// 150 mm black-globe radiative-convective balance (solved deterministically via bisection).
//
// IMPORTANT: Outputs are physical scenario proxies computed from public ambient
// weather & irradiance inputs — NEVER claims of calibrated micro-station readings.

const SIGMA = 5.670374419e-8; // Stefan-Boltzmann constant (W m^-2 K^-4)

export interface ThermalInput {
  airTempC: number;
  relHumidityPct: number;
  windSpeedMs: number;
  ghiWm2: number; // Global Horizontal Irradiance (W/m²)
}

export interface ThermalResult {
  taC: number;
  tnwC: number; // natural wet-bulb proxy (Stull 2011)
  tmrtC: number; // mean radiant temperature
  tgC: number; // 150 mm black-globe temperature
  wbgtSunC: number; // 0.7 Tnw + 0.2 Tg + 0.1 Ta
  wbgtShadeC: number; // 0.7 Tnw + 0.3 Tg
}

export interface DualThermalComparison {
  sun: ThermalResult;
  shade: ThermalResult;
  deltaTmrtC: number;
  deltaWbgtC: number;
  riskTier: "low" | "caution" | "extreme" | "critical";
  hydrationLph: number;
  workRestRatio: string;
}

/** Stull (2011) empirical wet-bulb approximation (valid for RH 5-99%, T -20..50°C). */
export function stullWetBulbC(ta: number, rh: number): number {
  const h = Math.max(5, Math.min(99, rh));
  return (
    ta * Math.atan(0.151977 * Math.sqrt(h + 8.313659)) +
    Math.atan(ta + h) -
    Math.atan(h - 1.676331) +
    0.00391838 * Math.pow(h, 1.5) * Math.atan(0.023101 * h) -
    4.686035
  );
}

/** Linearized solar mean radiant temperature from GHI (Thorsson 2007 inspired). */
export function meanRadiantTempC(ta: number, ghiWm2: number): number {
  const alphaK = 0.7; // shortwave absorptivity (clothed human)
  const epsP = 0.97; // longwave emissivity
  const fp = 0.308; // projection factor approximation for standing person
  const tk = ta + 273.15;
  const g = Math.max(0, ghiWm2);
  // Effective radiant increment scaled with ground reflection + sky load factor
  const deltaR = ((alphaK * fp * g) / (4 * epsP * SIGMA * Math.pow(tk, 3))) * 1.15;
  return ta + deltaR;
}

/** 150 mm black-globe temperature from radiative-convective balance via bisection. */
export function globeTempC(ta: number, tmrt: number, windMs: number): number {
  const eps = 0.95;
  const v = Math.max(0.5, windMs);
  const d = 0.15; // standard 150 mm globe diameter (m)
  const hc = 6.32 * Math.pow(d, -0.4) * Math.pow(v, 0.5); // ISO 7726 forced convection proxy
  const tkA = ta + 273.15;
  const tkM = tmrt + 273.15;
  const residual = (tgC: number) => {
    const tkG = tgC + 273.15;
    return eps * SIGMA * (Math.pow(tkG, 4) - Math.pow(tkM, 4)) + hc * (tkG - tkA);
  };
  let lo = Math.min(ta, tmrt) - 5;
  let hi = Math.max(ta, tmrt) + 15;
  for (let i = 0; i < 32; i++) {
    const mid = (lo + hi) * 0.5;
    if (residual(mid) > 0) hi = mid;
    else lo = mid;
  }
  return (lo + hi) * 0.5;
}

export function computeThermalState(input: ThermalInput): ThermalResult {
  const tnwC = stullWetBulbC(input.airTempC, input.relHumidityPct);
  const tmrtC = meanRadiantTempC(input.airTempC, input.ghiWm2);
  const tgC = globeTempC(input.airTempC, tmrtC, input.windSpeedMs);
  const wbgtSunC = 0.7 * tnwC + 0.2 * tgC + 0.1 * input.airTempC;
  const wbgtShadeC = 0.7 * tnwC + 0.3 * tgC;
  return {
    taC: Number(input.airTempC.toFixed(2)),
    tnwC: Number(tnwC.toFixed(2)),
    tmrtC: Number(tmrtC.toFixed(2)),
    tgC: Number(tgC.toFixed(2)),
    wbgtSunC: Number(wbgtSunC.toFixed(2)),
    wbgtShadeC: Number(wbgtShadeC.toFixed(2)),
  };
}

/** Compares exposed sunlit pavement vs. tree-shaded corridor (Bowler 2010: -0.94°C Ta, +3% RH proxy). */
export function compareSunVsShade(airTempC: number, relHumidityPct: number, windKmh: number, ghiWm2?: number | null): DualThermalComparison {
  const windMs = Math.max(0.5, windKmh / 3.6);
  const effGhi = typeof ghiWm2 === "number" && Number.isFinite(ghiWm2) && ghiWm2 >= 0 ? ghiWm2 : 0;
  const sun = computeThermalState({ airTempC, relHumidityPct, windSpeedMs: windMs, ghiWm2: effGhi });
  const shade = computeThermalState({
    airTempC: airTempC - 0.94,
    relHumidityPct: Math.min(99, relHumidityPct + 3),
    windSpeedMs: Math.max(0.5, windMs * 0.85),
    ghiWm2: Math.min(effGhi, effGhi * 0.12),
  });
  const w = sun.wbgtSunC;
  const riskTier: DualThermalComparison["riskTier"] =
    w >= 33 ? "critical" : w >= 30 ? "extreme" : w >= 28 ? "caution" : "low";
  const hydrationLph = w >= 32 ? 0.95 : w >= 29 ? 0.75 : w >= 26 ? 0.5 : 0.35;
  const workRestRatio =
    w >= 33 ? "15 / 45 min" : w >= 31 ? "30 / 30 min" : w >= 29 ? "45 / 15 min" : "50 / 10 min";
  return {
    sun,
    shade,
    deltaTmrtC: Number((shade.tmrtC - sun.tmrtC).toFixed(2)),
    deltaWbgtC: Number((shade.wbgtShadeC - sun.wbgtSunC).toFixed(2)),
    riskTier,
    hydrationLph,
    workRestRatio,
  };
}
