# MULTITURN_CONTEXT_SPEC — 受约束多轮上下文规范

## 1. 数据契约（可选字段，向后兼容）

请求 `context.conversation`（双方 Pydantic/TS 结构一致，extra=forbid）：

```
ConversationState {
  active_grid_id:   string | null   // 仅接受完整 M4B-R-… 且存在于制品
  previous_grid_ids: string[] ≤10   // 保留，本轮未消费
  last_intent:       string | null  // 保留，审计用
  data_version:      string | null  // 保留；与制品版本不一致时拒绝沿用
}
```

- 服务器**零持久化**：状态由客户端逐请求显式传递；旧客户端不传该字段行为完全不变。
- 不存储用户画像、不存储历史回答文本。

## 2. 消解规则（优先级从高到低）

1. 文本中的**显式格网 ID**（完整或 `R##-C##`）——不可解析则 422。
2. **地图选中格网** `context.selected_grid_id`。
3. **会话 active_grid_id**——仅当文本含指代词（它/那个/上一个/刚才/那…呢/its/that grid/previous grid）**或**排名指代（第一名/第二名/second）或比较入口时消费。
4. **排名指代**：第一名/第二名解析自冻结制品 top_10（不依赖会话）。
5. 全部失败 → missing_ref 澄清（绝不落区域摘要、绝不猜测）。

冲突规则：显式 ID > 地图选中 > 会话。数据版本不一致的会话状态被忽略（字段保留未激活消费）。

## 3. 安全边界

- 历史回答永不作为证据：每次回答的工具调用重新对当前制品执行，Evidence 编号请求内重新分配。
- 会话 ID 必须存在于制品，否则视同缺失（不猜、不崩）。
- 指代消解仅针对格网引用，不扩展到指标/意图继承（防止链式漂移）。

## 4. 测试

`tests/multiturn_context.test.mjs` 8 项：会话消解、无状态澄清、显式 ID 优先、地图选中优先、排名指代、无效会话 ID 拒绝、跨域边界、预报拒绝。
