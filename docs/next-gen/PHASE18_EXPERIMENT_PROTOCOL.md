# PHASE18_EXPERIMENT_PROTOCOL — 三组对照实验协议

## 1. 研究问题

在城市高温风险诊断领域，引入 LLM 辅助意图路由能否显著改善任务理解与执行能力？其准确性、可靠性、延迟与成本代价是什么？

## 2. 三组设计（同一工具/数据/校验器）

| 组 | 路由机制 | 说明 |
|---|---|---|
| A 确定性 | Phase 1.7 规则路由（冻结基线，不因实验调整） | 零模型调用 |
| B LLM 辅助 | 模型将语言转为 StructuredIntent（严格 Schema），经校验后驱动同一八项工具；守卫在模型调用**之前**执行，不可绕过 | 每题至多 1 次模型调用 |
| C 混合 | 确定性路由可解析时直接执行；仅当落入澄清/摘要兜底时才咨询模型 | 按需调用 |

**统一约束**：同一冻结制品（sha256 `85a568dc…`）、同一 Evidence Ledger、同一 claim-level 校验器、同一 fail-closed 策略、同一拒答边界。模型**只能**输出结构化意图，**不能**生成任何测量值；无效/超时/超预算/含未知格网的意图一律回退确定性路径并记录。

## 3. 冻结评测集

`tests/agent_eval/comparison_cases.json`（41 题，`040475a` 冻结于任何 A/B/C 运行之前）：clear_query 8 / complex_lang 12 / multiturn 4 / guard 5 / scope_error 4 / clarify 4 / evidence 4。**同代理撰写，如实标注，非第三方盲测**。运行前冻结题目、期望与模型配置；禁止用运行结果调参后复用同一集宣称未见性能。

## 4. 指标

任务能力：Task Success / Intent Accuracy / Tool Selection / Argument Extraction / Multi-turn Resolution / Clarification Appropriateness / False Refusal Rate。
证据可靠性：Evidence Grounding（claim-level validator PASS）/ Unsupported Claim Rate / Unit Consistency / Data Version Consistency。
工程效率：P50/P95 延迟、Token 用量、Model Calls per Task、Cost per Successful Task、Timeout/Provider Failure/Fallback Rate。逐题日志含完整模型标识、温度、token 数与运行日期。

## 5. 统计方法

逐题配对（同题跨臂）：配对 bootstrap 置信区间（`scripts/phase16/paired_analysis.py` 模式，种子固定）+ 按任务类别分层汇总；共同错误的根因分类（路由歧义 / 参数提取 / 守卫边界 / 校验器误拒），不笼统归因"模型幻觉"。

## 6. 消融设计

| # | 配置 | 目的 |
|---|---|---|
| 1 | 仅规则路由（=A） | 基线 |
| 2 | LLM 路由 + Evidence 校验（=B） | 模型增益 |
| 3 | 混合路由 + 校验（=C） | 混合权衡 |
| 4 | **仅隔离测试环境**关闭最终校验 | 测量校验器阻断量；**禁止产品化**，禁止生成用户可见未验证结论 |

## 7. 当前状态（诚实声明）

- 框架已验证：`run_three_arm.mjs --provider mock`（A 90.2% / B 46.3% / C 70.7%）——**Mock 臂数字仅证明管线（守卫前置、回退、记账）工作，Mock 恒答 unsupported 导致 B/C 的"拒答"是设计行为，不是任何模型能力结果。**
- **真实 LLM 对照：未执行**（未获付费 API 授权）。执行命令见 PHASE18_READINESS_REPORT。
