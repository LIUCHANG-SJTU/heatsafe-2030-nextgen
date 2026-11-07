# PHASE20_DATA_SOURCE_AUDIT — 多时相数据源审计

日期：2026-11-07 · 全部结论来自真实文件与 metadata 检查，无文件名推测。

## 1. 核心结论

**当前数据只包含一个独立主观测时点。** 不存在可比较的多时相 Landsat/Sentinel-2 数据；ERA5 有一条 1991–2020 气候基线可作为统计背景，但那是气候平均而非独立天气事件。

## 2. 逐文件审计

### Landsat（地表温度）
| 文件 | 时间 | 结论 |
|---|---|---|
| `data/provenance/landsat/scenes/LC09_L2SP_119039_20260731_02_T1.metadata.json` | **2026-07-31 单一过境** | 唯一 LST 时点；scene_id/product_id/platform/acquisition_datetime 齐全 |
| `data/processed/landsat/landsat_lst_pilot_2026.json/.parquet` | 同上 | 从该单场景聚合到 250 m 格网 |

### Sentinel-2（植被）
| 文件 | 时间 | 结论 |
|---|---|---|
| `data/processed/sentinel2/sentinel2_vegetation_pilot_2026.*` + `selected_scene.json` | 单场景 | 绿地比例代理，同一事件窗 |

### ERA5-Land
| 文件 | 时间范围 | 结论 |
|---|---|---|
| `data/processed/era5/era5_event_2026.parquet` | 2026-07-31（144 小时窗） | 同日事件背景；变量 air/dewpoint temperature（K/°C） |
| `data/processed/era5/era5_baseline_1991_2020.parquet` | 1991–2020（262,992 行） | 30 年气候基线（统计背景，不是独立事件） |
| `data/provenance/era5/*.metadata.json` | — | dataset_id=reanalysis-era5-land-timeseries，CC-BY，最近格点 30.200/120.100 |

### 制品内时间戳
`aoi.event`：date=2026-07-31，landsat_scene_id=LC09_L2SP_119039_20260731_02_T1，选择方法 MAX_TEMPORAL_SEVERITY_AFTER_LANDSAT_QA（搜索窗 2026-06-01→08-20 内选定）。`temporal_context`：ERA5 单格点（30.211/120.093 → 最近点 30.200/120.100）。

## 3. 科学裁定（Task F 第 1–4 问）

1. **独立观测时点数：1**（Landsat 2026-07-31 过境；ERA5 同日为再分析背景）。
2. **时点间可比性：不适用**——无第二个 Landsat/Sentinel 时点；ERA5 基线是气候均值，与单日事件的差异是"事件距平"，不是两次观测可比。
3. **可更新变量**：未来可下载其他日期 Landsat 过境（同一 AOI 每约 16 天窗口）；**当前管线中不可更新**：制品内全部指标。
4. **尺度对应**：LST 100 m 热红外源 → 250 m 格网（方法 FRACTIONAL_AREA_COUNT_TRANSFER 族）；ERA5 ~9 km 单格点 → 全 AOI 共享时间背景（制品明确声明"no artificial 250 m spatial variation is created"）。9 km ≠ 250 m 测量。

## 4. 对工程决策的约束

- **不得**实现 compare_time_slices 的结果功能（无两个可比时点）；
- **不得**用 2026-07-31 与 1991–2020 均值的差宣称"历史趋势"；
- 数据接入适配器（C4 计划中的 data.cma.cn 小时数据）是唯一诚实的时间维度扩展路径，需注册下载，本阶段未执行（避免未经审核的大数据下载）。
