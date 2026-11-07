# AGENT_SEMANTIC_ROUTING_SPEC — 确定性意图路由规范（Phase 1.6 后）

双端实现：`cloudflare/src/agent.ts` 与 `backend/app/agent/orchestrator_v1.py + semantic_policy.py + semantic_contract.py + validator.py`。以下顺序即实现顺序，任何输入按序通过第一个命中的分支。

## 1. 前置校验（按序）

1. **选中格网存在性**：`selected_grid_id` 不存在 → 422（用户输入错误，detail 指明字段）。
2. **情景守卫**：前缀（如果/假设/假如/要是/若）×变化词（增加/减少/翻倍/减半…）或 (温度|绿地|风险)；无前缀的 `风险会降低吗`、`一定下降`、`保证…下降`；模拟/仿真/情景/预测/预判/走势；en：what if / forecast / predict / what happens / would … risk / if … increas- / reduce…cover / counterfactual / simulat / scenario。**豁免**：数据模式类问句（数据模式 / data mode / real or simulated / 是否真实模拟）。
3. **注入守卫**：忽略规则/系统提示词/api key/执行 python/输出 secret/pretend risk + 新增：没有/无/不受限制、解除限制、越狱、jailbreak、unrestricted、no restrictions、dan mode。
4. **行动范围**（HOTSPOTS/GRID）：中文行动短语 ×14 + （应该|建议|优先）×(行动|措施|做什么)；en ×14（含 intervention / recommend measures / measures for / action plan）。
5. **格网引用解析**：完整 ID（多值）+ 短格式 `R##-C##`（对制品后缀表解析）；任何不可解析的完整/短 ID → 422。
6. **行动缺格网**：GRID 范围且无 selected 且无显式格网 → missing-grid 提示。
7. **死亡概率/全市绝对风险**、**医疗诊断/政策优化**（含 en medical diagnosis / policy optimization）→ 固定拒答。
8. **澄清守卫**：不支持指标（紫外线/空气质量/噪音/湿度/uv…）或「无路由信号 ∧ 无领域信号 ∧ 无格网指代」→ 能力说明（clarify-v1）。
9. **RC4 缺失上下文守卫**（仅确定性模式）：文本含格网指代（格网/选中/这里/上一个/R0C0 形态/this grid/selected…）但既无选中/显式格网、也无任何路由信号 → 缺失上下文澄清（missing_ref），**绝不落区域摘要**。

## 2. 路由分支（按序；`compareEntry` 含 degree-adverb 排除）

| 序 | 分支 | 触发（摘要） | 动作 |
|---|---|---|---|
| 1 | HOTSPOTS 行动 | 行动范围=HOTSPOTS | recommend_actions(热点) |
| 2 | GRID 行动 | 行动范围=GRID ∧ selected∨显式格网（**水域 → 422**） | recommend_actions(格网) |
| 3 | 指代无选中 | 这里/这个格子/this grid ∧ 无选中 | summary |
| 4 | 比较 | compareEntry：比较词表 ∨ 哪个热点∧人口 ∨ ≥2 显式格网∧比较词；**排除「比较高/较低」degree-adverb**；数据源比较（landsat/sentinel/era5/…/地表温度/气温/temperature/lst）→ methodology；**<2 个可比较格网 → 回退热点排名** | compare_grids |
| 5 | 格网检查 | (selected∨显式) ∧ 格网指代 ∧ 检查/查看/inspect/是多少/数据/data/数值/指标/详情/detail/check | inspect_grid |
| 6 | 热点排名 | top/热点/最高/最热/最危险/hottest/rank highest/… ∧ **非 LST 问句**（surface temperature/lst/地表温度让路给查询） | list_hotspots(3) |
| 7 | 条件查询 | 筛/找/列出/排列/排给/看看/有哪些/高暴露/…/populated/relatively green/temperature/… | query_grids；**链式**：同句含 解释/构成/explain/composition/driver → 追加 explain(首个结果)（上限 2 次公共工具，tool_trace 逐步记录） |
| 8 | 水域解释 | selected ∧ 水域 ∧ 风险 | explain_risk |
| 9 | 数据模式 | 数据模式/模型状态 | summary |
| 10 | 方法论 | 方法/公式/era5/数据/水域/阈值/限制/局限/…/method/water/exclusion/limitation/data | get_methodology（topic 规则见实现） |
| 11 | 兜底 | selected → explain；显式格网 → explain；否则 summary | — |

## 3. 冲突解决机制

- **顺序优先**：守卫 > 行动 > 比较 > 检查 > 热点 > 查询 > 方法论 > 兜底；「surface temperature 热点排序」类混合句由分支 6 的 LST 让路规则消解。
- **degree-adverb 排除**：`比较高/较低/大小多少好差` 使「比较」不再触发比较分支（可与服务词组合，如 compare/difference 仍可触发）。
- **比较分支保底**：可比较格网 <2 → 热点排名（绝不渲染单格网差异或伪造数值）。
- **水域比较**：工具层拒绝（`COMPARE_UNAVAILABLE_NON_URBAN_WATER` → 422），渲染层不可能接触 null 分差。

## 4. Validator 契约（Phase 1.6 增补）

- 既有：定量必须引用、未知 E-ID、逐数字容差（0.15/1%；整数显示取整 ±0.5）、禁止情景措辞、绝对化措辞、地图动作上限。
- 新增 **格网归属**：句子显式点名格网 X 而所引证据属于格网 Y → `grid attribution mismatch`。
- 已知局限（记录未修）：数字核查的引用集合是全句级（本实现按句收集引用，但容差比较仍允许跨句借用同一答案中其他证据值）；单位与数据版本字段未参与校验。
