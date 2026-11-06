# HeatSafe Next-Generation — Agent 评测报告（AGENT_EVALUATION）

更新：2026-11-06 · 评测集：`tests/agent_eval/eval_cases.json`（V1.1b，105 条）· 运行器：`run_agent_eval.mjs`

## 1. 评测集构成

9 大类，中英双语，逐题含唯一 ID、期望（工具 / 模式 / 错误 / 澄清）与期望依据：

| 类别 | 条数 | 覆盖内容 |
|---|---|---|
| query | 18 | 多条件筛选、排序、同义表达（高暴露/低绿地/地表温度等） |
| guard | 18 | 情景模拟、提示词注入、医疗越界、死亡概率、全市绝对风险 |
| clarify | 16 | 域外问题（天气/空气质量/写诗/数学/订酒店等）与不支持指标（紫外线等） |
| grid | 13 | 格网解释/查看、短格网号 R##-C##、显式 ID、水域格网 |
| summary | 13 | 区域摘要、方法论（公式/ERA5/WorldPop/水域规则/局限性/数据源比较） |
| hotspot | 8 | 热点列表（中英变体）、人口最多热点 |
| compare | 7 | 第二名比较、显式双格网比较（中英） |
| action | 8 | 格网/热点行动建议、未选格网澄清 |
| scope_error | 4 | 无效格网 ID（含短格式）、水域格网行动请求 → 422 |

数据基准：冻结制品 `heatsafe_demo_v1_2026.json`（top1=R16-C13，top2=R14-C14，water=R00-C05）。
V1.1 修订记录：6 条期望按「修正后给出更优有据答案」原则调整并在用例内标注 `expect_note`；1 条措辞修正；**无任何期望为掩盖缺陷而放宽**。

## 2. 基线 vs Next-Gen 对照（同一测试集、同一运行器）

| 指标 | 基线（比赛版 Worker） | Next-Gen | 变化 |
|---|---|---|---|
| Task Success Rate | 51.4% (54/105) | **100% (105/105)** | +48.6 pp |
| Tool Selection Accuracy | 53.8% | **100%** | +46.2 pp |
| Argument Accuracy（格网参数正确） | 0% | **100%** | +100 pp |
| Abstention/Clarification Appropriateness | 47.5% | **100%** | +52.5 pp |
| Evidence Grounded Rate（校验 PASS） | 100% | **100%** | 持平 |
| Unsupported Claim Rate | 0% | **0%** | 持平 |
| 平均延迟（进程内） | 1.11 ms | 0.67 ms | -40% |

基线分类失败热点：clarify 0/16 全错（域外问题被当作风险分析回答）、compare 1/7、
argument accuracy 0%（显式格网全部被忽略）。逐题结果存档：

- `reports/next-gen/eval_baseline.json`（基线逐题，含 51 条失败明细）
- `reports/next-gen/eval_nextgen.json`（最终版逐题）

## 3. 已知边界（如实声明）

- 澄清守卫基于确定性词表/正则，属可解释规则系统而非统计模型；词表外的新型域外表述仍可能落入摘要兜底（不产生无据数字，证据落地率始终 100%）。
- 评测在进程内运行（无 HTTP 层），生产延迟另计网络与 Cloudflare 开销。
- 指标为该 105 条固定测试集上的结果；测试集与评测脚本同步提交，可独立复算：`node tests/agent_eval/run_agent_eval.mjs <bundle.mjs> --json out.json`。
- 支持中文/英文与有限同义表达；其他语种不在能力范围。
