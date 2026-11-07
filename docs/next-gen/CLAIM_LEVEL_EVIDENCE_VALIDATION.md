# CLAIM_LEVEL_EVIDENCE_VALIDATION — 证据声明级绑定（Phase 1.7 Task C）

## 1. 绑定模型

每个**句子**（分隔符：。；！？\n，）是独立声明单元：
- 句内引用集 = 该句声明的 `[E#]`（紧跟句界之后的引用组经规范化归属前一句——finalizer 的 `…。[E1]` 格式）；
- 句内每个数字 token 必须被**本句**引用的证据以该 token 的显示容差覆盖；
- 无引用句含数字 → `uncited numeric claim`（methodology 全句引用除外）。

**跨句借用已消除**：旧实现把全答案引用值放入同一候选池；新实现候选池 = 本句引用集。

## 2. 单位兼容

- `…°C` 声明 → 本句必须含温度事实（`unit=="°C"` 或 metric 含 lst）；否则 `unit mismatch`。
- 已补齐契约单位：`lst_delta`（°C）、query 行事实（people/°C//100）、query 阈值。
- 比例/百分数按 token 形态（%/百分位上下文）双表示匹配。

## 3. 显示容差（按声明形态，非按指标）

| token 形态 | 容差 | 依据 |
|---|---|---|
| 整数（含千分位） | max(0.5, 1%) | 分组显示取整 |
| 1 位小数 | 0.15 | 1 位小数显示 |
| 百分数 | 0.15 | 1 位小数百分比 |
| °C | 0.15 | 1 位小数温度 |

## 4. 数据版本一致性

同一答案中所有**数值型**事实的 `source_ref|data_mode` 必须唯一；非数值事实（WHO/UN-Habitat 引用、目录版本、methodology 文本）不参与版本判定。违规 → `data version mismatch`。

## 5. 状态化正则缺陷（本轮发现并修复）

模块级 `/g` 正则调用 `.test()` 会推进 `lastIndex`，使后续 `matchAll` 从污染位置开始——篡改检测随调用顺序随机漏判（e2e 用例 C 首轮 PASS 即此因）。修复：禁止对全局正则调用 test/exec，统一 `match()`（/g 忽略 lastIndex），附代码注释。

## 6. 端到端负面测试

`tests/evidence_e2e.test.mjs` 6 项 + Python 5 项：篡改 6 类 × （validator 检测 → 边界终检 → HTTP 422 / SSE 零 token）→ 澄清零证据。全部通过。

## 7. 已知局限（记录未修）

- 单位校验仅覆盖 °C 类；people/fraction 的单位错配未独立校验。
- 版本校验信任 `source_ref` 字段自报，未校验制品哈希链。
- 百分位上下文窗口 ±14 字符，极端长修饰语可能误判。
