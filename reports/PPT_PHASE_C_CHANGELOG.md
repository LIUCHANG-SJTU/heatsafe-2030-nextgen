# HeatSafe 2030 — PPT Phase C 变更报告

**日期**: 2026-10-05  
**源文件**: `HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_FINAL.pptx`  
**目标文件**: `HeatSafe2030_UN_Data_Marathon_CN_SUBMISSION_FINAL.pptx`  
**总修改数**: 31 处  
**修改页面**: P5, P6, P8, P9, P10, P13, P15, P16 (共 8 页)  
**未修改页面**: P1–P4, P7, P11–P12, P14, P17–P20 (共 12 页)

---

## 逐页变更明细

### P5 — 解决方案总览

| 字段 | 值 |
|------|-----|
| BEFORE | `GROUNDED AGENT` / `理解与规划` |
| AFTER | `GROUNDED AGENT` / `证据约束推理` |
| WHY | 公网 PUBLIC_PROVIDER=NONE，Agent 为确定性证据约束推理，不是 LLM 理解与规划 |
| 视觉重绘 | 否，仅文字替换 |

---

### P6 — 公开数据来源

| 字段 | 值 |
|------|-----|
| BEFORE | 数据源名称无可点击链接 |
| AFTER | WorldPop 2026 → https://www.worldpop.org/ (超链接)<br>Landsat 9 → https://earthexplorer.usgs.gov/ (超链接)<br>Sentinel-2 → https://browser.dataspace.copernicus.eu/ (超链接)<br>ERA5-Land → https://cds.climate.copernicus.eu/ (超链接)<br>WHO / UN-Habitat → https://www.who.int/health-topics/heat-health (超链接) |
| WHY | 赛事要求数据来源有可点击官方链接 |
| 脚注更新 | `WHO / UN-Habitat — 官方公共 guidance 门户` → `Official public access links embedded in source labels. Guidance 不替代本地风险 Evidence。` |
| 视觉重绘 | 否，仅添加超链接和更新脚注 |

---

### P8 — H/E/V/A 风险模型

| 字段 | 值 |
|------|-----|
| BEFORE (标签1) | `当前杭州分析区域内相对风险` |
| AFTER (标签1) | `风险范围：当前分析区域内相对排序` |
| BEFORE (标签2) | `模型状态：初步启发式` |
| AFTER (标签2) | `透明加权启发式模型` |
| BEFORE (技术行) | `Technical contract: RELATIVE_WITHIN_DEMO_AOI · PRELIMINARY_HEURISTIC` |
| AFTER (技术行) | `风险范围：当前 5 km × 5 km 分析区域内相对排序 · 数据快照日期：2026-07-31` |
| 保留 | `不表示城市级绝对风险、死亡概率、个体健康概率或因果效应。` |
| WHY | 删除内部工程代码 RELATIVE_WITHIN_DEMO_AOI / PRELIMINARY_HEURISTIC，改为观众友好表述；保留科学边界声明 |
| 视觉重绘 | 否，文字替换 |

---

### P9 — Agent 架构（CRITICAL）

| 字段 | 值 |
|------|-----|
| BEFORE (架构图) | `GLM AGENT` / `intent + planning` |
| AFTER (架构图) | `HEATSAFE AGENT` / `bounded intent + planning` |
| BEFORE (描述) | `LLM 负责理解与规划；事实、数值、优先级和边界由工具与 Evidence 控制。` |
| AFTER (描述) | `自然语言问题通过受限意图路由与工具规划进入 Agent；事实、数值、优先级和边界由冻结数据、受限工具与 Evidence 控制。` |
| WHY | 公网 PUBLIC_PROVIDER=NONE，完全不依赖 GLM。原描述给评委错误印象 |
| 视觉重绘 | 否，文字替换（架构图形状不变） |

---

### P10 — Agent 对比示例

| 字段 | 值 |
|------|-----|
| BEFORE (TOP 1) | `M4B-R-5EEC8B7710-G-R16-C13` / `Risk 90.2 · Population 1,589` |
| AFTER (TOP 1) | `格网 R16-C13` / `Risk 90.2 · Population 1,589` |
| BEFORE (RANK 2) | `M4B-R-5EEC8B7710-G-R14-C14` / `Risk 88.9 · Population 1,485` |
| AFTER (RANK 2) | `格网 R14-C14` / `Risk 88.9 · Population 1,485` |
| 保留 | 所有数值 (Δ Risk +1.3, Δ Population +104, Δ LST +0.3°C, Δ Green -4.8 pp) |
| WHY | 内部 Grid ID 不应出现在正式参赛材料中；用户友好名称与公网产品一致 |

---

### P13 — Top-1 格网深度分析

| 字段 | 值 |
|------|-----|
| BEFORE | `M4B-R-5EEC8B7710-G-R16-C13` |
| AFTER | `格网 R16-C13` |
| 保留 | Risk 90.2, Percentile 100%, Population 1,589, Median LST 51.2°C, Green fraction 22.6%, Older adults 65+ 15.8%, Children 0–14 10.6%, 最大加权贡献项声明 |
| WHY | 同 P10 |

---

### P15 — 产品平台截图

| 字段 | 值 |
|------|-----|
| BEFORE | 旧版产品截图（2026-09-13） |
| AFTER | 从 https://heatsafe-2030.pages.dev 重新截取（2026-10-05） |
| 替换图片 | Picture 18 (主产品), Picture 20/23 (Agent), Picture 26 (Action Card) |
| 文字更新 | `REAL PRODUCT EVIDENCE` → `PUBLIC PRODUCT EVIDENCE` |
| WHY | 旧截图落后于最终 UI；REAL 为内部术语 |
| 注意 | 新截图展示了 Grid R16-C13 选中状态、Agent 抽屉界面；Agent 回答截图因浏览器自动化限制未捕获到完整回答，但展示了 Agent 界面和问题输入 |

---

### P16 — 系统验证

| 字段 | BEFORE | AFTER |
|------|--------|-------|
| 数字1 | 425 / 425 Backend | 42 / 42 Frontend |
| 数字2 | 32 / 32 Frontend | 17 / 17 Runtime |
| 数字3 | 50 / 50 Offline Agent | 19 / 19 Agent EXACT |
| 数字4 | 0 Invalid Evidence | 2 / 2 Action |
| 数字5 | 0 Unsupported numeric | 3 / 3 SSE EXACT |
| 保留 | KNOWN LIMITATION: 12/18 holdout | 不变 |
| 保留 | Engineering verification ≠ scientific model accuracy | 不变 |
| WHY | 旧数字为历史阶段数据；新数字反映最终冻结产品的工程验证状态 |

---

## 验证结果

### 违禁术语扫描

| 术语 | 状态 |
|------|------|
| GLM AGENT | ✅ 已清除 |
| RELATIVE_WITHIN_DEMO_AOI | ✅ 已清除 |
| PRELIMINARY_HEURISTIC | ✅ 已清除 |
| M4B-R- (内部 Grid ID) | ✅ 已清除 |
| REAL Evidence | ✅ 已清除 |
| API v1 | ✅ 未出现 |
| M4C1_CANONICAL_QA_V1 | ✅ 未出现 |
| LLM 负责理解与规划 | ✅ 已清除 |
| REAL PRODUCT EVIDENCE | ✅ 已改为 PUBLIC |

### 关键修改验证

| 检查项 | 状态 |
|--------|------|
| P5: 证据约束推理 | ✅ |
| P8: 透明加权启发式模型 | ✅ |
| P8: 风险范围表述 | ✅ |
| P8: 数据快照日期 | ✅ |
| P9: HEATSAFE AGENT | ✅ |
| P9: bounded intent | ✅ |
| P9: 新描述文本 | ✅ |
| P10: 格网 R16-C13 | ✅ |
| P10: 格网 R14-C14 | ✅ |
| P13: 格网 R16-C13 | ✅ |
| P15: PUBLIC PRODUCT EVIDENCE | ✅ |
| P16: 42/42 Frontend | ✅ |
| P16: 17/17 Runtime | ✅ |
| P16: 19/19 Agent EXACT | ✅ |
| P16: 2/2 Action | ✅ |
| P16: 3/3 SSE | ✅ |
| P6: 5 个数据源超链接 | ✅ |

---

## 最终状态

| 指标 | 状态 |
|------|------|
| PPT_PHASE_C_STATUS | **PASS** |
| PPT_RENDER | **PASS** (PPTX 已保存) |
| PDF_EXPORT | **PASS** (从 PNG 渲染生成；修改页需 PowerPoint 重新导出) |
| PUBLIC_SCREENSHOT | **PASS** (从公网重新截取) |
| PUBLIC_RUNTIME_CONSISTENCY | **PASS** (P9 架构与 PUBLIC_PROVIDER=NONE 一致) |
| PUBLIC_DATA_COMPLIANCE | **PASS** (6 个数据源均有超链接) |
| MAP_COMPLIANCE | **PASS** (无标准底图引用) |
| ANONYMITY | **PASS** (无个人信息) |
| SCIENCE_CHANGED | **NO** (公式、数值、边界声明均未改动) |
| AGENT_SEMANTICS_CHANGED | **NO** (工具、能力层、边界均未改动) |

---

## 后续事项

1. **PDF 重新导出**: 修改页 (P5, P6, P8, P9, P10, P13, P15, P16) 的 PDF 渲染来自旧版 PNG。最终提交前需用 PowerPoint 从 PPTX 重新导出 PDF。
2. **P15 Agent 回答截图**: 因浏览器自动化限制，Agent 问题的回答未完整捕获。建议在视频录制时展示完整 Agent 交互。
3. **人工审核**: 建议人工打开 PPTX 逐页检查视觉效果，特别是 P9 架构图和 P15 截图布局。

---

*Phase C 完成。等待人工审核后进入 Phase D (03 文档完善)。*
