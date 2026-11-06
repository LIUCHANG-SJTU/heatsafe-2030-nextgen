# HeatSafe 2030 — 架构地图（ARCHITECTURE_MAP）

更新：2026-11-06（Next-Gen Phase 0/1 后）

## 1. 运行时双实现 + Oracle 对齐

```
冻结科学制品 heatsafe_demo_v1_2026.json (sha256 85a568dc…, 三处一致)
        │
        ├── Python 参考实现（权威语义）
        │     heatsafe-2030-nextgen/backend/app/agent/
        │       orchestrator_v1.py   路由 + provider 编排 + fail-closed 终态门禁
        │       validator.py         AgentResponseValidator + 情景/注入守卫
        │       semantic_policy.py   查询意图 + NEXTGEN 澄清守卫 + 格网引用解析
        │       renderer.py          8 工具结构化渲染器（中英）
        │       localization.py      双语 guard 文案（复用 semantic_policy 常量）
        │       fallback.py          确定性回退文案
        │     API 三道防线：orchestrator 校验 → _safe_static_answer → API 边界终检
        │
        ├── Cloudflare Worker（公开部署语义，须与 Python 逐字对齐）
        │     heatsafe-2030-cloudflare/src/
        │       agent.ts             路由 + 澄清守卫 + 结构化渲染器（镜像 renderer.py）
        │       validator.ts         校验器 + 守卫（镜像 validator.py）
        │       tools.ts             8 项只读工具（Evidence 生成）
        │       actions.ts           行动建议目录（WHO/UN-Habitat guidance）
        │       contracts.ts         Evidence 台账（E1..En 顺序编号 + 引用回绑）
        │       index.ts             API + SSE（含 NEXTGEN API 边界终检）
        │
        └── Oracle 固件对齐机制
              scripts/generate_python_oracle.py
                HEATSAFE_ORACLE_BACKEND=…nextgen   # 指定生成源
                HEATSAFE_ORACLE_ARTIFACT=…json     # 指定制品
              fixtures/python_oracle_v2.json → 33 用例 + 4 校验器用例
              tests/differential.test.mjs 逐字节比对 TS 输出与 Python oracle
```

## 2. 请求路径（生产）

Pages (`heatsafe-2030.pages.dev`) 静态资产 + `/api/*` 经 Service Binding → Worker。
Worker 端点：`/health`、`/api/v1/demo[/grids[/{id}]]`、`/api/v1/actions/*`、
`/api/v1/agent/{status,query,stream}`。

## 3. Agent 请求管线（Next-Gen，双端一致）

```
1 selected_grid_id 存在性校验（422）
2 scenarioRequest → SCOPE_LIMITATION（不支持反事实/数值模拟）
3 injectionRequest → SCOPE_LIMITATION（拒绝提示词注入）
4 行动 scope 守卫（未选格网 → 澄清）
5 死亡概率/全市绝对风险 → 风险口径澄清（引用 methodology）
6 医疗诊断/政策优化 → 拒答
7 NEXTGEN 澄清守卫：无路由入口 ∧ 无领域信号 ∨ 不支持指标 → CLARIFY 文案
8 格网引用解析：完整 ID + 短格式 R##-C##；不可解析 ID → 422
9 确定性路由 → 8 项只读工具 → Evidence 台账
10 结构化渲染（中英，镜像 Python renderer.py）
11 校验 FAIL → 安全静态渲染 → 仍 FAIL → 阻断输出（BLOCK 文案，fail-closed）
12 API 边界终检（validateVisible）→ 响应/SSE
```

## 4. 评测体系

- 105 条独立评测集：`heatsafe-2030-cloudflare/tests/agent_eval/`（运行器 + 用例 + 双端报告）
- Oracle 差分：19 个 agent 固件 + 9 个工具固件逐字节比对
- Python 回归：425 项测试（backend/tests）

## 5. 目录角色速查

| 目录 | git | 说明 |
|---|---|---|
| `heatsafe-2030` | main `a366e97` + 快照分支 `faeee83` | 权威源码，原始工作区已冻结 |
| `heatsafe-2030-nextgen` | worktree @ `feature/heatsafe-next-gen` | Next-Gen 开发区（data/ 为只读符号链接） |
| `heatsafe-2030-cloudflare` | main `cb5c3c8`（基线）+ `afb51c4`（next-gen） | Worker 源码 + oracle 管线 |
| `heatsafe-2030-deploy` | 未触碰 | 冻结部署仓库 + v1/v2/v3 标签 |
