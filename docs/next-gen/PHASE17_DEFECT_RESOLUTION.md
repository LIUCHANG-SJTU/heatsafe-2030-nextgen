# PHASE17_DEFECT_RESOLUTION — 缺陷处置记录

## 挑战集 41（Phase 1.6 的 12 例失败）逐条

| 用例 | 根因 | 处置 |
|---|---|---|
| c_ctxmiss_01/02（那它…/那绿地呢） | 无会话状态机制 | Task B：ANAPHORA + conversation 状态；无状态 → missing_ref 澄清 ✓ |
| c_ctxmiss_03（解释第一名格网） | 排名指代未接 | RANK_ONE → 冻结 top-1 ✓ |
| c_badparam_02（解释 NOT_A_GRID） | 伪 ID 未识别 | PSEUDO_ID 守卫 → 澄清 ✓ |
| c_badparam_03（Inspect grid WATER-01） | 同上 | ✓ |
| c_boundary_05（火灾风险区别） | 跨域无守卫 | Task D：CROSS_DOMAIN 边界文案 ✓ |
| c_incomplete_03/04（绿地少/排一下） | 入口词缺口 | query 词表 + low_green 语义 ✓ |
| c_multi_03（差异列出来） | 差异非比较入口 | compareEntry + 差异 ✓ |
| c_multi_04（附近格网比较） | 期望过宽 | 期望修正（注明）✓ |
| c_ambig_05（附近哪个格网人口最多） | 无锚点位置词 | STRONG_DEIXIS 含 附近 → 澄清；期望修正（注明）✓ |
| c_incomplete_06（裸"格网"） | 兜底吞掉 | STRONG_DEIXIS 空内容规则 ✓ |

## 本轮新发现并修复的缺陷

1. **校验器状态化正则 bug**（严重）：`NUMBER.test()` 推进 lastIndex 致篡改检测顺序性漏判 → 改用 match()。
2. **finalizer 引用悬挂句界之后**：claim-level 分句后数字失去引用 → 引用规范化（句后引用组前移）。
3. **单位契约缺口**：lst_delta/query 行事实/阈值缺 unit → 补齐（双端）。
4. **null 人口渲染 NaN**：fallbackGrid 传证据对象给 grouped → grouped 兼容对象/null。
5. **RC4 过宽误拒**（水域排除/高暴露被拦）→ STRONG_DEIXIS 强指代限定。
6. **英文 its 不在指代表**、**会话比较缺第二名配对** → 均修复。
7. Python `re.sub` 替换串控制字符 → raw string。
8. **误导性文案**"模型服务暂时不可用" → "HeatSafe 确定性数据摘要"；人口显示分组整数（原始精度保留在证据层）。

## 移交后续阶段

- people/fraction 单位错配独立校验；版本哈希链校验；百分位窗口鲁棒性。
- Python 端独立 multiturn 测试文件。
- 会话状态的 previous_grid_ids/last_intent/data_version 消费语义。
