# PHASE 2.6.1 — Browser Acceptance（Task J）

方法区分：**[C]=Chromium 实测（Playwright）**、**[V]=Vitest**、**[R]=代码审查**、**[—]=未验证**。

| # | 项目 | 结果 | 方式 |
|---|---|---|---|
| 1 | A/B/C 可用性 | ✅ 图例 A/B/C；2025 全夏 C=1.0753，六天窗 C=N/A | [C] evaluate + [V] |
| 2 | 2023 训练年 | ✅ "训练年"徽章 + 描述性样本内指标 | [C] |
| 3 | 2024 失败案例 | ✅ Aug 1.22→1.71、46/93 | [C]（v1 已验，v1.1 复测）[V] |
| 4 | 2025/2026 完整夏季 MAE | ✅ 1.66/1.07、1.65/1.06 | [C] |
| 5 | MBE 正负柱图 | ✅ A+1.39 正向、几何测试 [-2..2] | [C]+[V] v11_mbe_signed_bars.png |
| 6 | 缺失指标不显零 | ✅ N/A 文本、无假零柱 | [C]+[V] |
| 7 | UTC/BJT 真实切换 | ✅ 08:00 BJT ↔ 00:00Z 轴标签实测变化 | [C]+[V] v11_timeseries_utc.png |
| 8 | 首尾点保留 | ✅ 图注 2203 raw points；守恒测试 | [V]+[C] |
| 9 | 长缺测不连线 | ✅ 缺测 bin n=0，图注披露范围语义 | [V] |
| 10 | 2026 QC-UNLABELLED | ✅ 徽章 + "7/27–8/1 曾用于研发"角标 | [C] |
| 11 | sources 含 4 pairs | ✅ 证据表 4 行 pairs_*.csv | [C]+[V] |
| 12 | 源 SHA 冲突拒绝发布 | ✅ 篡改源 → SystemExit | [V]（Python） |
| 13 | 旧 Manifest 失配披露 | ✅ KNOWN_MISMATCH + known_issues | [C]+[V] |
| 14 | 390px 无横向溢出 | ✅ 实测 scrollWidth=clientWidth=390（首测误报为 SVG 内部坐标） | [C] |
| 15 | 中英切换 | ✅ EN banner/标题实测；zh 恢复 | [C] |
| 16 | 键盘焦点可见 | ✅ BUTTON 聚焦 + 可见 outline（基础检查） | [C] |
| 17 | 底图不可用覆盖层正常 | ✅ 离线环境 AOI/marker/图例正常（style.load 方案） | [C]（v1 修复，v1.1 复用） |
| 18 | 主 Dashboard 回归 | ✅ 组件未改；App.i18n vitest 通过；无 API 时错误屏与基线一致 | [V]+[C] |

无障碍：仅完成基础检查（语义化元素/焦点可见性）。**未运行 axe 或等效自动审计**，
不宣称符合完整 WCAG 标准。

回归：Python **525 passed / exit 0**（+8 生成器测试）；tsc+vite **exit 0**；
vitest **50 passed（12 文件）/ exit 0**；Worker **49 passed / 0 fail**。
