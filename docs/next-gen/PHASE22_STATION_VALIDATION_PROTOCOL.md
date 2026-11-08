# PHASE22_STATION_VALIDATION_PROTOCOL — 站点-再分析验证协议

## 输入
- 观测：GHCNh 58457099999（XIAOSHAN 机场站）年度 CSV，S3 开放下载。
- 再分析：CDS reanalysis-era5-land 最近格点（30.2N/120.4E），NetCDF。

## 对齐规则
1. 全部 UTC；展示层可转北京时间（Asia/Shanghai）。
2. GHCNh 小时化：每 UTC 小时保留最高优先级报告（FM-15>FM-12>FM-16），防 SPECI 重复计数。
3. 配对：UTC 小时内连接（inner join），无插值、无补齐。
4. 单位：TMP/DEW 十分位 °C 转换；ERA5 K→°C。

## 指标
MAE / RMSE / MBE(站点−ERA5) / Pearson / 日较差差 / 最热时点残差；**n_eff（AR1）必须与 n_pairs 并列报告**。

## 门槛与失败模式
- 缺测率 >5% 的窗口 → 标记 PARTIAL，不宣称完整验证。
- 完全无外部观测 → 结果文档必须写明"外部验证尚未执行"。
- 时间倒置/非法时间戳 → 管线 fail-loud。

## 已知限制
机场站环境、26 km 距离、单年窗口、再分析 9 km 格点的代表性误差不可消除只能声明。
