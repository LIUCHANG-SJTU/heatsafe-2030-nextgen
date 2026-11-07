# LLM_ADAPTER_SPEC — 可替换意图路由适配器规范

## 接口（`src/provider.ts`）

```ts
interface IntentProvider {
  name: string; model: string;
  complete(text, context:{selected_grid_id, locale, conversation?}): Promise<ProviderTurnResult>;
}
// ProviderTurnResult { intent: StructuredIntent; usage:{input,output tokens}; latency_ms; model }
```

## StructuredIntent 契约（严格校验，fail-closed）

`intent_type ∈ {summary, methodology, inspect_grid, explain_risk, list_hotspots, compare_grids, query_grids, recommend_actions, clarify, unsupported}`；`target_grid_ids ≤ 20`（仅接受存在于制品的格网）；`requested_metrics` / `query_filters` / `comparison_targets` / `ambiguity_status ∈ {clear, ambiguous, unresolvable}` / `unsupported_reason`。`validateStructuredIntent` 拒绝一切不合 Schema 输出；模型无任何途径注入测量值。

## 工程要求（已实现）

- 环境变量密钥（`HEATSAFE_AGENT_API_KEY` 等），零硬编码，密钥永不写入日志（契约测试含 fail-closed 验证）；
- timeout / maxRetries / token 记账 / 每次 `provider_latency_ms` 与 `provider_usage` 随响应返回；
- 失败路径：Schema 无效 → `SCHEMA_INVALID`；网络/超时 → `UNAVAILABLE`；均回退确定性路径并标记 `routing: PROVIDER_FALLBACK`；
- C 臂触发条件：确定性层无法解析（澄清/兜底）才调用模型，每次响应记录触发原因。

## 系统提示词

`INTENT_SYSTEM_PROMPT`：仅做语言→结构化意图转换，温度 0，JSON 输出；明确禁止编造测量值；域外问题输出 `unsupported`。

## Python 参考实现

已有等价 provider 协议（`providers/base.py`、`openai_compatible.py`、`qualification.py`），由 `HEATSAFE_AGENT_*` 环境变量驱动，默认 `provider=None`（纯确定性）——两端口径一致。

## 明确禁区

- MockProvider 仅验证工程行为，**不得**作为 LLM 能力证据；
- 开发工具自身对话输出**不得**冒充独立模型 API 实验；
- 未经授权不调用任何付费接口。
