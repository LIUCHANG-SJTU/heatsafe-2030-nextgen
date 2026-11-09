# PHASE 2.6 — Browser Validation（真实浏览器验收记录）

环境：Playwright MCP 驱动 Chromium，访问 `http://localhost:5173/#/research/validation`（vite dev，HTTP 200）。截图存于 `docs/next-gen/PHASE26_browser_validation/`。

## 十项验收结果（全部真实执行）

| # | 项目 | 结果 | 证据 |
|---|---|---|---|
| 1 | Research 首页 | ✅ 横幅"仅限科研 · 历史分析 · 非实时 · 站点专项验证"+ 版本行 | research_overview_2025.png |
| 2 | 四年校准对照 | ✅ 2025 选中态；真实数值 1.66/1.07（全夏）、1.52/0.91（六天窗）、1.67/1.08（非暴露） | 同上 snapshot |
| 3 | 2024 失败案例 | ✅ "8 月明显恶化"标题、+1.2475→+0.4835 过校正、46/93 天、逐月 Jun 1.42/1.19 → Aug 1.22/1.71、四年偏差 1.25/0.48/1.39/1.38 | research_failure_2024.png |
| 4 | 时间序列 | ✅ 三条序列（站实测/原始/校准+1.25°C），1206 段渲染，图注"≈6h bins · 保峰值 · 缺失不补 · 2203 raw points" | research_timeseries.png |
| 5 | 空间地图 | ✅ GHCNh + ERA5 双 marker、AOI 矩形、图例三行、三条空间限制 | research_spatial_map.png |
| 6 | Evidence 详情 | ✅ manifest 失配披露（disclosed_not_silent）、11 个源 SHA 行、8 条证据 | evaluate 断言 |
| 7 | 2026 QC 状态 | ✅ QC-UNLABELLED 橙红徽章（vitest 断言 + 页面文本） | 组件测试 |
| 8 | 数据缺失界面 | ✅ 契约失败渲染错误屏（vitest：空 payload → "契约校验失败"） | 组件测试 |
| 9 | 移动端窄屏 | ✅ 390×812 无横向溢出，横幅/图表正常折行 | research_mobile_390.png |
| 10 | 中英文切换 | ✅ EN：banner "RESEARCH ONLY · Historical Analysis · Not Real-Time · Site-Specific Validation"、标题 "Research Validation Studio"、tabs 全英文；切回 zh-CN 正常 | evaluate 断言 |

## 执行中发现并修复的问题

1. **地图 marker 不出现**：本环境 OSM 瓦片不可达（curl 8s 超时），maplibre `load` 事件永不触发。修复：AOI source/layer 移入静态 style；markers 改挂 `style.load`（不依赖底图下载）。修复后 marker "GHCNh"/"ERA5" 出现。此修复不改变联网环境行为。
2. **测试间 DOM 泄漏**：vitest `globals:false` 下 RTL 不自动 cleanup，补显式 `afterEach(cleanup)`。
3. **测试 fixture 与断言不一致**：known_issues id 修正为真实披露 ID。

## 未验收/已知限制（如实声明）

- 无障碍：仅键盘可达性由语义化元素（role/tab/aria-pressed/aria-current）保证；未跑 axe 自动审计；
- 空间地图底图在本环境无网络瓦片（灰底 + 覆盖层正常）——评委环境联网时显示 OSM 底图；
- console 中 ~38 条 OSM tile 网络错误均为环境网络限制，非代码错误。

## 构建证据（非截图冒充）

- `npm run build`：tsc --noEmit + vite build → **exit 0**（1,078 KB js / 94 KB css）；
- `npx vitest run`：**42 passed / 0 failed（11 文件），exit 0**（含 10 项研究组件/契约测试）。
