# PHASE 2.7 — Final Acceptance（二十五问）

1. **2.6.1 提交完整？** 是，HEAD 链 97eb5bd 完整，本轮在其上新增提交。
2. **基准固定不可变 git 对象？** 是——git show fe18dcb/a932993 读取，篡改磁盘 manifest 测试通过。
3. **冻结制品完整 SHA？** 是，64 位全比较（85a568dc55c14288e917…）。
4. **同名哈希冲突？** 消除——预期键为全路径，测试断言。
5. **长缺测显示为空档？** 是——timeBins + 缺测带，Chromium 实测 3 处 gap band。
6. **首尾时间准确保留？** 是——bin 边界=真实首/末时刻，守恒断言升级。
7. **模型 C 测试实质化？** 是——`or True` 已删；测试独立重算 2023 系数（逐位一致）、
   2025/2026 指标复算比对、B 保持 chosen、训练隔离断言。
8. **主 Dashboard 离线？** 是——KPI/地图/详情/图层全部 Chromium 实测。
9. **主地图离线交互？** 是——本就无外部瓦片，格网渲染/选择/切换通过。
10. **Research 离线？** 是——v1.1 契约 + 全部 tab 实测。
11. **离线 Agent 能力？** 仅限离线数据上的只读展示；对话不可用且不提供伪造。
    行动建议仅 top-5 热点（真实抓取），其余诚实提示不可用。
12. **Demo Tour？** 完成——10 步、双语、Chromium 实测。
13. **Evidence Explorer？** 完成——3 案例逐级链 + 不可离线查看的明示。
14. **中英双语真实验收？** 是——EN banner 实测 + zh 恢复。
15. **390px？** 无横向溢出（实测）。
16. **axe？** 未运行（如实记录）；基础检查已做。
17. **正式产物覆盖？** 是——vite preview 伺服 dist/（生产构建），非 dev server。
18. **未解释 Console 错误？** 仅 favicon 404（无害，已披露）。
19. **交付包可复现？** deliverables/phase27/：offline_site + assets_manifest.sha256
    + RUN.md（需静态服务器，如实写明）+ e2e_run.log。
20. **历史研究数据保留？** 是——seasonal_v1/phase25/phase251/phase241 零改动。
21. **三份用户文件？** STAC×2 diff 指纹 953e8a2080704c65 前后一致；neirong.md 原样未跟踪。
22. **原比赛/Worker/部署？** 不变——f788529 clean、faeee83 clean、85a568dc 未动、零部署零推送。
23. **可正式展示的科学结论？** 四年配对数据集、跨年 −35%（CI 不含 0）、谐波无增益、
    2024 失败年月、北京时区修订、QC 分级——全部带回顾性/站点专项限定。
24. **仍属 Research Only？** 校准器（不接 H/E/V/A）、职业窗口（无健康结论）、
    空间迁移（UNVERIFIED）。
25. **可交用户终审？** 是——交付包 + 全部验收证据就绪。

## 回归总账（真实退出码）

Python 527 passed (exit 0)｜tsc 0｜vitest 51/51 (exit 0)｜在线构建 0｜离线构建 0｜
Worker 49/0（仓 clean）｜离线 E2E 19 PASS/0 FAIL/2 PARTIAL。
