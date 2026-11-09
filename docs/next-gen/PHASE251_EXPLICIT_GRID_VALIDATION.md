# PHASE 2.5.1 — Explicit Grid Validation（P0-C）

## 问题

`fetch_era5_summer_point.extract_series()` 把两个经度（120.4 与 120.5）
放进同一个 DataFrame，再用 `groupby(level=0).first()`。
选中哪个格点取决于行顺序，不是地理坐标。

## 修复

按坐标显式选择 30.2N / 120.4E：

- 目标不在文件里 → `RuntimeError`，不退回另一格点。
- 目标全为 NaN → `RuntimeError`，不换格点。
- 经度轴顺序反转时仍选 120.4（测试 `test_explicit_cell_survives_reversed_longitude_order`）。

## 与归档 CSV 逐时比较

| 年 | 小时 | 不一致小时 | 最大绝对差 °C |
|---|---|---|---|
| 2023 | 2208 | 0 | 0 |
| 2024 | 2208 | 0 | 0 |
| 2025 | 2208 | 0 | 0 |
| 2026 | 2208 | 0 | 0 |

**逐位一致。** 旧的 `first()` 在这批文件里碰巧先遇到 120.4。
Phase 2.5 的 MAE **没有**被格点顺序影响。
seasonal_v1 不重建。

审计文件：`results/phase251/explicit_grid_selection_audit.json`。

## 验证器缺口

seasonal_v1 的 `grid_cell_correct` 只检查 CSV 里写下的常量
`era5_grid_latitude == 30.2`。它发现不了“常量写对了、序列却来自 120.5”。
本轮的逐时比较补上了这一层。验证器本身未改 seasonal_v1 的 7 项
（那会改变已归档的 validation_report）；新检查在测试与 phase251 审计里。
