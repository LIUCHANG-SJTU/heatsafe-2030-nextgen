# 热韧智行 — HeatSafe 2030 提交材料说明

**赛事**: 2026 联合国数据马拉松中国赛  
**团队**: 热韧智行  
**产品**: HeatSafe 2030 — 城市高温韧性诊断与行动决策平台  
**公网入口**: https://heatsafe-2030.pages.dev  
**数据快照日期**: 2026-07-31

---

## 文件夹结构

```
热韧智行-HeatSafe2030/
├── 01_HeatSafe2030_参赛PPT.pptx      # 20 页参赛 PPT（最终版）
├── 01_HeatSafe2030_参赛PPT.pdf        # PPT 导出的 PDF（修改页需重新导出）
├── 02_HeatSafe2030_讲解视频_待录制.txt # 视频占位（PPT 冻结后录制 8-10 分钟）
├── 03_HeatSafe2030_智能体访问说明.docx # 智能体访问与数据来源说明
├── 04_HeatSafe2030_源代码与环境/       # 源代码与环境文档
│   ├── Source_Code/                   # 源码快照（已清理 .env/node_modules/.git）
│   ├── README.md
│   ├── ENVIRONMENT.md
│   ├── DEPLOYMENT.md
│   └── CLOUDFLARE_DEPLOYMENT.md
├── 05_HeatSafe2030_公开数据与地图合规说明.md # 数据来源与地图合规
├── 06_参赛承诺书_待签名.txt            # 等待团队成员手写签名
├── _CURRENT_STATE_审计.md              # 项目状态审计（参考）
├── _PPT_AUDIT_审计.md                  # PPT 逐页审计（参考）
├── _PPT_CHANGELOG_变更.md              # PPT 修改记录（参考）
└── _PPT_MONTAGE_总览.jpg               # 20 页 PPT 缩略图总览
```

---

## 各材料说明

### 01 参赛 PPT

20 页，五部分结构：
- 01 研究背景（P3–P4）
- 02 解决方案（P5–P8）
- 03 智能体应用（P9–P11）
- 04 成果展示（P12–P16）
- 05 实践价值（P17–P20）

**注意**: PDF 由旧版 PNG 渲染生成，修改页（P5, P6, P8, P9, P10, P13, P15, P16）需用 PowerPoint 从 PPTX 重新导出。

### 02 讲解视频

**状态**: 待录制  
**目标时长**: 8:30–9:30（不超过 10 分钟）  
**录制条件**: PPT 正式冻结后开始

### 03 智能体访问说明

面向评审的产品访问指南，包含：
- 产品简介与公网入口
- 快速体验流程
- 数据来源与官方链接
- Agent 能力与边界
- 运行环境说明
- 验证状态

### 04 源代码与环境

源码快照已从 `heatsafe-2030-deploy` 整理至 `Source_Code/`，已清理 .env、node_modules、.git。包含：
- `backend/` — FastAPI 后端
- `frontend/` — 前端应用
- `cloudflare/` — Cloudflare Worker（Pages 函数）
- `pages-frontdoor/` — Pages 前端入口
- `data/` — 科学数据制品
- `deployment/` — 部署清单与校验

### 05 公开数据与地图合规说明

包含：
- 6 个数据源的完整信息（机构、用途、获取方式、官方链接）
- 地图与地理信息合规声明
- 科学制品 SHA-256 完整性校验
- 风险边界声明

### 06 参赛承诺书

**状态**: 待全部团队成员手写签名后替换为 PDF 扫描件。

---

## 产品关键信息

| 项目 | 值 |
|------|-----|
| 公网 URL | https://heatsafe-2030.pages.dev |
| 备份 URL | https://heatsafe-2030.cyrus-ai-lab.workers.dev |
| 分析区域 | 杭州 5 km × 5 km |
| 格网规格 | 20 × 20 = 400 格 / 250 m |
| 有效陆地 | 315 格 |
| 水域排除 | 85 格 |
| 估计人口 | ≈ 244,916 |
| Top-1 风险 | 格网 R16-C13 / Risk 90.2 |
| Agent 模式 | 确定性证据约束（PUBLIC_PROVIDER=NONE） |
| 月运行成本 | USD 0（Cloudflare Free） |
| 无需 | 数据库 / 用户账户 / API Key / 外部模型 |

---

## 提交前检查清单

- [ ] PPT 用 PowerPoint 重新导出 PDF（修改页）
- [ ] 03 智能体访问说明导出 PDF
- [ ] 05 合规说明导出 PDF
- [x] 04 源代码快照整理完成
- [ ] 06 参赛承诺书签名扫描件
- [ ] 02 讲解视频录制完成（≤ 10 分钟）
- [ ] 匿名性检查（无姓名/学校/机构/GitHub 账户）
- [ ] 最终 ZIP 命名：`热韧智行-HeatSafe2030.zip`
