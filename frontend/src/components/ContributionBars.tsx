import { formatScore } from "../lib/format";
import { useI18n } from "../i18n/useI18n";

export function ContributionBars({ values }: { values: Array<{ label: string; value: number | null; color: string }> }) {
  const { locale } = useI18n();
  const total = values.reduce((s, item) => s + Math.max(0, item.value || 0), 0) || 1;
  return (
    <div className="contributions-wrap">
      <div className="contribution-stack" aria-hidden="true">
        {values.map((item) => (
          <i
            key={item.label}
            style={{
              width: `${Math.max(0, ((item.value || 0) / total) * 100)}%`,
              background: item.color,
            }}
          />
        ))}
      </div>
      <div className="contributions">
        {values.map((item) => (
          <div className="contribution" key={item.label}>
            <div className="contribution-label">
              <span>{item.label}</span>
              <strong>
                {formatScore(item.value)} {locale === "zh-CN" ? "分" : "pts"}
              </strong>
            </div>
            <div className="bar-track">
              <div
                className="bar-fill"
                style={{
                  width: `${Math.min(100, ((item.value || 0) / 40) * 100)}%`,
                  background: item.color,
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
