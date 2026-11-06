# HeatSafe Next-Generation — 变更日志（CHANGELOG）

全部变更仅位于 `feature/heatsafe-next-gen` 分支（两个仓库）。
比赛成果（main、`competition-deploy-v1/v2/v3` 标签、部署仓库、提交材料）**零改动**。

## 2026-11-06 — Phase 1：可信 Agent P0 升级

### heatsafe-2030-cloudflare（Worker）

- `cb5c3c8` 基线提交：比赛版 Worker 原样入库（74 文件，含 oracle 管线与冻结制品引用）。
- `afb51c4` Next-Gen 升级（6 文件，+1316/-283）：
  - `src/agent.ts`：澄清守卫（CLARIFY_ZH/EN、域信号表、格网指代豁免、不支持指标表）；
    完整/短格网号解析与校验；六类路由修正；compare/query/actions/hotspot-actions
    结构化渲染器（镜像 Python `renderer.py`，中英双语）；fail-closed 终态门禁（BLOCK 文案）。
  - `src/validator.ts`：情景守卫扩充（升高/上升/下降/情景假设/simulat）；整数显示取整容差窗口 0.5。
  - `src/index.ts`：API 边界终检 `validateVisible`（query + SSE 双端点），镜像 Python `_validate_visible_response`。
  - `scripts/generate_python_oracle.py`：支持 `HEATSAFE_ORACLE_BACKEND` / `HEATSAFE_ORACLE_ARTIFACT` 环境变量。
  - `tests/agent_eval/`：新增 105 条评测集 + 运行器。
  - `fixtures/python_oracle_v2.json`：由 next-gen Python 实现重新生成（33+4 用例）。

### heatsafe-2030-nextgen（Python 参考实现，worktree）

- 快照 `faeee83`：比赛前工作区 240 项变更原样保存（archive/workspace-snapshot-20261106）。
- `f87c95a` P0 镜像（4 文件，+179/-21）：
  - `semantic_policy.py`：`is_clarify_request`、`referenced_grid_ids`、CLARIFY/BLOCK 常量、域信号表、LST 英文同义。
  - `validator.py`：情景守卫扩充；整数取整容差窗口（与 TS 对齐）。
  - `localization.py`：clarify/blocked 文案复用 semantic_policy 常量。
  - `orchestrator_v1.py`：澄清守卫（澄清-v1）、不可解析格网引用 422、fail-closed 终态门禁
    （UNVERIFIED_ANSWER_BLOCKED）、compare 入口词扩充、数据源比较→methodology、
    已知格网数据问题→inspect。

## 验证记录（全部真实运行）

| 检查 | 结果 |
|---|---|
| TypeScript 类型检查（tsc --noEmit） | 通过 |
| Worker 全量测试（runtime/parity/differential/static） | 17/17 通过 |
| Oracle 差分（TS vs Python，逐字节） | 33 用例 + 4 校验器用例全部一致 |
| Python 后端全量测试 | 425 项，0 失败 |
| 105 条 Agent 评测（基线） | 51.4% |
| 105 条 Agent 评测（Next-Gen） | 100%，0 无据主张 |
| 冻结制品 sha256 | 三处一致，未改动 |

## 回滚

- Worker：`git checkout cb5c3c8 -- .`
- Python：`git checkout faeee83 -- backend/`
- 整体放弃：删除两个 `feature/heatsafe-next-gen` 分支与 worktree 即可。
