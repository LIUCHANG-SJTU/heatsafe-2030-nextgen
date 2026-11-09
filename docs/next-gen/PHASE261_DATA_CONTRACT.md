# PHASE 2.6.1 — Data Contract（Task H/I）

## 运行时校验强化（validateDashboard v2）

新增字段级检查：年份齐全且角色合法（training/selection/test 三态，2023 必须为
training）、QC 等级白名单、时间戳严格递增、sample_count === timeseries.length、
温度有限且在 [-30, 55]°C、SHA 格式 64-hex、每个来源必有 verification_status、
**证据链必须含 4 份 pairs CSV**、known_issues 非空、AOI 坐标合法（south<north、
west<east、经纬度范围）、版本必须为 research_dashboard_v1.1。
任何一项失败 → 错误屏，不渲染数字。
声明：schema 校验不等于数据真实性独立验证——真实性由生成器的基线比较承担。

## research_dashboard_v1.1 制品（Task I）

- 目录 `data_derived/research_dashboard_v1_1/`（旧 v1 保留于 research_dashboard_v1/，修订追踪）；
- 前端 `frontend/public/research/research_dashboard_v1_1.json`（api.ts 已切换并校验版本号）；
- 元数据：schema_version=2、data_version（seasonal_v1+phase25+phase251）、code_commit；
- release_manifest：19 源状态计数（15 VERIFIED / 1 KNOWN_MISMATCH / 3 HASH_RECORDED_ONLY）、
  输出 SHA、前端副本 SHA（逐字节一致已测）、display_limits；
- 旧 `all_source_hashes_verified: true` 过强声明**不再出现**（置 None 并由计数替代）。

生成器测试 8 项（backend/tests/test_phase261_dashboard.py）：真实运行生成器 +
来源状态 + pairs 链 + 磁盘哈希复核 + manifest 自洽 + C 复算 + 训练年角色 +
时序递增 + 篡改拒绝。
