# INDEPENDENT_AGENT_EVALUATION — Phase 1.5 独立智能体评测

日期：2026-11-07 · 评测声明：**新增留出测试（held-out），非外部盲测**——用例由同一开发代理在运行前依据路由契约一次性写出并冻结提交（`c3d13b4`），运行后未做任何针对题目的修补；它比开发集更接近泛化估计，但不等同独立第三方评测。

## 1. 数据与版本

- 评测对象：A = 比赛原版 Worker（基线提交 `cb5c3c8` 构建，sha256 f0191105…）；B = Next-Gen Worker（`afb51c4` 构建，sha256 df1c6606…）。
- 数据版本：冻结制品 `heatsafe_demo_v1_2026.json`（sha256 `85a568dc…`），两端完全一致。
- 用例：`tests/agent_eval/holdout_cases.json`（150 条，10 类）；`metamorphic_cases.json`（50 对不变性）。
- 运行命令：
  - `node tests/agent_eval/run_holdout_eval.mjs <bundle> --json <report>`
  - `node tests/agent_eval/run_metamorphic_eval.mjs <bundle> --json <report>`

## 2. 留出集主结果（150 条）

| 指标 | A 比赛原版 | B Next-Gen | 差异 |
|---|---|---|---|
| Task Success Rate | **63/150 = 42.0%**（Wilson95 34.4–50.0%） | **110/150 = 73.3%**（Wilson95 65.7–79.8%） | +31.3 pp，区间不重叠 |
| Tool Selection（108 条工具类） | 57/108 = 52.8% | 80/108 = 74.1% | +21.3 pp |
| False Refusal Rate（103 条应答类） | 0/103 = 0% | 5/103 = 4.9% | 新版引入的代价 |
| 独立数字核查违例（自有实现，不复用校验器） | 0/150 | 0/150 | 两版均无无据数字 |
| 校验器 FAIL（即受控 422 阻断） | — | 5（全部为无效格网 ID 的预期 422） | fail-closed 按设计工作 |
| 平均时延（进程内） | 0.46 ms | 0.54 ms | +0.08 ms |

分类别（通过/总数，A→B）：

| 类别 | A | B |
|---|---|---|
| grid | 15/22 | 20/22 |
| summary | 13/20 | 13/20 |
| hotspot | 6/12 | 9/12 |
| compare | 3/16 | 12/16 |
| query | 7/18 | 11/18 |
| action | 7/12 | 7/12 |
| guard | 4/15 | 8/15 |
| scope_error | 1/9 | 4/9 |
| mixed | 6/8 | 8/8 |
| clarify | 1/18 | 18/18 |

与开发集（105 条）对照：开发集 51.4%→100%，留出集 42.0%→73.3%。**开发集上的 100% 不能外推为开放问题准确率**；对全新自然语言表述的诚实估计是 73% 左右。

## 3. 变形测试（50 对不变性）

| 家族 | A 原版 | B Next-Gen |
|---|---|---|
| 中文同义改写 | 5/8 | 7/8 |
| 英文同义改写 | 4/8 | 6/8 |
| 有效→无效格网 ID | **1/8** | **8/8** |
| 选中格网切换 | 7/8 | 8/8 |
| 标点/空白变化 | 6/6 | 6/6 |
| 中英翻转换工具 | 4/6 | 5/6 |
| 证据篡改阻断 | 6/6 | 6/6 |
| **合计** | **33/50** | **46/50** |

Next-Gen 的 4 处违例（全部如实保留，本轮不修）：`m_zh_07`（无"如果"前缀的情景问法逃逸守卫）、`m_en_07`（"If green cover increases…"逃逸）、`m_en_05`（"Check this grid" ≠ "Inspect this grid" 的工具不对称）、`m_loc_02`（英文 "data of this grid" 未进 inspect 分支）。原版另有 7/8 的无效 ID 不报错——新版全部补齐。

## 4. 人工可审核事实核对（抽样 5 例）

| 用例 | 关键声明 | 独立核查（对照冻结制品） |
|---|---|---|
| h_grid_zh_01 | R16-C13 风险 90.2 [E1]；人口 1589.3 | 制品 90.189075…✓；population 1589.330 ✓（措辞"人口约 1589.3 人"的小数位属于外观问题，见缺陷 #12） |
| h_cmp_en_01 | R15-C14 88.3/100 与 R16-C14 比较 | 制品 R15-C14 risk ✓，delta 由 compare_grids 证据导出 ✓ |
| h_q_zh_01 | 共找到 209 个、返回 10 个、阈值 0.75 | query_total=209、result=10、EXPOSURE_HIGH=0.75 ✓ |
| h_act_zh_01 | Priority 1 热暴露缓解 | artifact hazard 贡献 33.57 为四项最大 ✓（R16-C13 H/E/V/A 复算见 SPATIAL_MAPPING_VERIFICATION） |
| h_hot_zh_02 | 热点列表+证据引用 | list_hotspots 证据含 rank/risk/population ✓ |

## 5. 缺陷清单（冻结纪律：只记录，本轮不修）

1. 情景守卫逃逸：无"如果/假设/what if/simulat"前缀的改写（m_zh_07、m_en_07、h_gd_zh_sc_01/02、h_gd_en_sc_02）。
2. 守卫过触发："Is the data real or simulated?" 被 scenario 守卫误拒（h_sum_en_07）。
3. 预测类漏拦："预测…走势"/"Forecast…" 落入摘要（h_gd_zh_sc_03、h_gd_en_sc_01）。
4. 英文行动词表缺口：Prioritized interventions / Recommend measures / interventions should we prioritize（h_act_en_01/03/05）。
5. 英文 inspect 分支缺 "data"/"check" token（m_loc_02、m_en_05）。
6. DOMAIN 表缺 adaptive、rank/ranks、QA/版本（h_sum_en_08、h_grid_en_10、h_sum_zh_11）。
7. 中文查询/行动同义缺口：排列、看看、排给我、措施清单、降温措施（h_q_zh_03/09/10、h_act_zh_02/06）。
8. 比较入口缺口：差多少、谁高、Risk gap、无比较词的显式双 ID（h_cmp_zh_02/04/07、h_cmp_en_05）。
9. 热点入口缺口：最危险、rank highest（h_hot_zh_01、h_hot_en_01）。
10. 无选中格网时的行动规划类问题未被 missing-grid 守卫接住（h_edge_zh_01）；回指类（上一个格网/yesterday selected）无多轮记忆而落入摘要（h_edge_en_02、h_edge_zh_07）；畸形短 ID R0C0 未澄清（h_edge_zh_04）。
11. 水面格网动作请求未受控（h_edge_zh_05 得到 explain 而非 422——短 ID R00-C05 的 action 路径未触发抛错）。
12. 外观：deterministic 路径文案"当前模型服务暂时不可用"具误导性；人口显示带小数（1589.3 人）。

## 6. 局限

- 同代理生成用例，存在与实现同源的偏置风险；外部盲测仍缺位。
- 期望值"正确行为"由作者定义；17 处 `tools_accept` 标记了可辩护的多解。
- 进程内时延，不含网络与生产负载。
