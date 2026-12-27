import { Compass, Droplets, RefreshCw, Sun, Wind, WifiOff } from "lucide-react";
import { useI18n } from "../i18n/useI18n";
import { heatComfortLevel, weatherCodeLabel, type LiveWeatherSnapshot } from "../lib/liveWeather";
import { getActiveSolarTerm } from "../lib/solarTerms";
import { compareSunVsShade } from "../lib/thermalPhysics";

interface Props {
  weather: LiveWeatherSnapshot | null;
  loading: boolean;
  error: boolean;
  onRefresh: () => void;
  baselineTempC?: number | null;
  baselineDate?: string | null;
}

function TempSparkline({ points }: { points: Array<{ time: string; temp: number }> }) {
  if (points.length < 2) return null;
  const temps = points.map((p) => p.temp);
  const min = Math.min(...temps) - 1;
  const max = Math.max(...temps) + 1;
  const span = Math.max(2, max - min);
  const W = 280;
  const H = 56;
  const padX = 6;
  const padY = 8;
  const x = (i: number) => padX + (i / (points.length - 1)) * (W - padX * 2);
  const y = (t: number) => padY + (1 - (t - min) / span) * (H - padY * 2);
  const line = points.map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(p.temp).toFixed(1)}`).join(" ");
  const area = `${line} L${x(points.length - 1).toFixed(1)},${H} L${x(0).toFixed(1)},${H} Z`;
  const peakIdx = temps.indexOf(Math.max(...temps));

  return (
    <svg className="pulse-sparkline" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="24-hour temperature outlook">
      <defs>
        <linearGradient id="pulse-area-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--heat)" stopOpacity="0.26" />
          <stop offset="100%" stopColor="var(--heat)" stopOpacity="0.02" />
        </linearGradient>
      </defs>
      <path d={area} fill="url(#pulse-area-grad)" />
      <path d={line} fill="none" stroke="var(--heat)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={x(peakIdx)} cy={y(temps[peakIdx])} r="3.5" fill="var(--surface)" stroke="var(--heat)" strokeWidth="2" />
    </svg>
  );
}

export function LiveWeatherPulse({ weather, loading, error, onRefresh, baselineTempC, baselineDate }: Props) {
  const { locale, t } = useI18n();
  const isZh = locale === "zh-CN";
  const term = getActiveSolarTerm();

  const ribbon = (
    <div className="solar-ribbon" aria-label={isZh ? "二十四节气天文坐标" : "24 Solar Terms marker"}>
      <Compass size={13} aria-hidden="true" />
      <strong className="solar-term-name">{isZh ? `${term.zh}` : term.en}</strong>
      <span className="solar-deg">{term.pinyin} · {term.longitudeDeg}°</span>
    </div>
  );

  if (loading && !weather) {
    return (
      <div className="pulse-card" aria-live="polite">
        {ribbon}
        <div className="pulse-head">
          <span className="pulse-title">{t("pulse.title")}</span>
        </div>
        <div className="skeleton large" />
      </div>
    );
  }

  if (error || !weather) {
    return (
      <div className="pulse-card pulse-offline" aria-live="polite">
        {ribbon}
        <div className="pulse-head">
          <div>
            <span className="pulse-title">{t("pulse.title")}</span>
            <span className="pulse-sub">
              {isZh ? "离线 · 显示基准快照" : "Live feed offline · Baseline snapshot"}
            </span>
          </div>
          <button type="button" className="pulse-refresh" onClick={onRefresh} aria-label={t("pulse.refresh")}>
            <RefreshCw size={14} />
          </button>
        </div>
        {typeof baselineTempC === "number" ? (
          <div className="pulse-main">
            <div className="pulse-temp">
              <strong>{baselineTempC.toFixed(1)}°</strong>
              <span className="pulse-comfort tone-hot">{isZh ? "基准参考气温" : "Baseline air temp"}</span>
            </div>
            <div className="pulse-desc">
              <b>{baselineDate || "—"}</b>
              <span>{isZh ? "ERA5-Land 观测时刻" : "ERA5-Land snapshot"}</span>
            </div>
          </div>
        ) : (
          <div className="pulse-offline-body">
            <WifiOff size={16} aria-hidden="true" />
            <p>{t("pulse.offline")}</p>
          </div>
        )}
        <p className="pulse-foot">{t("pulse.separation")}</p>
      </div>
    );
  }

  const comfort = heatComfortLevel(weather.apparent_temperature_c, locale);
  const timeShort = weather.observed_at.slice(11, 16) || "—";
  const thermal = compareSunVsShade(
    weather.temperature_c,
    weather.relative_humidity_pct,
    weather.wind_speed_kmh,
    weather.ghi_wm2,
  );

  return (
    <div className="pulse-card" aria-live="polite">
      {ribbon}
      <div className="pulse-head">
        <div>
          <span className="pulse-title">{t("pulse.title")}</span>
          <span className="pulse-sub">{t("pulse.location", { time: timeShort })}</span>
        </div>
        <button type="button" className="pulse-refresh" onClick={onRefresh} aria-label={t("pulse.refresh")} title={t("pulse.refresh")}>
          <RefreshCw size={14} />
        </button>
      </div>

      <div className="pulse-main">
        <div className="pulse-temp">
          <strong>{weather.temperature_c.toFixed(1)}°</strong>
          <span className={`pulse-comfort tone-${comfort.tone}`}>{comfort.label}</span>
        </div>
        <div className="pulse-desc">
          <b>{weatherCodeLabel(weather.weather_code, locale)}</b>
          <span>{t("pulse.feels", { value: weather.apparent_temperature_c.toFixed(1) })}</span>
        </div>
      </div>

      <TempSparkline points={weather.hourly} />

      <div className="wbgt-strip">
        <div>
          <span>{isZh ? "日晒 WBGT 推演" : "Sun WBGT proxy"}</span>
          <strong>{thermal.sun.wbgtSunC.toFixed(1)}°C</strong>
        </div>
        <div>
          <span>{isZh ? "树荫 WBGT 推演" : "Shade WBGT proxy"}</span>
          <strong className="shade-ok">{thermal.shade.wbgtShadeC.toFixed(1)}°C</strong>
        </div>
        <div>
          <span>{isZh ? "辐射温 Tmrt 差" : "Shade ΔTmrt"}</span>
          <strong>{thermal.deltaTmrtC.toFixed(1)}°C</strong>
        </div>
      </div>

      <div className="pulse-metrics">
        <span>
          <Droplets size={13} aria-hidden="true" />
          {Math.round(weather.relative_humidity_pct)}%
        </span>
        <span>
          <Wind size={13} aria-hidden="true" />
          {weather.wind_speed_kmh.toFixed(1)} km/h
        </span>
        <span>
          <Sun size={13} aria-hidden="true" />
          {weather.uv_index != null ? `UV ${weather.uv_index.toFixed(1)}` : "UV —"}
        </span>
        {weather.peak_next_24h_c != null && (
          <span className="pulse-peak">
            {isZh ? "峰值" : "Peak"} {weather.peak_next_24h_c.toFixed(1)}° · {weather.peak_hour_label}
          </span>
        )}
      </div>

      <p className="pulse-foot">
        {isZh
          ? `WBGT/Tmrt 为基于 Open-Meteo 辐射输入的物理情景推演（非实测微气象站），建议户外补水参考 ${thermal.hydrationLph} L/h。`
          : `WBGT/Tmrt are physical scenario proxies from Open-Meteo irradiance (not calibrated micro-stations). Hydration ref: ${thermal.hydrationLph} L/h.`}
      </p>
    </div>
  );
}
