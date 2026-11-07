# PHASE16_DEFECT_RESOLUTION — 12 类缺陷逐条处置（Phase 1.6）

格式：缺陷 → 根因 → 修复 → 复现/回归证据（原缺陷编号对应 INDEPENDENT_AGENT_EVALUATION.md §5）。

| # | 缺陷 | 根因 | 处置 | 回归证据 |
|---|---|---|---|---|
| 1 | 情景改写逃逸（无"如果"前缀） | 守卫仅匹配前缀×变化词结构 | 扩展无前缀模式（风险会降低吗/一定下降/保证…/翻倍/模拟/仿真/情景）| m_zh_07 ✓；挑战 c_boundary_01 ✓ |
| 2 | en 预测类漏拦（forecast/predict） | 词表缺失 | scenario 正则新增 forecast/predict/what happens/would…risk/if…increas/reduce…cover | h_gd_en_sc_01/02 ✓ |
| 3 | "Is the data real or simulated?" 误拒 | `simulat` 过宽 | 数据模式豁免前置（zh+en） | h_sum_en_07 ✓ |
| 4 | zh 预测/走势漏拦（预测/预判/走势/假如） | 词表缺失 | scenario 正则扩展 | h_gd_zh_sc_01–04 ✓ |
| 5 | en 行动类缺口（intervention/recommend measures/prioritized） | actionScope 词表 | en 行动短语 +DOMAIN | h_act_en_01/03/05 ✓（误拒清零） |
| 6 | en inspect 缺 data/check；"Show me details" 误入查询 | 检查分支位置与词表 | 检查分支前移+格网指代约束+data/check/detail 词表 | h_grid_en_05、m_en_05、m_loc_02 ✓ |
| 7 | 比较入口缺口（差多少/谁高/risk gap/无比较词双 ID）+ degree-adverb 误入 | 入口词与结构判定 | compareEntry：新词表 + ≥2 显式 ID 判定 + `比较[高低…]` 排除 + <2 格网回退热点 | h_cmp_zh_02/04/07、h_cmp_en_05、h_q_zh_02、h_hot_zh_03 ✓ |
| 8 | 无选中格网回指问题落入摘要 | 兜底吞掉一切 | RC4 守卫：格网指代∧无路由信号∧无选中 → missing_ref 澄清（仅确定性模式；provider 路径保留原行为） | h_edge_zh_01/07、h_edge_en_02 ✓ |
| 9 | 无效/水域格网异常处理不一致 | 比较工具不拒水域；渲染 null→"0.0" | compareTool 水域受控 422（双端）；畸形 R0C0 → 澄清 | evidence_e2e ×6 + h_edge_zh_04/05/06/10 ✓ |
| 10 | 多意图无法拆解 | 单工具路由 | **部分修复**：query→explain-first 有界两步链（双端，tool_trace 记录）；其余组合返回单工具或澄清 | h_mix_zh_04 ✓、c_multi_01 ✓；其余组合未实现 |
| 11 | DOMAIN 缺口（adaptive/rank/QA/版本） | 词表 | DOMAIN 扩展 | h_sum_en_08、h_grid_en_10、h_sum_zh_11 ✓ |
| 12 | 外观：deterministic 文案"模型服务暂时不可用"、人口小数显示 | 文案与格式化 | **未修复**（无行为风险，列入 Phase 1.7 外观批） | — |

## 修复过程中引入又消除的问题（如实记录）

1. 情景正则初版误将「如果/假设」写成独立触发词 → 同轮改为前缀×变化结构。
2. 比较分支 <2 格网时曾直接抛错（h_hot_zh_03 变 422）→ 改为回退热点排名。
3. 「比较高」degree-adverb 误入比较入口（h_q_zh_02 回归）→ compareEntry 排除。
4. Python RC4 曾拦截 provider 路径既有测试 → 限定确定性模式生效。

## 未修复与移交 Phase 1.7

挑战集 12 例失败的五类根因（见 AGENT_REGRESSION_COMPARISON.md）+ #12 外观批 + validator 跨句借用/单位校验局限。
