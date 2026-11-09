# PHASE 2.6.1 — Chart Numeric Correctness（P0-C/P0-D/Task G）

## 缺失值不再伪装成零（P0-C）

v1 的 `metricOf(...) ?? 0` 系列已逐处清除（Overview/DayNight/Exposure/Uncertainty）。
新契约：`value: number | null`——null = MISSING/NOT_COMPUTED/NOT_APPLICABLE。
GroupedBars 对 null 渲染 **N/A 文本**，不产生柱、不参与坐标范围、不产生虚假优势。
图注固定写明 "N/A = metric missing/not computed (never shown as zero)"。
测试：`missing metric renders N/A text, not a zero-height fake bar`。

## 带符号柱图坐标系（P0-D）

v1 的 `zeroY = H - padB - H*0.18` 与 `scale(v) = H - padB - ...` 不一致，正负混合会画错。
新实现：单一 `scale(v)`，`scale(0) === 零轴线`。上下份额按数据自动分配
（混合 0.5/0.5；纯正 0.9/0.1；纯负 0.1/0.9），|v|=vMax 恰好落在绘图边界。
全部值相等时 vMax 取 0.0001 下限，无除零；零值柱高 ≤1.5px（可见但不冒充非零）。

确定性测试：`[-2,-1,0,1,2]`——负柱顶边贴零轴、正柱底边贴零轴、|−2| 高度 ≈ 2×|−1|、
纯负数据零轴位于顶部区域。真实数据浏览器验证：2025 MBE A=+1.39（向上）、
B=+0.14（向上短柱），六天窗 C 缺失显示 N/A（v11_mbe_signed_bars.png）。

## 降采样守恒（Task G）

v1 的 `t < cutoff` 可能丢最后一点。新实现**按索引分块**（ceil(n/nBins)），
首点、末点、全局极值、点数全部守恒（`assertSeriesConservation` 测试：
一般序列/单点/重复时间戳/长缺测四类输入全部零违例）。
图注明确"each bin shows its min–max RANGE (not a continuous raw line)"，
缺测保持空缺，不连线成连续观测。浏览器实测图注 "2203 raw points"。
