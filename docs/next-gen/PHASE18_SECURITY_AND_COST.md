# PHASE18_SECURITY_AND_COST — 安全与成本核查

## 密钥与凭据

- 环境中检测到 7 个 `ANTHROPIC_*` / `CLAUDE_CODE_*` 变量——**均为 Claude Code 运行时自身配置，不属于本项目授权的实验凭据，值从未读取，绝不用于 Phase 1.8 实验**。
- 项目零硬编码密钥：`src/provider.ts` 仅从 `HEATSAFE_AGENT_*` 环境变量读取；契约测试验证 fail-closed（连接拒绝→ProviderUnavailableError）且无日志泄漏路径。
- 付费 API 授权状态：**未授权**。真实 LLM 对照标记为"未执行"。未发生任何模型 API 调用、未发生任何费用。

## 数据外发边界

真实实验若获授权：发送内容=用户问题文本 + 最小上下文（selected_grid_id/locale/conversation.active_grid_id），**不含**科学制品本体、不含提交材料、不含环境密钥。MockProvider 不外发任何数据。

## 版本保护（本轮末复核）

| 项 | 状态 |
|---|---|
| deploy 仓库 / competition-deploy-v3 | clean / 原样 |
| 冻结制品 sha256 | `85a568dc55c14288…` 未变 |
| 原始快照 `faeee83` | 未动 |
| 生产部署 | 未发生 |

## 备份风险（您指出的事项，确认属实）

| 仓库 | remote | 状态 |
|---|---|---|
| heatsafe-2030-deploy | `github.com/LIUCHANG-SJTU/heatsafe-2030-deploy` | **有**（此前推送过） |
| heatsafe-2030-cloudflare（Worker 开发） | 无 | 单点 |
| heatsafe-2030-nextgen（Python 开发） | 无 | 单点 |
| heatsafe-2030（原始仓） | 无 | 单点 |

**建议方案（未执行，待您批准）**：在 GitHub 建私有仓库（如 `heatsafe-2030-nextgen-dev`），推送前必须：
1. `git ls-files | grep -iE "\.env$|api[_-]?key|secret|credential|\.zip$"` 逐一人工复核（当前已知的 4 个 `.env.example` 为占位模板，无真实值）；
2. 确认 `data/`（含 9.6GB WorldPop 原始栅格）不在 git 内（.gitignore 已排除，`git count-objects` 复核）；
3. 推送目标设为 **private**；不推 `submission/` 之外的任何评审材料副本。

## 成本预估（真实实验时）

41 题 × ≤1 次/题 × B/C 两臂 ≈ ≤82 次调用；按典型意图路由输出（<200 token/次）估算 <0.5 美元量级（视单价）；预算上限建议 5 美元，超出即停。
