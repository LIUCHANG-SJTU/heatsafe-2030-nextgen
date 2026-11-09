# PHASE 2.6 — Dashboard Design

## 技术栈决策（审计后零新框架）

现有栈：Vite 6 + React 18 + maplibre-gl 4 + @tanstack/react-query + vitest + @testing-library。**未引入路由库、图表库或 UI 框架。**

- 视图切换：`useHashView()`（`#/research/validation` 哈希路由），生产仪表盘与研究工作台数据域隔离；
- 图表：`src/research/charts.tsx` 手写 SVG（LineChart 保峰值降采样 / GroupedBars / CiBars），零新依赖；
- 地图：`src/research/StationMap.tsx` 独立 maplibre 实例（MapView 与 315 格网数据耦合，不复用）；
- i18n：沿用 I18nProvider，新增 60+ `research.*` 键（中/英）；
- 样式：globals.css 追加 `research-*` 类，延续深蓝/青绿/热橙获奖版语言。

## 页面结构

常驻：`RESEARCH ONLY · Historical Analysis · Not Real-Time · Site-Specific Validation` 横幅 + 版本行（research_dashboard_v1 · method phase251 · git 022a3d6）。

八个标签：

1. **四年对照** — 年份切换（2023 Training / 2024 Selection / 2025-2026 Retrospective Test，2026 明确标注部分窗口曾用于研发），指标下拉 MAE/RMSE/MBE/r，QC 等级与样本量徽章；
2. **校准失败案例** — 2024 专页：过校正 0.764°C、全年 A/B 差 0.0047°C、46/93 天变差、逐月柱图（8 月 1.22→1.71 高亮）、四年偏差分布、事后阈值声明；
3. **时间序列** — 站实测 / 原始 ERA5 / 校准 ERA5（+1.25°C 由契约 bias 字段驱动），日期范围选择，北京时间默认可切 UTC；缺失时段保持空缺（无插值），降采样按 bin 保 min/max 并在图注披露；
4. **昼夜误差** — 仅北京时间定义；显示 UTC 误分组警告与错标小时数（1467/2203、1472/2207）；
5. **空间来源** — 机场站/ERA5 格点/AOI 三要素地图 + 三条空间限制；
6. **不确定性** — 1/3/7 日块 bootstrap CI（绿=不含 0，橙=含 0）+ 训练重采样区间 + 条件性声明；
7. **作业时段研究** — 四窗口均温柱图 + 三条研究限制（无个体暴露/无 WBGT/无因果）；
8. **证据与QC** — 已知问题披露、11 个来源 SHA 表、8 条证据索引。

## 浏览器验收记录

见 PHASE26_BROWSER_VALIDATION.md（五张截图 + 交互断言）。
