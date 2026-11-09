# PHASE 2.4.1 — ERA5 Extraction Correction（P0-A/P0-B 修复与独立核验）

## A1. 请求契约修复

新模块 `research/occupational_heat/cds_requests.py`：

- `validate_area(area, expect)`：强制 [N, W, S, E] 语义——N>S、W<E
  （显式跨日期变更线例外仅限近 180°）、经纬度合法域、
  经度跨度 ≤30°（结构性禁止意外全球环）、四角均在杭州机场参考点
  2° 内（结构性禁止提交错误区域）；
- `split_window_requests`：按（年,月）分片、片内只含真实日期——
  month×day 笛卡尔积在结构上不可能；
- `hourly_targets`：目标轴恰为 144 小时。

原 2026 请求 `[30.30,120.50,30.15,120.35]` 被该守卫拒绝（测试
`test_swapped_east_west_rejected` 固化）。

## A2. 跨月请求修复

2025/2026 各拆为两个显式片段：7 月 [27–31]、8 月 [1]，共 6 个真实日期、
合并后 144 小时。测试 `test_window_split_has_no_phantom_dates` 断言
碎片恰为 (7,[27..31]) + (8,[1])，无幻影日期。

## A3. 重下载与验收

脚本 `scripts/phase241/fetch_era5_airport_fixed.py`（免费官方 CDS，
`~/.cdsapirc`，密钥不打印）：

- 输出至独立目录 `data/external/era5_241/`（raw 分月 + 合并年文件），
  **旧 NetCDF 零覆盖**；下载时间、请求参数、SHA-256 落盘 download_log.json；
- 合并文件必须通过 `era5_qc.validate_downloaded_netcdf` 程序验收：
  时间戳唯一、恰为 144 窗口小时（无额外日期）、网格在请求区域内、
  t2m 覆盖完整、expver 合并、记录经度约定；
- 两年均 **通过全部验收项**（2026-11-09 下载，4 个分片各 24–32KB）。

## Task B — 空间配准重审（era5_spatial_audit_{2025,2026}.json）

两年候选表**完全一致**（2×2 网格，全部 144/144 有效）：

| 格点 | 距机场站 | 有效小时 |
|---|---|---|
| **30.2N / 120.4E** | **4.38 km** | 144/144 |
| 30.2N / 120.5E | 7.28 km | 144/144 |
| 30.3N / 120.4E | 8.53 km | 144/144 |
| 30.3N / 120.5E | 10.32 km | 144/144 |

**结论：机场真正最近格点为 30.2N/120.4E（4.38 km）**，取代 Phase 2.4
基于损坏提取的 30.2N/120.5E（7.28 km）。距离按 WGS84 haversine 球面计算。

## 独立交叉核验（已完成，此前"待核验"状态解除）

产品：`reanalysis-era5-land-timeseries`（独立 CDS 数据集、独立点选择路径）。
请求契约经 CDS catalogue form 实测确定：该集合使用 **`date` 范围参数**
（DateRangeWidget），不支持 year/month/day/time（MultiAdaptorNoDataError）；
下载恒为 ZIP 包装。

结果（point_crosscheck_{2025,2026}.csv / _comparison.json）：
- 两年均返回 lat=30.2（单行）、lon=[120.4, 120.5]——**独立证实 120.4E
  是官方 ERA5-Land 真实格点**；
- 与修正 area 提取的 30.2/120.4 序列逐时对比：**144/144 公共小时，
  MAE=0.0 °C，max|Δ|=0.0，r=1.0（两年均）**——两条独立产品路径
  在同一格点上序列逐位一致；
- 空间配准状态由"待独立复核"升级为 **已独立验证**。

## 产品差异记录

`reanalysis-era5-land-timeseries` 与 `reanalysis-era5-land` 均源自
ERA5-Land 逐时场；本次观测到的差异仅在请求形态与打包（date-range vs
y/m/d/t；ZIP vs 单文件），无数据值差异（r=1.0 证实）。若未来产品版本
更新（如 ERA5T 回填差异），manifest 中的 SHA 可复检。
