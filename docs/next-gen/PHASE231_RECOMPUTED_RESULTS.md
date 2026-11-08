# PHASE231_RECOMPUTED_RESULTS — 复算结果与版本边界

## 版本
- `phase22_isd_2025_original`：ISD 2025 历史基线（原样保留）。
- `phase23_ghcnh_2026_floor_matching`：Phase 2.3 初始结果（floor 匹配缺陷版本，原样保留）。
- **`phase231_recomputed`（本轮）**：results/phase231/。

## Phase 2.3.1 结果（方案 B 标准，n=144/144 全配对）
- vs 冻结 ERA5（32.03 km）：MAE 2.473 / RMSE 2.699 / MBE +2.005 / r 0.851
- vs 机场邻格点（7.28 km，Experiment 2）：MAE **1.845** / MBE **+1.308** / r 0.879 —— 空间错配贡献约 0.7 °C MBE、0.63 °C MAE
- 逐时匹配轨迹：temporal_matching_v2.csv（142+ 条，含偏移/类型/跨日标记）

## 日较差术语纠正
Phase 2.3 的 14.0/10.4 °C 为**窗口极差**。真实逐日日较差（北京时区）见 `day_range_statistics.csv`（station vs ERA5 逐日 tmin/tmax/range/diff）。

## 产物
temporal_matching_v2.csv / spatial_collocation_audit.json / validation_2026_recomputed.json / paired_work_windows_by_day.csv / day_range_statistics.csv / experiment2_airport_grid.json / run_manifest.json
