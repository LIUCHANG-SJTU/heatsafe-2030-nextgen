# HeatSafe 2030 Next-Generation — 基线审计报告（BASELINE_AUDIT）

日期：2026-11-06 · 执行：Claude Code（glm-5.3-flash）· 分支：`feature/heatsafe-next-gen`

## 1. 审计范围与结论

对四个项目路径与历史提交目录完成只读审计后确认：

| 路径 | 角色 | 状态 |
|---|---|---|
| `heatsafe-2030` | 权威源码（FastAPI + React + 科学管线 + 提交材料） | 审计时有 240 项未提交变更，已快照保护（见下） |
| `heatsafe-2030-deploy` | 部署仓库，含冻结标签 `competition-deploy-v1/v2/v3` | 干净，未做任何修改 |
| `heatsafe-2030-cloudflare` | Cloudflare Worker 源码（与 deploy/cloudflare 内容一致） | 审计前无版本控制，已补 git 基线 |
| `heatsafe-2030-pages-frontdoor` | Pages 前门（与 deploy/pages-frontdoor 一致） | 未修改 |

- **冻结科学制品**：`heatsafe_demo_v1_2026.json` 在主仓 / cloudflare / provenance manifest 三处 sha256 一致（`85a568dc…7632da`），未被动过。
- **提交快照**：`submission/03_Source_Code` 与主仓工作区逐字节一致（0 个差异文件）。
- **标签核实**：`competition-deploy-v3` = commit `6d4b36a`（2026-09-17），deploy main 领先 4 个提交，标签未被改动。

## 2. 发现的关键问题（均有代码位置与复现依据）

1. **Worker 端 fail-open**：Python 参考实现是三道防线 fail-closed（校验失败→安全静态答案→API 边界终检），而 Worker 的 `answerAgent` 校验 FAIL 后照常返回答案，且两个 API 端点均无边界终检。双端行为存在真实分歧。
2. **默认路由误答**：两版 `_route` 兜底均为「选中格网→解释风险，否则→区域摘要」，导致无关问题（天气、空气质量、写诗等）被当作风险分析回答。基线探针 15 例中 5 例误路由实锤。
3. **六类具体误路由**：数据源比较（Landsat vs Sentinel）→ 误比较热点；选中格网问「数据是多少」→ 误答方法论；显式双格网比较 → 忽略命名格网；「对比第二名」→ 误解释；短格网号 `R16-C13` 不识别；英文方法问题 → 误答摘要。
4. **潜在显示取整误拒**（审计后新发现）：英文 query 渲染将人口 40.57 显示为 "41"，校验器 ±0.15/1% 容差会误拒——双端共有，已修复（取整窗口 0.5）。

## 3. 保护措施（已执行）

- `heatsafe-2030-cloudflare`：`git init` + 基线提交 `cb5c3c8`（74 文件，敏感文件零泄漏），开发分支 `feature/heatsafe-next-gen`。
- `heatsafe-2030`：快照分支 `archive/workspace-snapshot-20261106`（提交 `faeee83`，1685 文件原样保存全部未提交工作），从快照建 `feature/heatsafe-next-gen`，用独立 worktree `heatsafe-2030-nextgen` 物理隔离开发。
- 原目录停留在快照分支，未 reset/stash/删除；deploy 仓库与三个冻结标签未触碰；未推送远程、未部署生产。

## 4. 回滚办法

- Worker：`git checkout cb5c3c8 -- src/ tests/ fixtures/`（回到比赛版 Worker）。
- Python：`git checkout faeee83 -- backend/app/agent/`（回到快照版 agent）。
- 全部放弃：删除 `feature/heatsafe-next-gen` 分支与 `heatsafe-2030-nextgen` worktree，原目录切回 `main` 即可，比赛成果毫发无损。
