# PHASE21_SOURCE_MANIFEST — 可核查来源清单（Source Manifest）

> 状态（Phase 2.1.1 纠正）：生成器与消费代码**已编写**；清单制品**尚未实际生成**（工具沙箱安全分类器阻塞 Bash，待权限恢复后执行 `build_temporal_inventory.py` 并核验）。本文档描述的是已实现的契约，不声明任何"已运行/已通过"。

## 架构

- **派生制品**：`data_derived/temporal_inventory_v1.json`（TEMPORAL_INVENTORY_V2；独立真实目录——不写原始比赛仓，也不经任何符号链接），由 `scripts/phase21/build_temporal_inventory.py` 生成。**Phase 2.1.1 修正**：输入（只读原始仓）与输出（Next-Gen 仓）通过显式 `--source/--output` 参数指定——生成器不再写原始比赛目录，也不再硬编码开发者主目录。
- **消费**：Worker esbuild 打包该 JSON；Python `data_times()` 优先读 Next-Gen 树内清单、回退制品相邻路径；缺失/字段缺失 → `quality_flag=TEMPORAL_METADATA_INCOMPLETE` + 空记录。**双端读同一文件**。
- **冻结边界**：清单为独立新增制品，不触碰冻结制品（其 sha256 被写入清单供核对）。

## 记录字段（契约；值以实际生成为准）

| 记录 | 时间字段 | 数据类型 | 来源 |
|---|---|---|---|
| landsat_lst_<date> | observation_time_utc（datetime_utc 精确级）；product_processing_date=**null**（不做 product_id 切片断言，附 unverified 说明）；retrieved_at | REAL_OBSERVATION | landsat/scenes/（恰好 1 份，否则 fatal） |
| era5_event_<start>_<end> | requested_coverage_start/end/hours（144）+ **actual_coverage**（从 era5_event_*.parquet 时间列实测：最早/最晚/唯一戳数/缺测/重复/整点规律/UTC；parquet 缺失或 pandas 不可用 → status UNKNOWN 如实标注；多候选 parquet → fatal） | REANALYSIS | era5/event.metadata.json + processed/era5 parquet |
| worldpop_reference | reference_year（HZP-WHOLE-AREA.json 确定性选取；与其他 HZP-*.json 年份冲突 → fatal） | MODEL_ESTIMATE | worldpop/ |
| era5_baseline_climatology | reference_period——**权威值以 baseline.metadata.json 实测为准：`1991-01-01/2020-12-31`**（此前的 12-30 写法源自旧 TS 文案硬编码，已随硬编码一并消除） | REANALYSIS | era5/baseline.metadata.json |
| optical_scenes | 逐场景 observation_time + time_precision（datetime/date/unknown） | REAL_OBSERVATION | sentinel2/scenes/（**数量待生成器实际运行输出**，本文档不预填） |

## 一致性校验（生成器强制）

- Landsat 日期（datetime→date 统一类型后）必须落在 ERA5 窗口内——修复了 datetime 与 date 直接比较的 TypeError。
- 制品 event.date 必须等于 Landsat 采集日期。
- 只读约束：happy-path 测试断言源树 mtime 集合在生成前后不变。

## 可审计链条

原始文件（provenance checksum）→ 处理管线（M1–M4C + QA 策略）→ 冻结制品（sha256）→ temporal_inventory_v1.json（含 artifact_sha256）→ `get_data_times` Evidence（TEMPORAL_INVENTORY_V2）→ `/api/v1/data-times` → 前端角标。

**Phase 2.1.1 API 契约修正**：`/api/v1/data-times` 返回 `{...data 字段, evidence:[...]}`——既有前端字段保持兼容，同时补上 Evidence 数组（此前实现只返回 data，与文档声明不符，已修复；端到端核验待命令恢复后执行）。
