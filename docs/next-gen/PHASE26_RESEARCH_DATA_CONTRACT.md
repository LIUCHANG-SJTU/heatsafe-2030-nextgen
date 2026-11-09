# PHASE 2.6 — Research Data Contract

## research_dashboard_v1

- 生成器：`scripts/phase26/build_research_dashboard.py`（可重复执行，纯本地，无网络）
- 制品：`research/occupational_heat/data_derived/research_dashboard_v1/research_dashboard_v1.json`（357 KB）+ `release_manifest.json`
- 前端副本：`frontend/public/research/research_dashboard_v1.json`（**逐字节一致**，双 SHA `ad7859cf5af5de8a…` 核对）
- 页面：`#/research/validation`（哈希视图切换，与生产仪表盘数据域隔离）

## 来源（全部 SHA-256 验证后才消费）

| 类别 | 文件 |
|---|---|
| 冻结配对 | seasonal_v1/pairs_2023..2026.csv |
| Phase 2.5 | cross_year_evaluation.json, model_selection.json, occupational_exposure_windows.json |
| Phase 2.5.1（权威） | timezone_corrected / strict_nonexposed / year_2024_negative_transfer / bootstrap_sensitivity / bias_distribution_by_year / ghcnh_qc_audit / manifest_integrity_audit |
| 数据集 | seasonal_v1/dataset_manifest.json |
| 空间 | heatsafe_demo_v1_2026.geojson（冻结制品伴生文件，400 格网角点推 AOI） |

生成器 fail-loud：任何源文件缺失、2023 偏差漂移 >0.001、格网多边形 <300、schema 段缺失、年度样本 <2000 → exit 6，不发布。

## 契约字段（每条研究数据可追溯）

`research_version / source_product / source_sha256 / data_quality_status / observation_station / station_coordinates / era5_grid_coordinates / observation_period / train_year / validation_year / test_year / sample_count / metric_name / metric_unit / raw_metric_value / corrected_metric_value / method_version / evidence_ref / limitation_flags` —— 以 meta.sources + evidence 索引 + limitation_flags 实现；前端运行时再校验一遍（`validateDashboard`），失败即渲染错误屏，不渲染数字。

## 已知问题披露（写在 meta.known_issues，页面"证据与QC"可见）

1. **seasonal_v1 manifest 失配**（validation_report.json 1/44）——disclosed_not_silent，指向 manifest_integrity_audit.json；
2. **2026 QC 全空**（QC-UNLABELLED/UNVERIFIED）；
3. **回顾性而非前瞻盲测**。

## 禁止事项的执行

- 前端无硬编码研究数值（组件全部从契约读数；测试断言数值来自 payload）；
- 无模拟数据；未重复下载任何原始数据；未覆盖 seasonal_v1 与历史 results。

## 旧昼夜数字防误用

Phase 2.5 UTC 分组结果**不进入**制品。`day_night` 段只含 Phase 2.5.1 北京时间值，
并在 `phase25_utc_bug` 字段与页面横幅声明旧数字作废。
