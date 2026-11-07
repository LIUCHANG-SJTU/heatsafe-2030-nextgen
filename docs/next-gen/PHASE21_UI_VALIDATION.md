# PHASE21_UI_VALIDATION — 前端升级与验收

> 状态（Phase 2.1.1 纠正）：组件/接口/样式**已编写**；类型检查、构建、页面验证**均未执行**（工具沙箱权限服务故障阻塞 Bash）。本文不声称任何"已构建/已验证"。恢复后第一批命令即按下方清单执行。

## 已实现的界面升级（代码已落盘，未验证）

1. **时间信息角标**（`TemporalBadge.tsx`，地图左上角）：显示真实观测日期（日期级精度）+「历史遥感诊断」标注+展开箭头。降级态两种：加载中文案 / 元数据不可用金色警示——元数据缺失时**不显示任何日期**。
2. **科学来源详情面板**（badge 展开）：三行来源表（Landsat 9 精确 UTC+场景号 / ERA5-Land 窗口+9 km 说明 / WorldPop 参考年+年度模型估计声明），数据类型徽标双语覆盖六类（REAL_OBSERVATION/REANALYSIS/MODEL_ESTIMATE/FORECAST/SCENARIO/DEMO）；非实时监测限制声明；制品 sha256 摘要与可比时点计数。
3. **数据链路**：`/api/v1/data-times` → `demoApi.timeData` → `useTimeData` → badge。全部由 Source Manifest 派生制品驱动，组件零硬编码日期。
4. **视觉**：沿用获奖版深蓝+青绿语言；地图左上角绝对定位（z-index 10），不遮挡图层控制/图例（图例在右下、控制也在右下）；`max-width: calc(100% - 20px)` 防窄屏溢出；720px 断点；无装饰动画。
5. **i18n**：组件内双语标签表；数据类型徽标覆盖六类双语。

## 验收清单（恢复后按序执行，结果回填）

| 项 | 命令 | 状态 |
|---|---|---|
| Worker tsc | `npx tsc --noEmit` | 待执行 |
| 前端 tsc | `npx tsc -p frontend/tsconfig.json --noEmit` | 待执行 |
| 前端构建 | `npm --prefix frontend run build` | 待执行 |
| Worker 构建+测试 | `npm test` | 待执行 |
| Python 全量（含 8 项新负面测试） | `pytest -q` | 待执行 |
| API+Evidence 端到端断言 | 新增断言脚本 | 待执行 |
| 页面截图（6 视角） | Playwright（若可用） | **未验证**——本会话未连接浏览器实例，不声称截图通过 |

## 人工验收步骤（最小可复现）

1. 先跑生成器：`python scripts/phase21/build_temporal_inventory.py --source /home/liuchang/Projects/heatsafe-2030 --output /home/liuchang/Projects/heatsafe-2030-nextgen`
2. 复制清单到 Worker：`cp <nextgen>/data/processed/analysis/temporal_inventory_v1.json <cloudflare>/data/processed/analysis/`
3. `npm run build && npx wrangler dev`（或本地静态服务）→ 首页地图左上角应出现「2026-07-31｜历史遥感诊断」角标。
4. 点击角标 → 三行来源（UTC 精确时刻 / 144h 窗口 / 参考年 2026）+ 限制声明。
5. 切 EN → 标签变英文，数值不变。
6. ≤720px → 面板自适应。
7. 选中格网 → Evidence 侧栏行为不变（回归点）。
8. 移除 `temporal_inventory_v1.json` → 角标显示「时间元数据暂不可用」金色警示，无日期泄漏。
9. 确认角标不遮挡图层控制（右下）与图例；键盘 Tab 可聚焦 badge 按钮（`aria-expanded`）。
