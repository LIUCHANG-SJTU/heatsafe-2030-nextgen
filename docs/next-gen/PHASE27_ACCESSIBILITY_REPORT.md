# PHASE 2.7 — Accessibility Report

**axe-core 未运行**——环境无 axe npm 包，按指令不自动下载，如实记录为未执行。

已完成的可访问性基础（Chromium 实测 + 代码审查）：
- 语义化元素（nav/tab/figure/details/table/role=note/dialog/aria-label/aria-pressed/aria-current/aria-live）；
- 键盘：Tab 首焦点落 BUTTON 且可见 outline（e2e id=18）；全部交互为原生 button/a/input；
- 色彩：QC 三态用绿/琥珀/橙红点+文字双编码（非仅颜色）；MBE 正负以零轴+数值标注区分；
- 390px 无横向溢出（e2e id=17）；中英文全量切换（e2e id=16）。

未宣称符合任何 WCAG 级别。建议 Phase 2.8 引入 axe-core npm 依赖后做自动化扫描+人工复核。
