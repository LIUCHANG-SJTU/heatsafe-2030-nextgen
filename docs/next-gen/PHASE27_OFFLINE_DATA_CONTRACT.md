# PHASE 2.7 — Offline Data Contract

离线构建 = `VITE_USE_FIXTURE=true npm run build`；插件在 closeBundle 将
`fixtures/` 复制进 `dist/fixtures/`（在线构建不含 fixtures——已验证无泄漏）。

| 资产 | 内容 | 来源 |
|---|---|---|
| fixtures/demo_api_v1/demo.json | KPI 汇总 + top-10 热点（真实冻结值） | 既有 fixture |
| grids.geojson | 400 格网（315 陆地/85 水域）完整属性 | 既有 fixture |
| grid_actions.json | **新增**：top-5 热点的真实行动建议（后端 /actions/grid 实抓） | 冻结制品 + 确定性 ActionRecommendationService |
| research/research_dashboard_v1_1.json | 研究契约（19 源溯源） | Phase 2.6.1 生成器 |

修复：`grid()` 离线模式从 FeatureCollection 按 id 取**所选格网真实属性**
（v1 对所有格网返回同一示例文件——已修）；`actionsForGrid` 离线仅 top-5 有
真实建议，其余抛 OFFLINE_DEMO_ACTIONS_NOT_AVAILABLE（UI 受控显示，不伪造）。

已核实在线构建（无 VITE_USE_FIXTURE）不含 fixtures 与任何敏感数据。
