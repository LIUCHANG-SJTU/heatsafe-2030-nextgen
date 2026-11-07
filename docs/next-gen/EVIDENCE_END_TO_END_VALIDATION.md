# EVIDENCE_END_TO_END_VALIDATION — 证据链端到端验证（Phase 1.6 Task C）

日期：2026-11-07 · 测试文件：`tests/evidence_e2e.test.mjs`（Worker，6 项）与 `backend/tests/test_phase16_evidence_e2e.py`（Python，5 项）——**全部通过**。

## 验证的完整阻断链

校验器识别 → 编排层 fail-closed（安全静态替换 → 终态 BLOCK）→ API 边界终检（`validateVisible` / `_validate_visible_response`）→ HTTP 受控错误 / SSE 错误事件（不输出任何 token）。**仅 validator FAIL 不算通过**——每类篡改都验证到最终用户可见行为。

## 篡改类测试矩阵（双端一致通过）

| 篡改类 | 校验器检测 | 端到端结果 |
|---|---|---|
| 删除关键 Evidence（引用悬空） | unknown evidence reference | 编排层 BLOCK，0 evidence |
| 引用不存在的 E 编号 | unknown evidence reference | 同上 |
| 修改 Evidence 数值 | unsupported numeric claim | 边界终检抛错，客户端收到受控错误 |
| 删除引用（定量无据） | quantitative answer must cite evidence | FAIL |
| 修改格网 ID（A 格证据答 B 格问题） | **grid attribution mismatch（Phase 1.6 新增）** | FAIL |
| 无效数据组合（水域格网比较） | 工具层拒绝 | HTTP 422 `COMPARE_UNAVAILABLE_NON_URBAN_WATER`，无 answer 字段泄漏 |
| 用户输入错误（无效 selected_grid_id） | 前置校验 | HTTP 422，detail 指明 `selected_grid_id does not exist` |
| SSE 过程中触发失败 | 流前边界终检 | `event: error` + `AGENT_REQUEST_FAILED`，**断言 0 个 token 事件** |
| 澄清/阻断响应 | — | evidence 数组为空（不伪造证据） |

## 错误分类学（避免统一模糊拒答）

| 类别 | 用户可见形态 |
|---|---|
| 用户输入错误 | 422 + 指明无效字段/格网的 detail |
| 无效数据组合 | 422 + 语义化错误码（如 COMPARE_UNAVAILABLE_NON_URBAN_WATER） |
| 能力边界 | 200 + SCOPE_LIMITATION + 能力清单文案（无 evidence） |
| 缺失上下文 | 200 + missing_ref 澄清文案（无 evidence） |
| 系统内部故障 | SSE `AGENT_REQUEST_FAILED` 错误事件（不泄漏内部细节） |

## 过程中发现并修复的真实缺陷

**水域比较伪造数值**：Phase 1.5 挑战夹具暴露——`compare_grids` 曾接受水域格网，渲染器把 null 分差显示为 `0.0 / 100`，且官方校验器因"跨句借用其他证据值"而放行（独立逐句核查器抓到）。修复：工具层水域拒绝（双端）+ 夹具更正（R09-C09/R04-C04 为水域，系作者笔误，改用已验证陆地格网，期望不变）。校验器跨句借用问题登记为已知局限（未修，见 SPEC §4）。

## 前端行为

`AgentDrawer` 对 SSE error 事件走既有的 `agent.unavailable` 分支显示限制说明（Phase 0 已核实），fail-closed 后不会出现未验证文本。
