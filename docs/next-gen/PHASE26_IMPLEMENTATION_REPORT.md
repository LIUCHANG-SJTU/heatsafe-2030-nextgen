# PHASE 2.6 — Implementation Report（二十问）

日期：2026-11-09。全部结论来自本机真实运行记录。

1. **Research 页面是否真实开发完成？** 是。`#/research/validation`，组件 `src/research/`（types/api/charts/StationMap/ResearchValidation，约 1100 行），i18n 60+ 键，样式并入 globals.css。

2. **是否有实际可操作的四年校准对照？** 是。年份按钮（aria-pressed）+ 指标下拉（MAE/RMSE/MBE/r）；浏览器实测 2025 全夏 A 1.66 / B 1.07、六天窗 1.52/0.91、非暴露 1.67/1.08，全部来自契约 JSON。

3. **2024 年 8 月负迁移是否同等可见？** 是。独立 tab 一级展示：过校正 0.764°C、46/93 天变差、Aug 1.22→1.71 柱图、四年偏差分布。截图 research_failure_2024.png。

4. **昼夜分组是否全部北京时间？** 是。数据层只有 phase251 修订值；页面显示 UTC 误分组警告与错标数（1467/2203、1472/2207）；浏览器实测 2025 昼 1.66/夜 1.66、2026 昼 1.80/夜 1.50。

5. **是否展示站点与 ERA5 实际格点？** 是。GHCNh/ERA5 双 marker + 虚线连线 + AOI 矩形（400 格网角点从冻结 geojson 推得：30.2335–30.2787N / 120.1190–120.1710E）。

6. **是否标明空间适用范围？** 是。三条 SITE_SPECIFIC / NOT_TRANSFERRED / SPATIAL_SCALE_MISMATCH 列表 + 距离 4.38 km。

7. **2026 QC 缺失是否清楚？** 是。QC-UNLABELLED 橙红徽章；"证据与QC" tab 显式披露；数值有效率与 QC 通过率分离表述。

8. **是否存在无法追溯的数据指标？** 无。页面→契约字段→meta.sources（11 SHA）→phase25/251 结果文件，全链闭合。

9. **research_dashboard_v1 Manifest 是否完整匹配？** 是。release_manifest 记录 outputs+frontend 副本 SHA；双副本逐字节一致（ad7859cf…）；构建时源哈希全验。

10. **旧 Manifest 失配如何披露？** meta.known_issues 三条之一，页面"已知问题披露"首块，标注 disclosed_not_silent，指向 manifest_integrity_audit.json。未宣称旧数据集"全部通过"。

11. **图表数值能否与 Phase 2.5.1 独立核对？** 能。每个数字与 phase251 JSON 逐位一致（浏览器取数 vs 结果文件，如 46/93、1.22→1.71、1467/2203）。

12. **前端是否完成类型检查和构建？** 是。`npm run build` = tsc --noEmit + vite build，**exit 0**。

13. **浏览器交互和截图是否真实执行？** 是。Playwright MCP 驱动 Chromium：快照/点击/取值/截图；五张截图存 `docs/next-gen/PHASE26_browser_validation/`。执行中修了一个真实 bug（离线瓦片下 maplibre load 不触发 → style.load 改造）。

14. **无障碍与移动端？** 移动端 390×812 无横向溢出（实测）。无障碍：语义化 role/tab/aria-pressed/aria-current/aria-label 已实现，axe 自动审计未跑（如实声明）。

15. **是否影响九项 Agent 工具？** 否。未改 backend app/tools；Python 全量 517 passed/exit 0；Worker npm test 9/9。

16. **是否改动原比赛科学制品？** 否。冻结制品 85a568dc 未变；AOI 只读推导。

17. **是否改动生产网站？** 否。cloudflare 仓 f788529 干净，零部署零推送。

18. **STAC 流水线是否保持预期行为？** 是。守卫只包 `_write_contract` 调用点；守卫后全量 pytest 517 passed；全量测试后两份 STAC 文档无新增 diff（仍是用户遗留的两行，未动）；需要时 `HEATSAFE_WRITE_STAC_CONTRACT=1` 恢复写出。

19. **哪些结论可正式展示？** ①同站四年配对数据集（99.6–100% 覆盖）；②2023 训练常数校准在 2025/2026 完整夏季 MAE −35.4%/−35.7%（1/3/7 日块 CI 不含 0）；③显式格点 30.2N/120.4E（4.38 km）逐位一致；④谐波模型无增益；⑤2024 失败年/失败月；⑥北京时区昼夜修订；⑦QC 分级（2026 UNLABELLED）。全部带"回顾性、站点专项"限定。

20. **哪些限制必须始终呈现？** 回顾性非盲测；站点专项不可外推城区/H-E-V-A；偏差跨年漂移（+0.48~+1.39）；2024-08 负迁移；2026 QC 全空；区间不保证未来年份；本机演示环境的地图底图无瓦片（评委联网环境正常）。

## 测试与提交

- Python：`pytest -o addopts= -q` → **517 passed, 3 warnings, exit 0**
- 前端：tsc + vite build **exit 0**；vitest **42 passed / 11 files, exit 0**（新增 10 项研究测试）
- Worker：**9 passed / 0 failed, exit 0**（仓未改）
- Worker 与前端仓提交号见 git log（本轮提交在 nextgen 开发分支）
