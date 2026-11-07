# PHASE20_TEMPORAL_DATA_CONTRACT — 时空数据契约（已实现）

日期：2026-11-07 · 实现载体：`get_data_times` 工具（方法标记 TEMPORAL_INVENTORY_V1，双端）

## 1. TimeAwareDataRecord 契约字段

| 字段 | 类型 | 示例（Landsat 记录） |
|---|---|---|
| record_id | string | `landsat_lst_2026-07-31` |
| source_product | string | `LANDSAT_9_C2_L2_SP` |
| variable | string | `land_surface_temperature` |
| unit | string | `°C` |
| observation_time / valid_time | ISO 日期 | `2026-07-31`（UTC 约定；展示层转北京时间） |
| spatial_resolution | string | `100 m thermal source aggregated to 250 m grids` |
| temporal_resolution | string | `single overpass` |
| **data_mode** | 枚举 | `REAL_OBSERVATION` |
| quality | string | `QA-screened in the M2 pipeline` |
| scene_id / provenance 指针 | string | scene 元数据文件路径 |

## 2. data_mode 枚举（展示与 Evidence 不得混淆）

| 值 | 定义 | 当前使用记录 |
|---|---|---|
| `REAL_OBSERVATION` | 真实观测 | landsat_lst_2026-07-31 |
| `REANALYSIS` | 再分析估计 | era5_event_2026-07-31、era5_baseline_1991_2020 |
| `FORECAST` | 预报 | 无（未接入预报数据） |
| `MODEL_ESTIMATE` | 模型估计 | 无（预留职业暴露研究接口） |
| `SCENARIO` | 情景计算 | 无（情景守卫拒绝生成） |
| `DEMO` | 演示数据 | 无（产品声明 REAL，不允许混入） |

## 3. 已实现工具：get_data_times

- **只读**，返回 3 条记录 + 6 条证据（observation_timepoint_count=1、multi_temporal_comparison_available=false、time_scope_limitation、3×data_time_record）；
- 证据带 `method=TEMPORAL_INVENTORY_V1`，可进入既有 Evidence 侧边栏；
- `comparison_available=false` 是**硬编码的科学声明**：底层只有一个可比时点，禁止开启对比功能；
- 时区约定：记录存 UTC 日期；中文展示"2026-07-31（Landsat 过境 + 同日 ERA5 事件）"。

## 4. 路由与守卫

时间类问题（数据是什么时间的/观测时间/observation time/when was…）→ `get_data_times`；DOMAIN 信号表含 时间/观测/采集/时点；情景/预报类问题仍被 scenario 守卫优先拦截（边界优先于时间说明）。

## 5. 双端一致

TS `src/tools.ts dataTimesTool()` 与 Python `query_service.data_times()` 字段一一对应（record_id/variable/unit/data_mode/valid_time 全同）；oracle 重新生成后 33+4 用例逐字节一致；工具数契约 8→9 显式变更，测试已同步。
