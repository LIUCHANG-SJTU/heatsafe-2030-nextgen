# PHASE 2.6.1 — Timezone Interaction（Task F）

v1 的 `fmt()` 从未被图表调用（`void fmt`），UTC 复选框只改自身状态。

## 修复

LineChart 新增真实时间轴刻度（5 个刻度）与 `formatTime` 注入。
TimeseriesTab 按开关传入两种格式化器：

- BJT（默认）：`2025/6/1 08:00`（Asia/Shanghai）
- UTC：`2025-06-01 00:00Z`（ISO + Z 后缀）

浏览器实测（同一数据点）：**08:00 BJT ↔ 00:00Z**，标签真实切换（changed=true），
数据点本身无偏移（同一 epoch）。截图 v11_timeseries_utc.png。

## 筛选时区一致性

日期范围筛选**始终按北京时间本地日期**解释（`+08:00` 固定），
开关只改变显示。图下说明文字随开关明确标注当前轴时区与筛选时区，
消除"显示时区 ≠ 筛选时区"的隐患。跨日界测试：UTC 23:00 → BJT 次日 07:00
（vitest `test_beijing_day_night_not_utc` 家族 + 轴标签测试）。
