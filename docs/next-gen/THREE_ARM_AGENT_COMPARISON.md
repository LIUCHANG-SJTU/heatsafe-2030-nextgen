# THREE_ARM_AGENT_COMPARISON — 三组对照（当前状态：框架已验证，真实 LLM 未执行）

## 已完成

1. **统一接口**：三臂共用 `answerAgent`（A）与 `answerAgentWithProvider`（B/C，`mode:"B"|"C"`）；同一八项工具、同一制品、同一 claim-level 校验器、同一守卫链（守卫先于任何模型调用）。
2. **运行框架**：`tests/agent_eval/run_three_arm.mjs`——冻结集 41 题（`040475a`）逐题跑 A/B/C，记录逐题路由/工具/validation/延迟/token/回退，输出汇总与按类别分层。
3. **Mock 框架验证**（`--provider mock`，mock 恒答 unsupported，纯管线验证）：

| 臂 | 通过 | p50/p95 | 模型调用 | 回退 | 误拒 |
|---|---|---|---|---|---|
| A 确定性 | 37/41 = 90.2% | 0.12 / 4.67ms | 0 | 0 | 0 |
| B LLM 辅助 | 19/41 = 46.3% | 0.01 / 0.03ms | 36 | 0 | **20** |
| C 混合 | 29/41 = 70.7% | 0.02 / 0.38ms | 23 | 0 | 9 |

**解读（强制）**：B/C 的 20/9 例"拒答"全部来自 mock 的恒定 unsupported 输出——这证明"模型说不支持→系统按 SCOPE_LIMITATION 澄清、零证据"管线正确，**不是 LLM 能力数据**。A 臂 90.2%（37/41）低于此前回归矩阵的 100%，因为本冻结集含 4 例同代理标注的可辩护多解（`allow_refusal`/`tools_accept` 之外的严格单解期望），属集内标注差异，已逐题记录于 `reports/next-gen/phase18/three_arm_mock_framework.json`。

A 臂 4 例失败：t3_cmplx_01（瞅瞅哪块地儿最晒）、t3_cmplx_09（又晒人又多还没树荫）、t3_cmplx_11（统计水面以外总数）、t3_cmplx_12（老年人比例最高）——恰好是"复杂语言"类中规则路由覆盖不了的新表述，**这正是 B/C 臂真实实验要回答的问题**。

## 真实 LLM 实验（未执行——未获授权）

```bash
export HEATSAFE_AGENT_PROVIDER=openai_compatible
export HEATSAFE_AGENT_BASE_URL=<your-endpoint>
export HEATSAFE_AGENT_API_KEY=<authorized-key>   # 仅环境变量，永不入库
export HEATSAFE_AGENT_MODEL=<model-id>
node tests/agent_eval/run_three_arm.mjs dist-worker.mjs --provider http \
  --json reports/next-gen/phase18/three_arm_real.json
```

前置条件：用户明确授权付费 API；记录模型名/版本/温度/token 单价；低温下建议对 B 臂做 3 次重复运行评价稳定性；逐题配对 bootstrap 报告差异 CI。
