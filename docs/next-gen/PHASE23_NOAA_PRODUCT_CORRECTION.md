# PHASE23_NOAA_PRODUCT_CORRECTION — NOAA 数据产品纠偏

## 纠正确认
Phase 2.2 下载的 `noaa-global-hourly-pds` S3 桶属**旧版 ISD / Global Hourly**（NOAA 官方公告：已由 GHCNh 取代，更新止于 2025-08-24——与文件实测末行 2025-08-24T21:30 完全吻合）。因此 Phase 2.2 的"GHCNh 无 2026 数据"结论**错误**：那是旧产品无 2026，不是 GHCNh 无 2026。

## 官方 GHCNh 实测（S3 noaa-ghcnh-pds）
- 结构：`hourly/access/by-station|by-year/<年>/parquet|csv`、`hourly/doc/`（站点清单、列文档 PDF）。
- 站点 ID 体系不同：机场站 = `CHI0000ZSHC`（ICAO 派生）；城市站 = `CHU058457-1`（WMO 派生）。**ISD 58457099999 ≠ 直接映射**，经官方 station-list.csv 匹配确认。
- 文件：`hourly/access/by-year/2026/parquet/GHCNh_CHI0000ZSHC_2026.parquet` **存在（HTTP 200）**；CSV 格式该站无。
- 数据截至 2026-11-04（运行时实测）——每日更新属实。

## 下载记录
- URL：`https://noaa-ghcnh-pds.s3.us-east-1.amazonaws.com/hourly/access/by-year/2026/parquet/GHCNh_CHI0000ZSHC_2026.parquet`
- 获取时间：2026-11-08；许可：US NCEI 开放数据；SHA-256 记录于 run_manifest。

## 处置
旧 ISD 2025 实验整体保留为 `phase22_isd_2025_original` 历史基线；`io_ghcnh.py` 顶部加 LEGACY-ISD 警示标注（接口不变）；真 GHCNh 解析器独立为 `io_ghcnh_v2.py`。
