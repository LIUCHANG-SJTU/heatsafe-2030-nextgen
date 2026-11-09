# PHASE 2.4.1 — Correlation Fix（P0-C 修复与验证）

## 错误与修复

Phase 2.4 `calibrate.py:72` 本地 `evaluate()`：

```python
denom = float(np.sqrt((cs ** 2).sum()) * (ce ** 2).sum())   # 错：第二项漏开方
```

修复实现 `research/occupational_heat/correlation.py`：

```python
denom = math.sqrt(sxx * syy)          # 两个平方和同在一个 sqrt 内
```

并固化语义：NaN 成对剔除（仅在共同有效对上计算）、零方差 → None
（数学未定义，绝不静默返回 0）、无公共对 → None。

## 定量复现（Phase 2.4 保存配对上）

| 量 | 值 |
|---|---|
| 错误公式 r（2026 对） | 0.0269（与 Phase 2.4 报告逐位一致） |
| 正确公式 r | 0.8787 |
| √Σce² | 32.65 |
| 0.0269 × 32.65 | 0.8787（衰减因子恰为 √Σce²，证据闭合） |

横向：`validate.py:57`（Phase 2.2/2.3/2.3.1 所用）公式正确，历史
r=0.851/0.879 **不受影响**。

## 独立交叉核验（correlation_validation.json）

- 2026 对：own_r = numpy.corrcoef = scipy.stats.pearsonr =
  **0.8864**（1e-9 内一致）
- 2025 对：三者一致 = **0.9094**
- 已知数值断言：相同序列 r=1、反向 r=−1、手算样例 r=0.8 精确复现
- 常数偏移不变性：2026 对 r(+1.422 偏移后) = r(原始) = 0.8864
  （自动断言：常数校准不得改变 Pearson r）
- 回归锚：错误公式与正确实现必须可区分（测试断言 |buggy−fixed|>0.1），
  防止该转写错误被无感重新引入

## 测试固化（backend/tests/test_phase241_fixes.py）

指令要求的 8 项全部落地：r=1 / r=−1 / 常数偏移不变 / scipy 交叉 /
numpy 交叉 / 零方差→None / NaN 成对处理 / 共同配对时间轴
（metric_block 仅在 join 后的配对帧上计算）。

## 受污染结论的处置

Phase 2.4 全部 r≈0.027 及"短窗口相关性弱"推断**撤回**，由本文件与
CALIBRATION_REVALIDATION 中的修正值取代。calibration_results.json
（Phase 2.4 原件）不动；修正记录在
`results/phase241/corrected_calibration_results.json`。
