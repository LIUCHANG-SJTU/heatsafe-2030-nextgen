# HeatSafe 2030 — 竞赛交付清单（候选冻结版）

冻结日期：2026-11-11　候选提交：nextgen `a78b6c5` + 本轮收尾（见 git log）
定位：**面向城市高温韧性治理的证据驱动智能决策平台**

---

## 1. 最终产品访问与离线启动

- 开发模式：`frontend/` 内 `npm run dev` → `http://localhost:5173/`
- **离线演示（推荐评委使用）**：`deliverables/phase27/offline_site/`
  `cd offline_site && python3 -m http.server 8080` → `http://127.0.0.1:8080/`
  无需后端、外部瓦片、API Key；资产 SHA 见 `deliverables/phase27/assets_manifest.sha256`
- 路由：首页 = 城市热风险诊断；`#/research/validation` = 科研验证工作台（导航"科研验证"）

## 2. 五分钟演示顺序（Demo Tour 已内置，右下角"演示导览"）

1. 首页 Hero + 六项 KPI（400 格网 / 315 陆地 / 85 水域 / 人口 / P90 / 时间热强度）
2. 热风险地图：图层切换（热风险/危险度/暴露/脆弱性/适应缺口/人口/LST/绿地/水域）
3. 点击 top-1 格网 R16-C13 → 右侧风险构成与关键情境
4. "查看优先行动" → 行动建议卡（证据约束 + 适用边界声明）
5. 导航"科研验证" → KPI 首屏（−35%/−36%/2024 失败/QC/4.38 km）
6. 四年对照 + 失败案例双栏（8 月 1.22→1.71）
7. 时间序列（7 天默认视图、缺测带、UTC/BJT）
8. Evidence Explorer（可靠性摘要 → 三案例逐级追溯 → SHA 表）
9. 回到总览收尾（治理价值与下一步：城区独立站点验证）

## 3. 核心功能与创新点

- **城市热风险诊断**：多源数据（WorldPop 2026 / Landsat 9 / Sentinel-2 / ERA5-Land）、H/E/V/A 四维透明评分、400 个 250 m 格网
- **确定性可信 Agent**：九项只读工具、fail-closed 证据校验、105+ 用例评测、无虚构对话
- **四年科学验证（创新主体）**：GHCNh 萧山站 × ERA5-Land 2023–2026 逐时配对（8,813 h，99.6–100% 覆盖）、跨年常数校准、失败年保留、来源完整性审计（16 VERIFIED / 1 KNOWN_MISMATCH 披露 / 2 RECORDED_ONLY）
- **可信可复算**：全量回归（Python 527 / vitest 51 / Worker 49）、离线包、科研边界显式披露

## 4. 四年验证关键结果

- **改善**：2023 训练常数偏差（+1.25 °C）→ 2025 全夏 MAE 1.657→1.071（降低 35.4%）、2026 1.652→1.063（降低 35.7%）；1/3/7 日块自助法区间均不含 0
- **失败**：2024 全年增益 ≈0（+0.005 °C，<0.05 °C 实际优势不明确）；2024-08 MAE 1.219→1.710（46/93 天变差）
- **边界**：结论仅适用萧山站（30.228N/120.432E）与其 4.38 km ERA5 格点（30.2N/120.4E）；城区/315 格网迁移 UNVERIFIED；2026 质量码全空（QC-UNLABELLED）
- 详见 `docs/next-gen/PHASE251_FINAL_ACCEPTANCE.md`、`PHASE27_FINAL_ACCEPTANCE.md`

## 5. 数据来源、限制与真实性声明

来源：NOAA GHCNh（官方 noaa-ghcnh-pds）、Copernicus ERA5-Land（免费 CDS）、WorldPop、
USGS Landsat 9、ESA Sentinel-2（Microsoft Planetary Computer）。全链条免费公开数据。

限制（页面与文档均有披露）：回顾性时间分离验证（非前瞻盲测）；偏差跨年漂移；
bootstrap 区间条件于已观测年份；不输出 WBGT/健康结局/政策因果；
校准未接入 H/E/V/A 评分；Research 页面仅限科研演示。

## 6. 截图索引（docs/next-gen/PHASE27_browser_e2e/）

| 文件 | 内容 |
|---|---|
| v5_dashboard_1920/1440/390.png | 主平台三视口 |
| v5_research_1920/1440/390.png | 科研工作台三视口（KPI 首屏） |
| v5_research_timeseries_1920.png | 时间序列（缺测带 + 范围切换） |
| v5_research_evidence_1920.png | Evidence 摘要先行布局 |
| v5_tour_open/closed_1920.png | Demo Tour 开/关（无遮罩） |
| offline_dashboard/research/failure2024.png | 离线包实测 |
| e2e_results.json / e2e_run.log | 自动化验收原始记录 |

## 7. 可提交资料位置

- 源码：`heatsafe-2030-nextgen`（feature/heatsafe-next-gen 分支）
- 离线演示：`deliverables/phase27/offline_site/`
- 科学文档：`docs/next-gen/PHASE21…PHASE27_*.md`（实验协议、审计、验收全链）
- 研究数据：`research/occupational_heat/data_derived/seasonal_v1/`（冻结）+ `results/phase251/`
- 原获奖平台（不受影响）：`heatsafe-2030` 仓（competition-deploy-v3）

## 8. 测试总账（最终）

Python 527 passed（exit 0）｜前端 vitest 51/51（exit 0）｜tsc 0｜
在线+离线 Vite 构建通过｜Worker 49/0（仓未动）｜
离线 Chromium E2E 19 PASS / 0 FAIL / 2 PARTIAL（favicon 404 与"无外部请求=兜底生效"）｜
冻结制品 SHA-256 `85a568dc55c14288e917…` 未变。

## 已知限制（如实）

- axe 无障碍自动扫描未运行（语义化与键盘基础检查已完成）；
- 离线地图底图为经纬网参考背景（非街道图，界面有说明）；研究地图站点标注需网络瓦片时自动降级；
- Agent 对话需后端 API（离线包不含，亦不伪造）；
- 行动建议离线仅 top-5 热点，其余格网诚实提示不可用。
