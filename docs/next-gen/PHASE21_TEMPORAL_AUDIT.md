# PHASE21_TEMPORAL_AUDIT — 时间元数据逐文件审计

方法：逐一读取真实 provenance 文件（Read 全文），不依据文件名或既有文档推断。

## 1. Landsat 9（主卫星事件）

| 字段 | 真实值（来源：`data/provenance/landsat/scenes/LC09_L2SP_119039_20260731_02_T1.metadata.json`） |
|---|---|
| 采集时刻 | **`2026-07-31T02:31:22.083707Z`（精确 UTC 时间戳，存在）** |
| 平台/场景 | landsat-9 / LC09_L2SP_119039_20260731_02_T1 |
| 产品处理日期 | product_id 内嵌 `20260801`（次日处理，区别于采集） |
| 下载时间 | retrieved_at `2026-08-25T05:42:11Z` |
| 热红外分辨率 | asset_gsd 100 m（聚合到 250 m 格网） |
| QA 策略 | QA_PIXEL bits 0-5 排除（含云/阴影/雪） |
| 校验和 | stac_item/st_window/qa_window 三份 sha256 |

结论：**卫星采集时间有精确 UTC 时间戳**，三类时间（采集/处理/下载）可区分。旧实现只用日期 `2026-07-31` 且含硬编码回退——Phase 2.1 已改为读取精确时间戳。

## 2. ERA5-Land 事件背景

| 字段 | 真实值（`data/provenance/era5/event.metadata.json`） |
|---|---|
| 请求窗口 | **`2026-07-27/2026-08-01`（6 天 = 144 小时逐小时，证实日志疑问）** |
| 时间分辨率 | hourly |
| 变量/单位 | 2m_temperature, 2m_dewpoint_temperature（K） |
| 空间选择 | CDS 最近 0.1° 格点（返回 30.20, 120.10）≈ **9 km，非 250 m 测量** |
| 许可/延迟 | CC-BY；再分析有发布延迟 |

**纠偏确认**：Phase 2.0 将整个窗口标为单日 `2026-07-31` 属过度简化。Phase 2.1 起按 `coverage_start/coverage_end/coverage_hours_approx` 表达。

## 3. ERA5-Land 气候基线

`date_range: "1991-01-01/2020-12-30"`（30 年气候基线，hourly，同一 9 km 格点）。属统计参考期，非观测事件。

## 4. WorldPop 人口

`worldpop_R2025A_2026_100m`，**year=2026**，100 m，CC BY 4.0，2026-08-25 API 检索。性质为**年度网格人口模型估计**——不得称为事件日观测。

## 5. Sentinel-2

`data/provenance/sentinel2/scenes/` 存在场景元数据文件；生成器（`build_temporal_inventory.py`）对每个场景逐一读取 `datetime/acquisition_datetime/date` 字段并如实记录 time_precision；无时间字段的场景标 `time_precision:"unknown"` 并附 quality_note。（Bash 恢复后由生成器输出填充最终清单——不在本文档手填。）

## 6. 生成器强制校验（负面对策）

`scripts/phase21/build_temporal_inventory.py`：缺字段/非 UTC/窗口倒置/Landsat 日期不在 ERA5 窗口内/场景数≠1/制品事件日期与 Landsat 不一致 → **exit 2 拒绝产出**；三份时间（采集/处理/下载）独立字段；制品 sha256 写入清单。负面测试 `test_phase21_temporal_inventory.py` 覆盖 8 类异常。

## 7. 观测时点定义修正

`observation_timepoint_count=1` 的旧表述有歧义 → 拆分为：`satellite_event_count=1`（独立卫星热事件）、`comparable_lst_timepoint_count=1`、`reanalysis_coverage`（144 h 窗口）、`population_reference_year=2026`、`baseline_period=1991-2020`。旧字段保留兼容并附准确说明。
