# PHASE 2.6.1 — A/B/C Model Comparison（P0-E）

## 真实可用性

| 年份 | A | B | C | 来源 |
|---|---|---|---|---|
| 2023 | 样本内描述 | 样本内描述 | 样本内描述（训练年） | 本轮从冻结配对计算，标注 in_sample_training_descriptive |
| 2024 | 选择年指标 | 选择年指标 | 选择年指标 + **训练系数复算** | model_selection.json（已提交）+ 复算 |
| 2025 | 全夏/六天/非暴露 | 同 | **全夏新增：训练系数复算** | cross_year_evaluation.json + 复算 |
| 2026 | 同 2025 | 同 | 同 2025 | 同上 |

C 的 2025/2026 数值为**确定性复算**：系数 (a0=1.24730, a_sin=0.12006, a_cos=0.05950)
仅从 2023 训练年残差经 3×3 正规方程闭式解拟合（与 Phase 2.5 lstsq 同设计矩阵、
同训练数据），生成器内置合理性护栏（2024 复算 C MAE < 0.5 即拒绝发布）。
未在任何测试年重新拟合。2024 选择年 C（mae 1.354）与复算 C 一致性由测试复核。

结果：2025 全夏 **C MAE 1.0753 vs B 1.071**——再次确认谐波无增益。
C 仍不是"可选模型"，B 保持 chosen；复算状态在 known_issues `model_c_recomputed`
（recomputed_disclosed）与 EV-C-RECOMPUTE 证据条目中披露。

前端 Overview 现按 A/B/C 三柱渲染（C 缺失处显示 N/A），文档与实现一致。
