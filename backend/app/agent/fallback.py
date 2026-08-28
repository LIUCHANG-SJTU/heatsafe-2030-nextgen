from __future__ import annotations

from typing import Any

from .evidence import EvidenceFact


class DeterministicFallbackResponder:
    def grid_explanation(self, data: dict[str, Any], evidence: list[EvidenceFact]) -> str:
        by_metric = {item.metric: item for item in evidence}
        gid = data.get("grid_id", "selected grid")
        risk = _display(by_metric.get("risk_score"))
        driver = data.get("primary_driver") or data.get("largest_contribution") or "the available components"
        lines = [f"当前模型服务暂时不可用，以下为 HeatSafe REAL 数据摘要。格网 {gid} 的相对风险为 {risk} [{_ref(by_metric.get('risk_score'))}]，主要驱动因素为 {driver}。"]
        if by_metric.get("population_total"):
            lines.append(f"该格网人口约为 {_display(by_metric['population_total'])} 人 [{_ref(by_metric['population_total'])}]，LST 中位数为 {_display(by_metric.get('lst_median_c'))}°C [{_ref(by_metric.get('lst_median_c'))}]。")
        if by_metric.get("green_fraction_land"):
            lines.append(f"有效陆地绿地比例为 {_display(by_metric['green_fraction_land'])} [{_ref(by_metric['green_fraction_land'])}]。")
        return "\n".join(lines)

    def summary(self, data: dict[str, Any], evidence: list[EvidenceFact]) -> str:
        values = {item.metric: item for item in evidence}
        return (f"当前 Demo 包含 {_display(values['total_grid_count'])} 个格网 [{_ref(values['total_grid_count'])}]，"
                f"其中可分析陆地 {_display(values['analyzable_land_grid_count'])} 个 [{_ref(values['analyzable_land_grid_count'])}]，"
                f"水域排除 {_display(values['water_excluded_grid_count'])} 个 [{_ref(values['water_excluded_grid_count'])}]。"
                f"风险范围是 AOI 内相对空间风险 [{_ref(values['risk_scope'])}]。")

    def scope(self) -> str:
        return "当前 M5B 只解释现有 REAL 数据，尚不支持反事实风险模拟。该能力预留给 M5C Scenario Agent。"


def _id(item: EvidenceFact | None) -> str:
    return (item.evidence_id or "?") if item else "?"


def _ref(item: EvidenceFact | None) -> str:
    return _id(item)


def _display(item: EvidenceFact | None) -> str:
    if item is None or item.value is None:
        return "—"
    if isinstance(item.value, float):
        return f"{item.value:.1f}"
    return str(item.value)
