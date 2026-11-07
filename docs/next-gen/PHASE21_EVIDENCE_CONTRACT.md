# PHASE21_EVIDENCE_CONTRACT — 时间 Evidence 契约与负面测试

> 状态（Phase 2.1.1 纠正）：契约与测试代码**已编写**；测试**尚未运行**（Bash 被权限服务阻塞）。运行结果以实际输出为准，本文不预填通过声明。

## get_data_times 契约（TEMPORAL_INVENTORY_V2）

**Evidence 字段**（`source_component="DATA_TIMES"`，`method="TEMPORAL_INVENTORY_V2"`）：

| metric | 含义 | unit |
|---|---|---|
| satellite_event_count | 独立卫星热事件数 | events |
| comparable_lst_timepoint_count | 可比 LST 时点数 | timepoints |
| multi_temporal_comparison_available | 多时相对比可用性（=false 硬声明） | — |
| era5_coverage_hours | ERA5 请求窗口覆盖 | hours |
| population_reference_year | 人口模型参考年 | year |
| time_precision_statement | 时间精度总声明 | — |
| data_time_record × N | 逐记录引用 | — |

**quality_flag**：`OK` / `TEMPORAL_METADATA_INCOMPLETE`（清单缺失或关键字段缺失；后者 records=[]、零日期输出）。

**API 契约（Phase 2.1.1 修正）**：`/api/v1/data-times` 返回 `{...data, evidence:[...]}`——既有字段兼容 + Evidence 数组；前端 `TemporalInventoryResponse.evidence?: TemporalEvidenceRecord[]` 类型已同步。端到端断言（响应含非空 evidence 且 method=TEMPORAL_INVENTORY_V2）**待命令恢复后执行**。

**兼容性**：旧 `observation_timepoint_count` 由 satellite_event_count + comparable_lst_timepoint_count 替代；`comparison_available=false` 保持（仅 1 个可比 LST 时点）。

## 负面测试（test_phase21_temporal_inventory.py，重写后 9 项）

| 异常 | 预期 |
|---|---|
| Landsat acquisition_datetime 缺失 | exit 2，无制品 |
| 采集时间非 UTC（+08:00） | exit 2 "not UTC" |
| ERA5 窗口倒置 | exit 2 "inverted" |
| ERA5 窗口不含 Landsat 日期（**datetime/date 类型修复回归**） | exit 2 "outside ERA5 window" |
| WorldPop 参考年缺失 | exit 2 |
| WorldPop 年份冲突（跨文件） | exit 2 "conflict" |
| Landsat 场景元数据 ≠1 | exit 2 "expected exactly 1" |
| 正常路径 | 精确 UTC + requested 144h + 参考年 2026 + baseline=1991-01-01/2020-12-31 + processing_date=null(unverified) |
| 只读约束 | happy-path 断言源树 mtime 集合不变（生成器绝不写原始仓） |

消费端（双端）：清单缺失 → quality_flag=TEMPORAL_METADATA_INCOMPLETE、records=[]、Evidence 仅质量标记。

## 已知局限（如实）

- people/fraction 单位错配独立校验（Phase 1.8 已做 people；fraction 待扩展）不在本契约内。
- 百分位容差窗口的鲁棒性未系统测试。
- Python 端独立 multiturn 契约测试文件仍缺（schema 已镜像）。
