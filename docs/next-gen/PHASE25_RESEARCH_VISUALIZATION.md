# PHASE 2.5 — Research Visualization

全部由 `scripts/phase25/build_phase25_figures.py` 从 seasonal_v1 与 phase25 结果 JSON/CSV 生成（FIG_EXIT=0）。无占位图。每张图的副标题包含站点、格点、产品、时间窗与 RESEARCH_ONLY 限制。

| 文件 | 内容 | 数据来源 |
|---|---|---|
| fig1_coverage_matrix.png | 四年逐日配对小时数（24 h 参考线；6/7/8 月分界） | pairs_*.csv |
| fig2_timeseries_4years.png | 四年站观测 vs ERA5 原始气温 | pairs_*.csv |
| fig3_residual_monthly.png | 四年 6/7/8 月平均残差（站−ERA5） | pairs_*.csv |
| fig4_model_comparison.png | A vs 选定模型 B 的跨年 MAE（全夏 / 非暴露） | cross_year_evaluation.json |
| fig5_training_length.png | 训练长度 6/14/30/60/全夏 对 2025 非暴露 MAE | training_length_ablation.csv |
| fig6_threshold_confusion.png | ≥32/≥35 °C 的 TP（左）与 FN（右），A vs B | cross_year_evaluation.json |

## 未生成（及原因）

- **日间/夜间偏差分布图**：数字已在 OUT_OF_YEAR 表中（白天 MAE > 夜间），未单独成图，避免在同一信息上重复作图。
- **城市站空间迁移图**：**未生成**。城市站不可得（见 SPATIAL_TRANSFER），不为不存在的实验画图。
- **作业时段暴露图**：数字在 OCCUPATIONAL_EXPOSURE 与 work_window_contrasts.csv；未另作图，因四点窗口对比用表更不易误读为因果。

## 产品边界

这些图属于 RESEARCH_ONLY。它们不进入 315 陆地格网的 H/E/V/A 评分，也不作为 Agent 对普通查询的“全城实时预测”依据。
