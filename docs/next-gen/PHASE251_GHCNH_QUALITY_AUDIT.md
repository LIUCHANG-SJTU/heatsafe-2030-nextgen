# PHASE 2.5.1 — GHCNh Quality Audit（Task G）

## 文档

官方质量码释义**未能取得**，状态维持 UNVERIFIED。

- `https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/` → HTTP 404
- `s3://noaa-ghcnh-pds/` 根前缀只有 `hourly/`，没有 `doc/`

因此代码 `1` 与 `2` **不翻译**成“通过”或“失败”。空字段保持 `UNKNOWN_EMPTY`，不是合格。

## 分级（夏季读取窗，含 ±1 天）

| 年 | 有效气温条数 | 有 QC 标签比例 | 空码 | 证据等级 |
|---|---|---|---|---|
| 2023 | 4449 | 100%（全部 `1`） | 0 | QC-LABELLED（语义仍未知） |
| 2024 | 4561 | 100%（`1`×4560，`2`×1） | 0 | QC-LABELLED（语义仍未知） |
| 2025 | 4681 | 95.75% | **199** | PARTIAL-QC |
| 2026 | 4663 | **0%** | **4663** | **QC-UNLABELLED** |

数值本身四年夏季窗口内均非空，且落在物理范围内（seasonal_v1 的单位检查）。
“数值有效”不等于“质控通过”。

## 2026 怎么用

不删除全部未知记录。删除会得到空样本，然后无法评价，这比保留并标注更差。
2026 的气温序列可用，证据等级是 **QC-UNLABELLED**：
温度数字在，质量标记不在。
跨年 −35% 的结论因此对 2026 多一层质量不确定性，
不能说成“质控筛选后的独立确认”。

报告类型分布已在 `results/phase25/ghcnh_summer_audit.json`（24 小时均有报告）。
本轮没有新的官方 source-code 释义可以补充。
