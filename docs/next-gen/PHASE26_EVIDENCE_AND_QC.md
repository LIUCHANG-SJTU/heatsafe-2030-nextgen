# PHASE 2.6 — Evidence and QC

## 每张图的追溯路径

页面数值 → `research_dashboard_v1.json` 字段 → `meta.sources`（11 个源文件 SHA-256，构建时验证）→ `evidence` 索引（EV-SEASONAL-V1 … EV-AOI，含源路径）→ Phase 2.5/2.5.1 结果文件与冻结配对 CSV。

无任何"不可追溯指标"：柱图的每个数字都能在契约 JSON 里 grep 到；契约 JSON 的每个数都能在 phase25/251 文件里找到出处。

## QC 呈现规则

| 年 | 证据等级 | 页面呈现 |
|---|---|---|
| 2023 | QC-LABELLED | 绿点 + "QC-LABELLED"（**不**译作"通过"——码 1/2 语义 UNVERIFIED） |
| 2024 | QC-LABELLED | 同上（含 1 条码 2） |
| 2025 | PARTIAL-QC | 琥珀点（199 条空码） |
| 2026 | QC-UNLABELLED | 橙红点 + "QC-UNLABELLED"，**不是**绿色成功态 |

数值有效率与正式 QC 通过率严格区分：页面只展示有效样本数（n 小时/日）与 QC 等级徽章，没有任何"质控通过率"表述。NOAA 质量码官方释义仍未取得（文档 404），页面上 2026 徽章文案为 UNVERIFIED。

## Manifest 已知问题的呈现

"证据与QC"首屏第一块即"已知问题披露"：

- `seasonal_v1_manifest_mismatch` [disclosed_not_silent]——写明 1/44 失配、原因（先哈希后覆盖）、审计文件位置；
- `qc_2026_unlabelled` [open]；
- `retrospective_not_blind`。

只有 `research_dashboard_v1` 自身的 release_manifest（全部哈希匹配）才构成"完整性通过"；页面版本行展示其 git 版本，供评委对照。

## 证据清单（8 条）

EV-SEASONAL-V1（冻结配对）、EV-P25-EVAL（跨年评价）、EV-P251-TZ（时区修正）、EV-P251-NEG24（2024 负迁移）、EV-P251-BOOT（块 bootstrap）、EV-P251-QC（QC 分级）、EV-GRID（显式格点+逐位一致）、EV-AOI（AOI 来自冻结制品）。
