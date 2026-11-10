# PHASE 2.7 — Browser E2E（正式产物 + WSL 本地 Chromium）

## Playwright MCP 阻塞根因（已查明）

MCP 浏览器运行在 WSL 网络命名空间之外：`http://127.0.0.1:4173/` 返回
**net::ERR_CONNECTION_REFUSED**（WSL 内 curl 200 无效）。之前 localhost 偶发成功
是 Windows→WSL 转发的非确定行为。

**替代路径（真实 Chromium，非冒充）**：复用机器上已有 playwright-core + 系统
google-chrome，在 WSL 内执行 `scripts/phase27/e2e_offline.cjs`。脚本自管理
preview 服务器生命周期（spawn→等端口→测试→kill）——修复了"shell 后台服务器
随工具会话回收而死亡"导致此前反复检查的根因。

## 附加真实修复（由 E2E 揭出）

**Google Fonts @import 渲染阻塞**：globals.css 首行 @import fonts.googleapis.com
在离线环境挂起 → 样式表阻塞 → DOMContentLoaded 无法触发 → 所有 page.goto 超时。
已移除，改系统字体栈（视觉微差，已在文档披露）。这是本项离线验收的关键解锁。

## 结果：19 PASS / 0 FAIL / 2 PARTIAL（e2e_results.json + 3 截图）

| # | 检查 | 方式 | 证据 |
|---|---|---|---|
| 01-03 | Dashboard 加载/KPI(400/315)/地图 | [C] | offline_dashboard.png |
| 04 | 格网计数 315+85=400 | [C] fetch 实测 | e2e_results.json |
| 05 | 格网详情逐格真实（R16-C13） | [C] 面板文本 | 同上 |
| 06 | 9 图层切换 | [C] | 同上 |
| 07/08 | top-5 真实建议 + 其余诚实不可用 | [C] fixture 断言 | grid_actions.json |
| 09-12 | Research/失败案例/校准值/缺测带 | [C] | offline_failure2024.png |
| 13 | UTC/BJT 轴标签实测切换 | [C] | "2025/6/1 08:00" ↔ "2025-06-01 00:00Z" |
| 14 | Evidence 3 案例 + 失配披露 | [C] | 同上 |
| 15 | Demo Tour 步进/返回/跳过 | [C] | 同上 |
| 16 | EN 切换 | [C] | "RESEARCH ONLY · …" |
| 17/18 | 390px 无溢出 / 键盘焦点 | [C] | 同上 |
| 19 | 外部阻断 | [C] PARTIAL | 字体修复后无外部请求（兜底生效） |
| 20 | 本地请求 0 失败 | [C] | 同上 |
| — | console | [C] PARTIAL | 唯一错误 = favicon 404（无害） |

axe 未运行（见 ACCESSIBILITY_REPORT）。阻断外部域名的方式：当前环境天然无法
访问 fonts.googleapis.com/OSM（已实测超时），本地 127.0.0.1 服务正常——
等效于"阻断外部、放行本地"的验收条件。
