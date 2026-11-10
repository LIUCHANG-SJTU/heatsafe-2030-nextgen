# PHASE 2.7 — Time Series Gap Validation

`chunkByIndex`（按有效点索引）已替换为 `timeBins`（按真实时间戳分箱）：
- bin 边界 = 真实首/末观测时刻（不是中点）；全局极值保留其真实时间窗；
- 相邻有效记录间隔 >2 小时 → `gapBefore` 标记 → 图上绘制浅橙色缺测带并断开；
- 守恒断言升级：首/末**时间戳**必须位于 bin 边界（此前只查点数与极值）。

Chromium 实测（2025 夏季真实数据）：缺测带 3 处可见，图注
"each mark spans its real time window (min–max); a tinted band marks a gap
longer than 2 h — no interpolation; 2203 valid of 2203 points"。
Vitest 覆盖：00-05 缺测样例（02:00-04:00 判为 gap）、24h 空洞、单点、重复时间戳、
长缺测守恒。详见 charts.test.tsx 与 e2e id=12。
