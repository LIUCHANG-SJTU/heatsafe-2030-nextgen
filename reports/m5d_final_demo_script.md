# HeatSafe 2030 Final Competition Presentation Script

Target duration: 3 minutes 45 seconds to 4 minutes 30 seconds.

This is the fixed competition path. Keep the product in Chinese mode for the main presentation. Use English mode only when the judging context requires it. Do not introduce the formula before the audience understands the problem and the map.

## 1. Establish the problem and the product — 20 seconds

Screen action: Open the Overview at the top of the page. Keep the slogan, public-data statement, and six key indicators visible.

Chinese narration:

> 极端高温风险并不只由温度决定。相同的高温条件下，人口暴露、脆弱人群和绿地适应能力，会让不同区域形成不同的治理优先级。HeatSafe 2030 把公开空间数据转化为一条从风险识别、原因解释到行动建议的可追溯决策链。

English key expression:

> HeatSafe turns public spatial data into a traceable chain from risk identification to grounded action priorities.

## 2. Show where risk is highest — 35 seconds

Screen action: Scroll to the Hangzhou analysis-area heat-risk map. Point to the gradient and the excluded-water color. Select the first hotspot, `M4B-R-5EEC8B7710-G-R16-C13`.

Chinese narration:

> 我们把杭州 5 km × 5 km 分析区域划分为 400 个 250 米格网，其中 315 个是可分析陆地，85 个水域格网按既定规则排除。颜色越深，表示在当前分析区域内部的相对治理优先级越高。当前第一名格网的相对风险是 90.2，风险分位为 100%。

English key expression:

> Darker cells indicate a higher relative priority within the current analysis area; excluded water remains visually separate.

## 3. Explain why the selected grid is high risk — 35 seconds

Screen action: In Selected Grid, point to Risk 90.2, population 1,589, median LST 51.2°C, and the H/E/V/A decomposition.

Chinese narration:

> HeatSafe 不把 90.2 当成黑箱分数。这个格网可以继续拆解为热危险度、人口暴露、脆弱性和适应能力缺口。当前最大加权贡献项是热危险度 33.6 分，同时人口暴露贡献 25.0 分、脆弱性贡献 20.0 分。这里说的是模型中的最大加权贡献项，不是因果驱动。

English key expression:

> The score is decomposable. Hazard is the largest weighted contribution, not a causal claim.

## 4. Let the Agent compare priorities — 45 seconds

Screen action: Open `HeatSafe 智能决策助手` and ask exactly:

> 把我现在选中的格网和风险排名第二的格网比较一下，主要差在哪里？

Wait for the grounded answer. Point to the two grid IDs, risk difference, population difference, LST difference, green-fraction difference, and Evidence IDs.

Chinese narration:

> 这里不是预先写好的文本。Agent 理解了“当前选择格网”和“风险第二名”，先解析真实热点排名，再调用比较工具，只比较这两个目标格网。最终差异全部绑定到返回的 Evidence。

English key expression:

> The Agent resolves the selected grid and the second-ranked grid, calls public HeatSafe tools, and binds every reported difference to Evidence.

## 5. Move from diagnosis to action — 55 seconds

Screen action: Ask exactly:

> 这个区域应该优先做什么？

After the answer appears, close the Agent and select `查看优先行动`. Show Priority 1 in the Action Card panel.

Chinese narration:

> 这是 HeatSafe 从风险地图升级为城市高温治理决策助手的关键一步。行动类别来自冻结的治理行动目录，优先级由现有加权贡献分确定，不由大模型自由编写。当前前三项依次是热暴露缓解、人口暴露管理和脆弱人群保护。33.6 分解释的是为什么热暴露缓解排第一，不代表实施以后能降低 33.6 分风险。

English key expression:

> The catalog defines the action families, existing contribution points determine priority, and the language model handles interaction rather than inventing measures.

## 6. Show why the recommendation is trustworthy — 30 seconds

Screen action: Point to Why, Evidence chips, WHO, UN-Habitat, `DECISION_SUPPORT_HEURISTIC`, and the limitation statement on the Action Card.

Chinese narration:

> “这里优先解决什么”来自本地 H/E/V/A Evidence；“这类问题可以考虑哪些治理措施”来自 WHO 和 UN-Habitat 的公开指南。每张卡都保留本地证据、权威 guidance 和能力边界，因此建议可追溯、可审计。

English key expression:

> Local Evidence determines what to prioritize; WHO and UN-Habitat guidance supports the available action categories.

## 7. End with the capability boundary — 30 seconds

Screen action: Open the Agent again and ask exactly:

> 这些措施能让风险下降多少？

Point to the refusal. Do not add a verbal estimate after the system refuses.

Chinese narration:

> 当前 Evidence 不能可靠预测措施实施后的风险降幅，所以 HeatSafe 不会生成未经验证的数值。它能帮助城市管理者识别风险、解释原因、比较优先级并形成行动方向，同时明确知道自己不能回答什么。

English key expression:

> HeatSafe knows what the Evidence supports, and it refuses to invent an intervention-effect number.

## Closing line — 10 seconds

Chinese narration:

> HeatSafe 2030：看见热风险，行动有依据。

English key expression:

> HeatSafe 2030: See the heat risk. Act on evidence.

## Pre-stage Checklist

- Confirm the interface starts in `zh-CN` and the first hotspot is selected.
- Confirm backend status shows eight public tools, `REAL`, scenario simulation disabled, and external web disabled.
- Confirm the map, Action Cards, and Agent drawer have loaded before the judges enter.
- Keep the three approved questions ready in a plain-text presenter note.
- Use the deterministic Action Card panel if venue connectivity delays the live model response.
- Do not claim citywide absolute risk, intervention-effect magnitude, mortality probability, or causality.
