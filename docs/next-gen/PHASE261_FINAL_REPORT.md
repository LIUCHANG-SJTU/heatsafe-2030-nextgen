# PHASE 2.6.1 — Final Report（十八问）

1. **原 SHA 机制验证了什么？** 只计算+记录，未与预期比较；`all_source_hashes_verified: true` 过强。已复现并修复。
2. **现在与哪些可信 SHA 真实比较？** 已提交的 seasonal_v1 manifest 与 v1 release_manifest 两条基线 + 冻结制品全 SHA（前缀断言）。15 项 VERIFIED、1 项 KNOWN_MISMATCH（在案披露）、3 项 HASH_RECORDED_ONLY（明确不标 VERIFIED）。
3. **前端能否追溯四份 pairs CSV？** 能——meta.sources 现含 4 份 pairs_*.csv（VERIFIED），证据表可见。
4. **冻结制品来源记录？** 完整 SHA 注册（前缀 85a568dc 断言通过），AOI 从其伴生 geojson 400 格网推得。
5. **缺失指标还会显示 0 吗？** 不会。null → N/A 文本，不渲染柱、不进坐标计算。
6. **MBE 正负位置正确？** 是。单一 scale，scale(0)=零轴；[-2..2] 几何测试 + 浏览器实测 A+1.39 向上。
7. **A/B/C 哪些年份真正可用？** 2023 描述性（训练年）、2024 选择年全三项、2025/2026 A/B 为已提交结果、C 为训练系数复算（1.0753 vs B 1.071，披露 recomputed_disclosed）。
8. **2024 失败案例保持？** 保持（46/93 天、Aug 1.22→1.71），复测通过。
9. **UTC/BJT 实际改变标签？** 是——08:00 BJT ↔ 00:00Z 实测截图。
10. **最后时间点保留？** 是。按索引分块 + 守恒测试（首/末/极值/点数）。
11. **极值与缺失状态正确？** 是——min-max 范围语义 + 空缺不连线 + 图注披露。
12. **新制品 Manifest 完整匹配？** 是——输出与前端副本 SHA 逐项复核（测试断言）。
13. **旧 Manifest 失配保留披露？** 是——KNOWN_MISMATCH 状态 + known_issues 双重可见。
14. **浏览器通过多少项？** 18/18（其中 15 项 Chromium 实测，详见 PHASE261_BROWSER_ACCEPTANCE 方式区分表）。
15. **三套测试结果？** Python 525/0（exit 0）；前端 tsc+build exit 0 + vitest 50/50（exit 0）；Worker 49/0。
16. **三份用户文件原样？** 是——STAC×2 两行 diff 与 neirong.md 未提交、未动（本轮提交前 git status 复核）。
17. **原比赛与部署不变？** 是——冻结制品 85a568dc、Worker f788529（仓 clean）、原仓 faeee83 clean、零部署零推送。
18. **可否进入 Phase 2.7？** 可以。展示层数字/坐标/证据链已可核查；2.7 建议项：离线演示版（本地瓦片，避免 OSM 依赖）、axe 无障碍审计、评委动线设计。

## 遗留说明

- axe 未跑（如实记录于验收表）；
- 3 个 HASH_RECORDED_ONLY 源无已提交基线可比（已披露，非静默）；
- 前端副本与 data_derived 副本为同字节双份，发布时需保持同步（release_manifest 有 dual SHA）。
