# PHASE 2.6 — Scientific Boundaries

## 数据域隔离（工程实现）

- 研究工作台经 `#/research/validation` 哈希路由进入，组件树独立（`ResearchValidation`），不读取 `demoApi`、不触碰 315 格网、不进入 Agent 上下文；
- 校准结果（+1.25°C 偏差等）只存在于研究制品 `research_dashboard_v1.json`，前端不把它传给任何正式查询路径；
- 确定性 Agent 与九项只读工具继续消费冻结科学制品（85a568dc…），本轮**零改动**。

## 横幅与措辞边界

常驻横幅四条：RESEARCH ONLY / Historical Analysis / Not Real-Time / Site-Specific Validation。
副标题写明"回顾性时间分离验证，非前瞻盲测"。
页面任何位置不出现"实时预测""全城热风险""官方预报"类措辞。

## 空间边界（地图 + 文字双呈现）

三条 limitation_flags 在空间来源 tab 以列表展示：

1. SITE_SPECIFIC——仅适用于萧山机场站与其 4.38 km 格点；
2. NOT_TRANSFERRED——城区/315 格网迁移 UNVERIFIED（GHCNh 无业务城市站）；
3. SPATIAL_SCALE_MISMATCH——点站 vs ~9 km 再分析格元。

不得把机场校准参数应用到 H/E/V/A 评分——工程上研究数据与评分管道无任何共享代码路径。

## 结论表述边界（页面内嵌）

- 2025/2026 全夏 −35% 必须与 2024 失败页并列展示（独立 tab，不是脚注）；
- 昼夜数字只用北京时间修订值，旧 UTC 数字标"已作废"；
- 不确定性区间标注"条件于已观测年份，不保证未来"；
- 作业时段窗口标注"研究情景：无个体暴露、无 WBGT、无健康结局、不输出中暑概率/风险排名/政策因果"；
- 0.1°C "实用意义阈值"明确标注为**事后敏感性说明**，不是事前标准。

## STAC 行为确认（Task I）

`HEATSAFE_WRITE_STAC_CONTRACT` 守卫只包住 `_write_contract` 的调用点，`search()` 返回值、缓存、裁剪等数据流水线行为不变：

- 全量 pytest **517 passed / exit 0**（与守卫引入前一致，live 冒烟仍按标记排除）；
- 守卫引入后跑全量测试，两份 STAC_CONTRACT.md **没有新增 diff**（工作区仍是用户上一轮遗留的两行时间戳，未动）；
- 需要刷新契约时显式 `HEATSAFE_WRITE_STAC_CONTRACT=1` 执行流水线即可恢复正常写出路径。

## 保护清单核验

冻结制品 85a568dc 未变；Worker f788529 干净（npm test 9/9）；原比赛仓/deploy 仓干净；未推送、未部署；`neirong.md` 与两份 STAC diff 保持未提交原状。
