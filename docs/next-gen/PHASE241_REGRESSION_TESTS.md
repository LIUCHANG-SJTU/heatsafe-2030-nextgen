# PHASE 2.4.1 — Regression Tests（Task G 测试证据）

## 真实运行记录（非 grep 推断）

- 命令：`python -m pytest`（nextgen 根目录，pytest.ini 生效，
  live-API 标记按 addopts 排除）
- **汇总行：`493 passed, 4 deselected, 3 warnings in 6.31s`**
- **真实退出码：0**（`PYTEST_EXIT=0`，直接捕获 pytest 进程）
- 其中 Phase 2.4.1 新增专项测试 29 项全绿（0 skip 中的 NetCDF 类由
  h5netcdf 引擎真实执行，非跳过）

## 新增专项测试清单（backend/tests/test_phase241_fixes.py，29 项）

### CDS 区域契约（7）
正确 area 通过 / **原 2026 错误 area 被拒（SWAPPED）** / 纬度反转拒绝 /
近全球经度环拒绝（3599 异常的结构性防线）/ 跨日期变更线仅限近 180° /
错误区域被邻近性守卫拒绝（巴黎盒子测杭州）/ 经度约定归一化

### 窗口拆分（2）
2025/2026 拆片恰为 (7,[27–31])+(8,[1]) 共 6 个真实日期——无笛卡尔积 /
目标轴恰 144 小时

### Pearson（8）
相同序列 r=1 / 反向 r=−1 / 手算样例 r=0.8 / 常数偏移不变（校准前后
r 相同的自动断言）/ 零方差→None / NaN 成对完整处理 / scipy+numpy
双交叉核验 / 错误公式与正确实现可区分（回归锚）

### 时间匹配（1）
floor 法与目标整点法在 02:50 报告上必须分歧（02:50→03:00 目标；
floor 永远无法服务该目标）

### 训练隔离与泄漏（2）
fit_models 偏差恰等于训练年残差均值（测试年数据不稀释）/ 阈值混淆
矩阵计数与 recall/precision 语义

### 历史保护（4）
冻结制品 SHA 前缀 85a568dc / Phase 2.4 结果文件原样存在（含被取代的
0.027）/ 被取代的 calibrate.py 原文保留（错误行在案）/ 两年 GHCNh
同源（ghcnh_multirun）

### NetCDF 验收与格点审计（5）
正确窗口通过验收 / 幻影时间戳拒绝（OUTSIDE）/ 越界网格拒绝 /
最近有效格点审计（合成数据中 120.4E 存在且被正确选中——旧结论
"120.4E 不存在"必须逐文件重新推导，不得沿用）/ 全 NaN 格点排除计数

## 测试发现的实现 bug（开发过程中被本套件捕获并修复）

1. `cds_requests.build_year_requests` 遍历 dict 产出字符串键（TypeError）
   ——测试先行暴露；
2. `calibrate_v2.evaluate` 列重命名产生重复 `era5_c` 列，真实数据上会
   以 pandas duplicate-label 错误失败——测试先行暴露；
3. 合成测试自身两处预期错误（纬度越过 box 南界、混淆矩阵方向设计）
   ——修正测试而非实现。

这三次"红→绿"均为真实失败驱动修复，无跳过。
