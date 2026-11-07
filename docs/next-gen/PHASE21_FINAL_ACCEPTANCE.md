# PHASE21_FINAL_ACCEPTANCE — 最终验收报告

> 状态：**COMPLETED**（Phase 2.1.1，2026-11-07 实际执行回填）。

## 执行结果（全部真实运行输出）

| # | 步骤 | 结果 |
|---|---|---|
| 1 | 生成器运行 | ✅ `wrote data_derived/temporal_inventory_v1.json` |
| 2 | 清单复制到 Worker | ✅ `cloudflare/data/processed/analysis/temporal_inventory_v1.json` |
| 3 | 双端清单 SHA-256 一致 | ✅ `f3585f5ce438cc0630b5a830…`（两端逐字相同） |
| 4 | 冻结制品未变 | ✅ `85a568dc55c14288…` |
| 5 | 生成器负面测试 | ✅ 9/9 |
| 6 | Python 全量 | ✅ 449 项，0 失败 |
| 7 | 双端 tsc | ✅ Worker TS_OK；前端 FE_TS_OK |
| 8 | 前端构建 | ✅ Vite `✓ built in 2.50s` |
| 9 | Worker 全量测试 | ✅ 40/40（runtime 4+parity 6+differential 6+static 1+evidence 6+multiturn 8+provider 契约 9） |
| 10 | API+Evidence 端到端 | ✅ HTTP 200、quality OK、4 records、12 evidence（全部 TEMPORAL_INVENTORY_V2、合法 E 编号） |
| 11 | 回归矩阵 | ✅ dev105=100%、holdout150=100%（误拒 0）、变形 50/50 |
| 12 | Git 提交 | ✅ 见下 |
| 13 | 页面截图 | ⬜ **未验证**（无浏览器设施；人工验收 9 步见 PHASE21_UI_VALIDATION.md） |

## 报告字段

1. **提交号**：Worker `f788529`；Python 见最新提交（temporal governance + docs）。
2. **冻结制品 SHA-256**：`85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da`（未变）。
3. **时间清单 SHA-256**：`f3585f5ce438cc0630b5a830…`（双端一致）。
4. **ERA5 实际时间范围**：请求 `2026-07-27/2026-08-01`（144h）；**实测** `2026-07-27T00:00Z → 2026-08-01T23:00Z`，唯一时间戳 **144**、无效 0、重复 0、整点规律 ✓、缺测小时 0、requested_vs_actual=**FULL**（时区 UTC）。
5. **时间核查**：Landsat `2026-07-31T02:31:22.083707Z`（UTC datetime 级，处理日期不做切片断言=null+说明）；Sentinel-2C `2026-07-31T02:35:51.025000Z`（较 Landsat 晚 4.5 分钟的近同时观测）；WorldPop 参考年 2026（年度模型估计）；跨文件一致性：制品内 `landsat_acquisition_time` 与场景元数据逐字相等 ✓，`era5_reference_time=03:00Z`（过境后 28.6 分钟）、`event_window_complete=true`。
6. **修复的真实错误**：datetime/date TypeError；输出目录违规（symlink 穿透写入原始仓——已迁移至独立 `data_derived/` 真实目录并从原始仓删除）；product_id 切片断言；`files[0]` 不确定性；硬编码主目录；API 缺 Evidence；Python 消费路径；**运行时新发现并修复**：ERA5 Parquet 时间维度是 DatetimeIndex 而非列；Timedelta/numpy 兼容；时区 naive/aware 集合交集 bug；双端字段名未对齐 V2 契约（requested_coverage_*）；tool_capabilities V1 字段集。
7. **Python 测试**：449/449 通过，0 失败。
8. **Worker 测试**：40/40 通过，0 失败（含 provider 契约 9/9、多轮 8/8、Evidence e2e 6/6）。
9. **TypeScript/React 构建**：Worker tsc ✅、FE tsc ✅、Vite build ✅。
10. **API+Evidence**：✅（见 #10 行详情；降级契约亦验证：清单缺失 → INCOMPLETE+空记录+零日期）。
11. **UI 实际验收**：代码完成、tsc/build 通过；**截图未验证**（无浏览器设施），人工验收 9 步已提供。
12. **未解决问题**：页面截图；Python 独立 multiturn 测试文件；fraction 单位校验；开发仓远程备份（待批准）。
13. **Phase 2.2 建议**：CMA 58457 站注册下载 → provenance 入库 → 与 ERA5 144h 曲线一致性核验 → 建筑工时错峰代理指数（RESEARCH_ONLY/MODEL_ESTIMATE）。

## 过程违规与纠正（如实记录）

生成器首次运行时输出经 nextgen 内的**测试符号链接**穿透写入了原始仓 `data/processed/analysis/`（gitignored 新文件，未触碰任何冻结结果）。发现后立即：迁移清单至独立真实目录 `nextgen/data_derived/`、从原始仓删除该文件（`git status` 复核 0、目录内无 temporal 残留）、Python 消费路径改为 data_derived、happy-path 测试保留 mtime 只读断言。
