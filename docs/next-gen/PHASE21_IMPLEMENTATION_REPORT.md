# PHASE21_IMPLEMENTATION_REPORT — 实施报告

> 状态（Phase 2.1.1 纠正后）：以下严格区分**已编写**（代码存在但未运行）与**已验证**（有真实运行输出）。除特别标注外，本文所列均为「已编写，待验证」；验证命令清单见文末。

## 一、审计结论（已完成——基于真实文件 Read，不依赖命令）

| # | 审计项 | 结论（来源文件） |
| --- | --- | --- |
| 1 | Landsat 精确 UTC 时间戳 | 存在：`acquisition_datetime=2026-07-31T02:31:22.083707Z`，UTC 毫秒精度；采集（07-31）/产品处理（product_id 内嵌 2026-08-01，Phase 2.1.1 起不做切片断言，标 null+unverified 说明）/下载（2026-08-25）三类时间独立 |
| 2 | ERA5 请求窗口 | `2026-07-27/2026-08-01` = 144 小时逐小时窗口（证实日志疑问）；实际 Parquet 覆盖由生成器实测（pandas 读时间列：最早/最晚/唯一戳数/缺测/重复/整点规律），不可用时 status=UNKNOWN 如实标注 |
| 3 | ERA5 基线权威值 | `1991-01-01/2020-12-31`（baseline.metadata.json 实读；旧「12-30」写法源自已删除的 TS 文案硬编码） |
| 4 | WorldPop | `year=2026` 年度模型估计（`worldpop_R2025A_2026_100m`，100 m） |
| 5 | Sentinel-2 | 场景元数据文件存在；数量与时间字段待生成器运行输出，不预填 |
| 6 | 一致性强制 | 制品 event.date 必须等于 Landsat 采集日期；Landsat 日期必须落在 ERA5 窗口内（datetime/date 统一后比较） |

## 二、修复的真实错误（Phase 2.1.1）

1. **datetime/date 类型比较 TypeError**（用户复核发现）——`era5_start <= acquisition_dt.date() <= era5_end.date()` 统一为 date 类型比较；新增不含该日期的窗口回归用例。
2. **输出目录违规**：生成器原写原始比赛仓 → 改为 `--source/--output` 显式参数（原始仓只读，输出默认流向 Next-Gen 树；happy-path 测试断言源树 mtime 不变）。
3. **product_id 切片断言处理日期** → 不再断言，置 null+unverified 说明。
4. **`files[0]` 无条件选取** → WorldPop 用 HZP-WHOLE-AREA.json 确定性选取 + 跨文件年份冲突检测（冲突 fatal）；ERA5 parquet 多候选 fatal；Landsat 圆满处理场景数≠1 fatal。
5. **A5 可移植性** → argparse（--source/--output 必填），测试在临时目录直接调参执行，不再改写脚本源码字符串。
6. **API 契约修正**：`/api/v1/demo` 不变；`/api/v1/data-times` 改为 `{...data, evidence:[...]}`（此前只返回 data，与文档不符）。
7. **Python 消费路径**（A1）：优先 Next-Gen 树清单，回退制品相邻；缺失→受控降级。

## 三、执行状态（Phase 2.1.1 验收后更新）

权限模式切换后阻塞解除，全部执行项完成（详见 PHASE21_FINAL_ACCEPTANCE.md）：

1. 生成器已实际运行，输出位于 `data_derived/temporal_inventory_v1.json`（首次运行经 Phase-1.5 测试符号链接穿透写入原始仓的违规已纠正，见 FINAL_ACCEPTANCE）
2. 清单已复制到 Worker 数据目录（双端 SHA 一致 d3a20964…）。
3. 已执行：Worker tsc ✅、FE tsc ✅、Vite build ✅、npm test 40/40 ✅、pytest 449/449 ✅（含 9 项新负面测试）。
4. 已执行：`/api/v1/data-times` 端到端 ✅（HTTP 200、quality OK、4 records、12 evidence、ERA5 actual=FULL/144）。
5. Git 提交完成（逐文件审查，未用 git add -A）。
6. 页面截图：无浏览器设施，如实标注**未验证**。

## 四、职业暴露数据方案要点

CMA 東杭州站 58457（免费实名注册即可得，真实站点点观测）为 Phase 2.2 首选；已下载 ERA5 仅作曲线形状核验代理；POI/健康/LBS 数据暂不可得，如实标注。不生成职业风险地图或 WBGT 结果。
