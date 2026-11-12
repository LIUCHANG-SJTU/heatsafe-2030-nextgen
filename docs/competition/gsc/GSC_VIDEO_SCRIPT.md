# HeatSafe 2030 — GSC 2-Minute Video Script

**总时长**：2:00（口播 264 词 ≈ 1:51 @143 wpm + 段间停顿）
**画面全部来自真实产品**（离线包/开发版实拍，不用 mockup）
**字幕**：英文硬字幕；关键数字出现时同步高亮
**录音要求**：清晰人声，无背景音乐盖过解说

---

## Shot List（逐段）

### [0:00–0:12] Hook — the operational question
**画面**：`v5_dashboard_1920.png` 实拍首页，快速推近热风险地图
**口播**：
> "Cities ask three questions every summer: where is heat risk highest,
> why — and what do we do first? Most tools can't answer all three
> transparently. We built one that can."

### [0:12–0:32] The solution — four-dimensional, grid-level
**画面**：地图实拍——图层切换（热风险→人口暴露→脆弱性→适应能力），点击 R16-C13 格网
**口播**：
> "This is HeatSafe 2030. Landsat 9, Sentinel-2, WorldPop and ERA5-Land,
> combined into a transparent four-dimensional framework: heat hazard,
> exposure, vulnerability, adaptive capacity. In our Hangzhou demo area,
> four hundred grid cells at two hundred fifty meters. Every score opens
> layer by layer, down to its source data."

### [0:32–0:52] Evidence-constrained agent — the differentiator
**画面**：点击"查看优先行动"→ 行动建议卡滚动；然后切 Evidence 面板展开证据引用
**口播**：
> "Action recommendations come from a constrained agent with nine
> read-only tools. Every item carries evidence citations and a scope
> statement. And the key design choice: when evidence is missing, the
> system refuses to answer — instead of inventing a confident number."

### [0:52–1:20] Four-year validation — success AND failure, same level
**画面**：切 Research 页 KPI 首屏（−35%/−36% 卡）；滑到"校准失败案例"tab——2024 年 8 月柱图（1.22→1.71 高亮）；然后时间序列缺测带一闪
**口播**：
> "We validated the data layer against reality: four summers of hourly
> station observations, paired with ERA5-Land — eight thousand eight
> hundred thirteen matched hours. A calibration trained on twenty
> twenty-three alone cut error by thirty-five point four percent in
> twenty twenty-five, and thirty-five point seven in twenty twenty-six.
> Twenty twenty-four? Almost no improvement — August got worse. We show
> that failure at the same level as our successes."

### [1:20–1:38] Honest boundaries — on the page itself
**画面**：Evidence 页"可靠性摘要"双栏实拍（绿：成立的结论；琥珀：限制）；滚到已知问题披露
**口播**：
> "These results apply to one station and its grid point — not the whole
> city. The evaluation is retrospective. All of this is disclosed on the
> page itself — not in a footnote."

### [1:38–1:50] Offline, auditable, reproducible
**画面**：断网演示实拍（离线包运行流畅）；SHA 表快速滚过
**口播**:
> "The whole platform runs offline — judges and city staff can operate
> every feature without internet. Every claim in this video maps to a
> hashed source file, verified against immutable baselines."

### [1:50–2:00] Impact + SDG close
**画面**：回到首页 hero；SDG 11/13 徽标浮现；结束帧 HeatSafe 2030 + 团队信息
**口播**：
> "HeatSafe 2030: evidence-grounded urban heat resilience. For SDG eleven
> and thirteen. Thank you."

---

## 录制与提交 Checklist

- [ ] 注册 GSC，选择 Adaptation & Resilience → Heat Resilience（11/22 前）
- [ ] 按 GSC 模板要求核对方案字段（GSC_PROPOSAL.md 已备，可裁剪）
- [ ] 录屏素材：`npm run dev`（或离线包 http.server）实拍全部来自真实数据
- [ ] 录音：英文口播逐段录制（本脚本 285 词 @143wpm ≈ 2:00）
- [ ] 字幕：英文硬字幕嵌入
- [ ] 数字核对（防口径漂移）：35.4%/35.7%、8,813 h、400/315/85、250 m、4.38 km、+0.005 °C、0.49 °C——与 CLAIM_EVIDENCE_MATRIX.md 一致
- [ ] 禁止出现："citywide performance"、"35% risk reduction"（只有 MAE 误差降低）、"real-time"、"health outcomes"
- [ ] 提交前最后检查：视频 ≤2 分钟、文件格式符合 GSC 要求

## 口径纪律（与 CLAIM_EVIDENCE_MATRIX 对应）

- "reduced MAE by 35.4%/35.7%" 只修饰 **station-level air-temperature estimation error**；
- "failure at the same level" 有 e2e/截图证据（offline_failure2024 类画面）；
- "runs offline" 有离线 E2E 19 PASS 证据；
- 不出现：citywide、health、real-time、third-party benchmark。
