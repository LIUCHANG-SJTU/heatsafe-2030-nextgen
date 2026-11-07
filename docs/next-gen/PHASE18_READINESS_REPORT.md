# PHASE18_READINESS_REPORT — 就绪度报告（十问速答）

1. **Phase 1.7 交付是否完整入库？** 是——五份文档在 `fffe216`（此前确有一度未跟踪，已在 1.8 开场修复并入库）；Python 多轮测试 `aca7a2f`；本轮末 `git ls-files` 实测 5 份文档全部 tracked，双仓 clean。
2. **科学与工程基线是否不变？** 是。全部回归矩阵复跑绿（Worker 23/23+9/9、Python 430+10 项 0 失败、oracle 逐字节、制品 sha256 未变、v3 标签原样）。
3. **三组是否统一工具与证据接口？** 是。B/C 走 `answerAgentWithProvider` → 同一 `intentRouteSignal` → 同一工具注册表 → 同一 EvidenceLedger → 同一 claim-level 校验器；守卫先于模型调用。
4. **MockProvider 测试是否通过？** 是。契约测试 9/9 入 npm test；三臂 mock 框架验证管线行为符合设计（含回退与记账）。
5. **新挑战集是否冻结？** 是。`comparison_cases.json` 41 题，提交 `040475a`，冻结于任何运行之前，同代理属性如实标注。
6. **是否实际使用了 LLM？** **否**。
7. **模型与成本？** 不适用（未调用，零费用）。
8. **已就绪 vs 待真实实验？** 已就绪：Adapter 架构、Schema 校验、B/C 臂、运行框架、逐题日志、配对统计脚本、前端会话透传（FE tsc/build 绿）。待真实实验：B/C 臂的任何能力数字、消融 2/3/4 的结论、成本-增益权衡判断。执行命令见 THREE_ARM_AGENT_COMPARISON.md。
9. **未解决的安全风险？** 三个开发仓无远程备份（方案已写入 SECURITY_AND_COST，待您批准后执行）；若未来授权真实 API，需先确认数据外发边界被接受。
10. **是否值得小规模真实试验？** 值得——框架成本极低（≤82 次调用、<1 美元量级），且 A 臂在冻结集的 4 例"复杂语言"失败正好是模型臂的目标场景；但**必须由您明确授权**后才会执行。

## 工程交付清单

`src/provider.ts`（Adapter+Schema+HTTP provider）· `answerAgentWithProvider`（B/C 双臂）· `tests/provider_contract.test.mjs`（9 项，入 npm test）· `tests/agent_eval/comparison_cases.json`（冻结 41 题）· `tests/agent_eval/run_three_arm.mjs`（三臂运行器）· 前端 conversation 透传（`f48df18`）· 六份文档 · 逐题报告 `reports/next-gen/phase18/`。
