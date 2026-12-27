// Public real-time weather feed (Open-Meteo, CORS-enabled, no API key).
// Strictly separated from the frozen satellite/station archive: used only as
// a transparent real-time ambient reference for Hangzhou (Xiaoshan).
import type { Locale } from "../i18n/types";

export interface LiveWeatherSnapshot {
  temperature_c: number;
  apparent_temperature_c: number;
  relative_humidity_pct: number;
  wind_speed_kmh: number;
  uv_index: number | null;
  weather_code: number;
  ghi_wm2: number | null;
  observed_at: string;
  peak_next_24h_c: number | null;
  peak_hour_label: string;
  hourly: Array<{ time: string; temp: number }>;
  source: string;
}

const ENDPOINT =
  "https://api.open-meteo.com/v1/forecast?latitude=30.2283&longitude=120.4317&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,shortwave_radiation,direct_radiation,diffuse_radiation,surface_pressure&hourly=temperature_2m,uv_index&forecast_days=2&timezone=Asia%2FShanghai";

export function weatherCodeLabel(code: number, locale: Locale): string {
  const isZh = locale === "zh-CN";
  if (code === 0) return isZh ? "晴朗" : "Clear sky";
  if (code === 1) return isZh ? "大致晴朗" : "Mainly clear";
  if (code === 2) return isZh ? "局部多云" : "Partly cloudy";
  if (code === 3) return isZh ? "阴天" : "Overcast";
  if (code === 45 || code === 48) return isZh ? "有雾" : "Fog";
  if (code >= 51 && code <= 57) return isZh ? "毛毛雨" : "Drizzle";
  if (code >= 61 && code <= 67) return isZh ? "降雨" : "Rain";
  if (code >= 71 && code <= 77) return isZh ? "降雪" : "Snow";
  if (code >= 80 && code <= 82) return isZh ? "阵雨" : "Showers";
  if (code >= 95) return isZh ? "雷暴" : "Thunderstorm";
  return isZh ? "多云" : "Cloudy";
}

export async function fetchLiveWeather(signal?: AbortSignal): Promise<LiveWeatherSnapshot> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 6500);
  const onAbort = () => controller.abort();
  signal?.addEventListener("abort", onAbort, { once: true });
  try {
    const res = await fetch(ENDPOINT, { signal: controller.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    const cur = data?.current;
    if (!cur || typeof cur.temperature_2m !== "number") throw new Error("malformed payload");
    const times: string[] = Array.isArray(data?.hourly?.time) ? data.hourly.time : [];
    const temps: number[] = Array.isArray(data?.hourly?.temperature_2m) ? data.hourly.temperature_2m : [];
    const uvs: number[] = Array.isArray(data?.hourly?.uv_index) ? data.hourly.uv_index : [];
    const nowHourKey = String(cur.time || "").slice(0, 13);
    let startIdx = times.findIndex((t) => t.slice(0, 13) === nowHourKey);
    if (startIdx < 0) startIdx = 0;
    const hourly: Array<{ time: string; temp: number }> = [];
    let peakTemp: number | null = null;
    let peakHourLabel = "—";
    for (let i = startIdx; i < Math.min(startIdx + 24, times.length, temps.length); i++) {
      const temp = temps[i];
      if (typeof temp !== "number" || !Number.isFinite(temp)) continue;
      hourly.push({ time: times[i], temp });
      if (peakTemp === null || temp > peakTemp) {
        peakTemp = temp;
        peakHourLabel = times[i].slice(11, 16);
      }
    }
    const uvVal = typeof uvs[startIdx] === "number" && Number.isFinite(uvs[startIdx]) ? uvs[startIdx] : null;
    return {
      temperature_c: cur.temperature_2m,
      apparent_temperature_c: typeof cur.apparent_temperature === "number" ? cur.apparent_temperature : cur.temperature_2m,
      relative_humidity_pct: typeof cur.relative_humidity_2m === "number" ? cur.relative_humidity_2m : 0,
      wind_speed_kmh: typeof cur.wind_speed_10m === "number" ? cur.wind_speed_10m : 0,
      uv_index: uvVal,
      weather_code: typeof cur.weather_code === "number" ? cur.weather_code : 0,
      ghi_wm2: typeof cur.shortwave_radiation === "number" && Number.isFinite(cur.shortwave_radiation) ? cur.shortwave_radiation : null,
      observed_at: String(cur.time || ""),
      peak_next_24h_c: peakTemp,
      peak_hour_label: peakHourLabel,
      hourly,
      source: "Open-Meteo",
    };
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", onAbort);
  }
}

export function heatComfortLevel(tempC: number, locale: Locale): { tone: "cool" | "mild" | "warm" | "hot" | "extreme"; label: string } {
  const zh = locale === "zh-CN";
  if (tempC >= 35) return { tone: "extreme", label: zh ? "极热预警参考" : "Extreme heat" };
  if (tempC >= 32) return { tone: "hot", label: zh ? "高温防暑提醒" : "High heat" };
  if (tempC >= 26) return { tone: "warm", label: zh ? "温暖偏热" : "Warm" };
  if (tempC >= 15) return { tone: "mild", label: zh ? "体感舒适" : "Comfortable" };
  return { tone: "cool", label: zh ? "偏凉" : "Cool" };
}
