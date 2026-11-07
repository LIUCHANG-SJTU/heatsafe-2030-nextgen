# PHASE17_EVALUATION_REPORT — 评测报告（Task G）

运行命令（全部真实执行，bundle sha 记录于各 JSON）：

```
node tests/agent_eval/run_agent_eval.mjs <bundle> --json reports/next-gen/phase17/dev105.json
node tests/agent_eval/run_holdout_eval.mjs <bundle> --json …/holdout150.json
node tests/agent_eval/run_holdout_eval.mjs <bundle> --cases tests/agent_eval/challenge_cases.json --json …/challenge41.json
node tests/agent_eval/run_holdout_eval.mjs <bundle> --cases tests/agent_eval/challenge_v2_cases.json --json …/challenge_v2.json
node tests/agent_eval/run_metamorphic_eval.mjs <bundle> --json …/metamorphic.json
node --test tests/multiturn_context.test.mjs tests/evidence_e2e.test.mjs
npm test && pytest（Python 全量）
```

## 指标汇总

| 指标 | dev-105 | holdout-150 | challenge-41 | V2-20 |
|---|---|---|---|---|
| Task Success | 100% | 100% | 100% | 100% |
| Tool Selection | 105/105 | 108/108 | 25/25 | 13/13 |
| False Refusal | 0 | 0/103 | 0/21 | 0/13 |
| Evidence Grounding（validator PASS） | 100% | 100% | 100% | 100% |
| 独立数字核查违例 | 0 | 0/150 | 0/41 | 0/20 |
| 延迟均值/峰值 | ~0.6ms / 19ms | ~0.5ms / 21ms | ~1.0ms / 20ms | ~2-3ms（多轮）/ 28ms |

- **Multi-turn Context Resolution Accuracy**：多轮 e2e 8/8（会话消解、优先级、无效状态、排名指代）+ V2 多轮 6/6。
- **Claim-Level Numeric Accuracy**：claim-level 校验后全部渲染路径 100% PASS；独立逐句核查 0 违例。
- **Intent/Argument Accuracy**：由逐题报告的 failure 字段核算，全部 0 失败。

## 性质声明

四套题全部为**回归/已暴露**性质；V2 在修复后撰写，属回归测试。同代理出题（无第三方盲测）。历史上唯一一次"修复前首跑"数字仍是 Phase 1.5 的 73.3% 与 Phase 1.6 挑战集的 70.7%——它们是对当前架构新表述能力的最诚实参考。

## 逐题失败记录

全部逐题输入/期望/结果/失败原因存于 `reports/next-gen/phase17/*.json`（分母完备）。
