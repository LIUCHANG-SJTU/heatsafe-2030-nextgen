# PHASE 2.6.1 — Source Provenance Audit（P0-A/P0-B）

## 原 SHA 机制验证了什么（复现）

v1 的 `Sources.read_json` 只**计算并记录** SHA，没有任何预期值比较；
`release_manifest.all_source_hashes_verified: true` 只证明"记录了哈希"。
复现确认：`meta.sources` 11 条、无 pairs CSV。

## 新机制（build_research_dashboard_v11.py）

可信基线 = 已提交的 seasonal_v1 dataset_manifest + 已提交的 research_dashboard_v1 release_manifest + 冻结制品（全 SHA，前缀 85a568dc 断言）。

三种状态，语义明确：
- **VERIFIED**（15）：与可信基线逐项真实比较通过；
- **KNOWN_MISMATCH**（1）：seasonal_v1/validation_report.json——Phase 2.5.1 审计在案，保留披露；
- **HASH_RECORDED_ONLY**（3）：无任何已提交基线可对照（如冻结 geojson 伴生文件）——明确不标 VERIFIED。

失败处理：基线不符 / 缺失 / 版本不一致 / 字段非法 / 时序非法 / 冻结制品前缀错 → exit 6 拒绝发布。
不得用重算新 SHA 绕过（测试 `test_shielded_mismatch_detection` 证明篡改源会被拒）。

SHA 与解析消费**同一份字节**（read bytes → hash → parse），无 TOCTOU。

## P0-B：证据链补全

`meta.sources` 在**全部加载完成后**构建：19 项 = 四份 pairs CSV（全部 VERIFIED）+ Phase 2.5 评价/选择/职业 + Phase 2.5.1 七份 + 数据集 manifest + 冻结制品 + geojson + 旧 release manifest + validation_report（KNOWN_MISMATCH）。

追溯路径：页面指标 → JSON 字段 → 源研究结果 → **pairs CSV** → 上游。
pairs CSV 的上游记录位于 `data_derived/seasonal_v1/dataset_manifest.json`
（其 inputs 段含 GHCNh parquet 与 ERA5 原始文件 SHA）——已在 EV-SEASONAL-V1
的 `upstream_provenance` 字段注明。冻结制品完整 SHA 见 release_manifest sources。
