# PHASE231_QC_INTERPRETATION — QC 空字段解释（如实：UNVERIFIED）

目标窗口 299 条报告的 `temperature_Quality_Code` **全部为空**。尝试抽取官方 `ghcnh-columns.pdf` 列定义文本失败（PDF 字体编码无法用现有工具可靠解码）——按协议保留 **UNVERIFIED**：该空值的确切语义（未标注/通过/未检查）**未获官方文档证实**。

已做的替代性质量核查（不等同 QC）：物理值域 25–39 °C 合理；双报告类型（FM15/FM16）交叉存在；144 小时零缺测；与 ERA5 时间结构 r=0.85。

未来 CMA 接入的质量 Schema 建议字段：`qc_status ∈ {PASS,FAIL,UNPROVIDED,UNVERIFIED}` + `source_code` + 原始标记，禁止把 UNPROVIDED 显示为 PASS。
