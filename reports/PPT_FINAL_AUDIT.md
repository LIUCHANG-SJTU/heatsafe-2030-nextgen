# HeatSafe 2030 — PPT 逐页审计报告

**审计日期**: 2026-10-05  
**审计对象**: `HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_FINAL.pptx` (20 页)  
**审计原则**: 只列真正需要修改的问题，不做无必要改动

---

## 审计总览

| 严重性 | 数量 | 说明 |
|--------|------|------|
| HIGH | 3 | 与公网实际架构矛盾，必须修改 |
| MEDIUM | 4 | 术语/合规问题，建议修改 |
| LOW | 2 | 可选优化，不改不影响提交 |
| PASS | 11 | 无需修改 |

---

## 逐页审计

### P1 — 封面 ✅ PASS

| 字段 | 内容 |
|------|------|
| 团队名 | 热韧智行 |
| 产品名 | HeatSafe 2030 |
| 标语 | 看见热风险，行动有依据。 |
| 徽章 | REAL PUBLIC DATA / 20×20 GRID / 250m / RELATIVE RISK |
| 赛事 | 2026 联合国数据马拉松中国赛 |

**审计结果**: 无问题。团队名可出现，无个人信息，无机构名。

---

### P2 — 目录 ✅ PASS

- 五部分结构完整
- Pipeline: DATA → DIAGNOSIS → EXPLANATION → PRIORITY → ACTION → EVIDENCE
- 无问题

---

### P3 — 研究背景 ✅ PASS

- 极端高温治理挑战
- H/E/V/A 四组件定义清晰
- 治理者核心问题正确
- 无问题

---

### P4 — 从"哪里热"到"先做什么" ✅ PASS

- 三个缺口: PRIORITY / EXPLANATION / ACTION
- 过渡表述合理
- 无问题

---

### P5 — 解决方案总览 ⚠️ LOW

**当前内容**:
- 七步 pipeline，其中第 05 步为 "GROUNDED AGENT (理解与规划)"

**问题**:
| 字段 | 值 |
|------|-----|
| page | P5 |
| issue | "理解与规划" 可能被评委理解为 LLM 语义理解 |
| severity | LOW |
| why | 当前公网实现是确定性意图路由，不是 LLM 理解 |
| exact_replacement | "GROUNDED AGENT (证据约束推理)" 或 "GROUNDED AGENT (受限推理与规划)" |
| visual_re_render | 否，仅文字替换 |

**建议**: 修改为 "GROUNDED AGENT (证据约束推理)" 更精确。但 "理解与规划" 在中文语境下也可指系统功能而非实现方式，因此不改也可接受。

---

### P6 — 公开数据来源 ⚠️ MEDIUM

**当前内容**:
- WorldPop 2026, Landsat 9, Sentinel-2, ERA5-Land
- WHO / UN-Habitat 作为行动建议参考资料

**问题**:
| 字段 | 值 |
|------|-----|
| page | P6 |
| issue | 需确认 6 个数据源是否都有完整官方 URL |
| severity | MEDIUM |
| why | 赛事要求明确数据来源、机构、用途、公开获取方式和可点击官方链接 |
| exact_replacement | 需核验每个数据源是否有以下完整信息：Dataset name / Source institution / Purpose / Public access method / Clickable official URL |
| visual_re_render | 可能需要在 PPT 中补充或确认 URL 文本 |

**建议**: 在 P6 或配套文档中确保以下 URL 完整出现：
- WorldPop: https://www.worldpop.org/
- Landsat 9: https://earthexplorer.usgs.gov/
- Sentinel-2: https://browser.dataspace.copernicus.eu/
- ERA5-Land: https://cds.climate.copernicus.eu/
- WHO: https://www.who.int/health-topics/heat-health
- UN-Habitat: https://unhabitat.org/urban-heat

---

### P7 — 250m 格网统一 ✅ PASS

- 400 total / 315 land / 85 water / 244,916 population
- 水域排除规则清晰
- 无问题

---

### P8 — H/E/V/A 风险模型 🔴 HIGH + MEDIUM

**当前内容**:
- 风险公式完整
- 包含 "PRELIMINARY_HEURISTIC" 和 "RELATIVE_WITHIN_DEMO_AOI" 标签

**问题 1**:
| 字段 | 值 |
|------|-----|
| page | P8 |
| issue | 显示内部元数据 "PRELIMINARY_HEURISTIC" |
| severity | MEDIUM |
| why | 这是内部科学状态码，不应直接出现在参赛 PPT 中 |
| exact_replacement | 替换为观众友好表述："初步风险模型 / 用于当前分析区域内相对排序" |
| visual_re_render | 是，需要重新排版该标签区域 |

**问题 2**:
| 字段 | 值 |
|------|-----|
| page | P8 |
| issue | 显示 "RELATIVE_WITHIN_DEMO_AOI"，包含 "DEMO" |
| severity | HIGH |
| why | "DEMO" 不应出现在正式参赛材料中；这是内部标识符 |
| exact_replacement | 替换为："当前分析区域内相对风险排序" 或 "RELATIVE WITHIN CURRENT ANALYSIS AREA" |
| visual_re_render | 是 |

**注意**: 风险边界声明（"不表示城市级绝对风险、死亡概率..."）必须保留，这是科学合规的核心。

---

### P9 — Agent 架构 🔴🔴🔴 CRITICAL — 必须修改

**当前内容**:
- 架构图第二步为 "GLM AGENT (intent+planning)"
- 可能包含 "LLM 负责理解与规划" 或类似表述
- 8 步 pipeline: USER → GLM AGENT → PUBLIC TOOLS → DATA SERVICE → EVIDENCE LEDGER → RENDERER → VALIDATOR → GROUNDED ANSWER

**问题 1 — CRITICAL**:
| 字段 | 值 |
|------|-----|
| page | P9 |
| issue | 架构图核心组件标注为 "GLM AGENT" |
| severity | HIGH (CRITICAL) |
| why | 当前公网部署 PUBLIC_PROVIDER=NONE，完全不依赖 GLM。架构图给评委的印象是产品必须调用 GLM 才能工作，这与事实矛盾。 |
| exact_replacement | 将 "GLM AGENT" 替换为 "HeatSafe Agent" 或 "Grounded Agent"。架构流程改为：USER → INTENT ROUTER (受限意图路由) → TOOL PLANNER (工具规划) → PUBLIC TOOLS → ... 或简化为：USER → HeatSafe AGENT (证据约束推理) → PUBLIC TOOLS → DATA SERVICE → EVIDENCE LEDGER → RENDERER → VALIDATOR → GROUNDED ANSWER |
| visual_re_render | 是，需要重绘架构图 |

**问题 2**:
| 字段 | 值 |
|------|-----|
| page | P9 |
| issue | 如有 "LLM 负责理解与规划" 表述 |
| severity | HIGH |
| why | 公网版本不调用任何 LLM |
| exact_replacement | "自然语言问题通过受限意图路由与工具规划进入 HeatSafe Agent；事实、数值、优先级与边界全部由冻结数据、受限工具和 Evidence 控制。" |
| visual_re_render | 是 |

**推荐处理方式**:
1. 将 "GLM AGENT" 改为 "HeatSafe Agent"
2. 如需提及 GLM：在页面底部或角落注明 "可选研究 provider，当前公网部署未启用"
3. 保持 8 工具、4 层能力、边界声明不变

---

### P10 — Agent 对比示例 ✅ PASS

- 用户问题合理
- TOP 1 / RANK 2 数据正确
- Delta 值正确
- 无问题

---

### P11 — 行动优先级与 Evidence ✅ PASS

- H/E/V/A 分解正确
- 优先行动排序正确
- 信任链: Evidence + WHO + UN-Habitat
- "Contribution points determine PRIORITY, not intervention effectiveness" 表述准确
- 无问题

---

### P12 — 风险分布 ✅ PASS

- 315 land grids 空间分异
- 统计量: Median 53.5, P90 77.5, Maximum 90.2
- 图表正确
- 无问题

---

### P13 — Top-1 格网深度分析 ✅ PASS

- Grid R16-C13 数据完整
- Risk 90.2, LST 51.2°C, Green 22.6%
- "最大加权贡献项为 Hazard 33.6 pts；该结果不表示因果驱动" — 表述准确
- 无问题

---

### P14 — 热点识别 ✅ PASS

- Top-1 + Top 2-10 ranking
- 数据来源为冻结制品
- 无问题

---

### P15 — 产品平台截图 ⚠️ MEDIUM

**当前内容**:
- 三个集成视图: SELECTED GRID (90.2 RISK), DECISION AGENT (EVIDENCE), ACTION CARD (PRIORITY 1)

**问题**:
| 字段 | 值 |
|------|-----|
| page | P15 |
| issue | 截图可能与当前公网版本不一致 |
| severity | MEDIUM |
| why | PPT 制作于 9 月 13 日，此后 Agent 名称、Evidence 文案、UI 可能有更新 |
| exact_replacement | 需从 https://heatsafe-2030.pages.dev 重新截图，确认：新 Agent 名称、新 Evidence 文案、Grid R16-C13、22.6% green fraction、无 "REAL Evidence"、无旧版本号、无旧 fallback 文案、无旧 engineering metadata |
| visual_re_render | 是，需要替换截图图片 |

**建议**: 使用干净浏览器环境（无登录状态、无插件、无个人信息），访问公网 URL 重新截取。

---

### P16 — 系统验证 ⚠️ MEDIUM

**当前内容**:
- 425/425 Backend, 32/32 Frontend, 50/50 Offline Agent
- 0 Invalid Evidence, 0 Unsupported numeric
- Unseen holdout: 12/18

**问题**:
| 字段 | 值 |
|------|-----|
| page | P16 |
| issue | 工程测试数字可能已过时 |
| severity | MEDIUM |
| why | 425/425 来自 M5D.1 报告，32/32 来自较早的前端测试统计。如果此后有更新，数字可能不准确。 |
| exact_replacement | 方案 A（优先）：降低具体数字存在感，强调 "scientific artifacts frozen / Evidence binding / fail-closed boundary / public browser acceptance / regression verification passed"。方案 B：如保留数字，必须从真实报告重新验证。 |
| visual_re_render | 可能 |

**注意**: "Engineering verification != scientific model accuracy" 声明必须保留。

---

### P17 — 利益相关方 ✅ PASS

- 四类角色: CITY MANAGER / PUBLIC HEALTH / URBAN PLANNING / COMMUNITY
- 描述准确
- 无问题

---

### P18 — SDG 对齐 ✅ PASS

- SDG 3 / 10 / 11 / 13
- 声明 "SDG 是国际价值映射；本地治理优先级仍由 HeatSafe Evidence 决定" — 准确
- 无问题

---

### P19 — 可迁移性 ✅ PASS

- 6 步迁移路径
- 未来需求
- 边界声明
- 无问题

---

### P20 — 尾页 ✅ PASS

- 标语重复
- Pipeline 重复
- 赛事名称
- 无问题

---

## 必须修改汇总

| 优先级 | 页 | 修改内容 | 类型 |
|--------|-----|----------|------|
| 1 | P9 | "GLM AGENT" → "HeatSafe Agent"；重绘架构图 | 架构图重绘 |
| 2 | P9 | "LLM 负责理解与规划" → 确定性推理表述 | 文字替换 |
| 3 | P8 | "RELATIVE_WITHIN_DEMO_AOI" → "当前分析区域内相对排序" | 文字替换+重排 |
| 4 | P8 | "PRELIMINARY_HEURISTIC" → 观众友好表述 | 文字替换+重排 |
| 5 | P15 | 重新截取公网产品截图 | 图片替换 |
| 6 | P6 | 确认 6 个数据源完整官方 URL | 文字补全 |
| 7 | P16 | 确认或更新工程测试数字 | 文字确认/替换 |
| 8 | P5 | "理解与规划" → "证据约束推理" (可选) | 文字替换 |

---

## 不需要修改的页面

P1, P2, P3, P4, P7, P10, P11, P12, P13, P14, P17, P18, P19, P20 — 共 14 页无需修改。

---

## 修改后需要重新生成

1. PPT 修改后需重新导出 PDF
2. P9 架构图需要重绘（建议用 PPT 原生形状，保持风格一致）
3. P15 截图需要从公网重新截取
4. `championship_final_render/` 中的 20 张 PNG 需要重新生成

---

*PHASE B 审计完成。等待确认哪些修改执行后进入 PHASE C。*
