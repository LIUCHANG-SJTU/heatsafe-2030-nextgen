# PHASE 2.7 — Evidence Explorer

Evidence tab 新增三个逐级追溯案例（details 折叠面板），链条绑定真实契约字段：

1. **2026 完整夏季 MAE**：展示值（n=2207）→ phase25 cross_year_evaluation + phase251 复核
   → pairs_2026.csv（2207h, match_to_targets ±30min）→ GHCNh × ERA5-Land 30.2N/120.4E
   → 偏差 +1.2475 仅 2023 训练 → 2026 QC-UNLABELLED 限制；
2. **2024-08 负迁移**：monthly[8] → year_2024_negative_transfer.json → pairs_2024.csv
   → 过校正根因（+1.2475 vs +0.4835）→ 历史选择未改写声明；
3. **R16-C13 top-1 格网**：risk_score 90.189 → 冻结制品（全 SHA）→ 九项工具来源
   → 相对风险适用范围（研究校准未接入评分）。

上游文件不在离线包内的（phase25/251 JSON），链条中给出路径与其所在 Manifest
（dataset_manifest/release_manifest），并注明"离线包内为校验记录，非原件"。
Chromium 实测：3 案例渲染 + manifest 失配披露可见（e2e id=14）。
