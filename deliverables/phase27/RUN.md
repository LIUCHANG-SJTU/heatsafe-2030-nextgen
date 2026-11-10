# HeatSafe 2030 离线演示 — 运行说明

## 启动（需要本地静态 HTTP 服务器，不能双击 index.html——ES module 需 http://）

任何静态服务器指向 `offline_site/` 即可，例如：

    cd offline_site && python3 -m http.server 8080
    # 浏览器打开 http://127.0.0.1:8080/

亦可用 Node：`npx vite preview`（任何能伺服静态文件的工具均可）。

## 已验证的离线能力（2026-11-10 Chromium 实测，e2e_run.log）

主 Dashboard：KPI（400 格网/315 陆地/85 水域）、地图、9 图层切换、格网详情（逐格真实数据）、
top-5 热点真实行动建议。Research：四年对照、2024 失败案例、时间序列（缺测带）、UTC/BJT、
Evidence Explorer、Demo Tour（10 步）。中英文、390px、键盘导航。

## 明确不可离线/受限的功能

1. Agent 完整工具模式（需后端 API）——离线无 Agent 对话，不提供虚构对话；
2. 仅 top-5 热点有真实行动建议（离线抓取）；其余 310 个陆地格网点击后
   行动面板显示 OFFLINE_DEMO_ACTIONS_NOT_AVAILABLE——不伪造建议；
3. 研究地图底图：无网络瓦片时显示本地坐标网格 + AOI + 站点/格点标注
   （简化背景，非街道地图——界面有说明）；
4. favicon 404（无影响）。

## 数据完整性

- 冻结科学制品 SHA-256 85a568dc55c14288e917…（完整校验）；
- research_dashboard_v1.1：19 源 = 16 VERIFIED / 1 KNOWN_MISMATCH（在案披露）/ 2 HASH_RECORDED_ONLY；
- 全部资产 SHA-256 见 assets_manifest.sha256。
