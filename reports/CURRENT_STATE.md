# HeatSafe 2030 — Current State Audit

**审计日期**: 2026-10-05  
**审计类型**: PHASE A — 只读状态恢复  
**审计范围**: 四个工作区 + reports 目录 + 最终 PPT/PDF/DOCX

---

## 0. 项目身份

| 字段 | 值 |
|------|-----|
| TEAM | 热韧智行 |
| PRODUCT | HeatSafe 2030 |
| COMPETITION | 2026 联合国数据马拉松中国赛 |
| PRIMARY_PUBLIC_URL | https://heatsafe-2030.pages.dev |
| BACKUP_PUBLIC_URL | https://heatsafe-2030.cyrus-ai-lab.workers.dev |
| PUBLIC_PROVIDER | NONE |
| PUBLIC_MODEL_API_CALL | NO |
| AGENT_MODE | DETERMINISTIC_GROUNDED_FALLBACK |
| MONTHLY_COST | USD 0 (Cloudflare Free quotas) |

---

## 1. 四个工作区状态

### 1.1 heatsafe-2030（主开发仓库）

- **路径**: `/home/liuchang/Projects/heatsafe-2030`
- **Git**: branch `main`, 无 remote
- **最新 commit**: `a366e97 fix: stabilize evidence ledger and provider failure trace`
- **工作树**: 56 个已修改文件 + ~100 个未跟踪文件（均为未提交状态）
- **性质**: 原始研发仓库，包含 Python/FastAPI 后端 + React 前端完整源码
- **关键内容**: `reports/` 目录（355 个文件），包含最终 PPT、PDF、DOCX、所有审计 JSON、截图
- **.env 状态**: `backend/.env` 存在（真实 secrets，未入 git），其余均为 `.env.example` 模板
- **README 状态**: 仍包含 "PRELIMINARY_HEURISTIC"、"optional GLM provider" 等描述，与当前公网实现一致但措辞偏研发口径

### 1.2 heatsafe-2030-cloudflare（Cloudflare Worker 部署）

- **路径**: `/home/liuchang/Projects/heatsafe-2030-cloudflare`
- **Git**: 非 git 仓库（发布快照）
- **性质**: 冻结的 Cloudflare Workers 运行时
- **Worker 源码**: 6 个 TypeScript 文件（index.ts, contracts.ts, tools.ts, agent.ts, actions.ts, validator.ts）
- **数据**: 冻结 JSON (916 KB) + GeoJSON (977 KB)，构建时 bundle 进 Worker
- **前端**: React 18 + Vite 6 + MapLibre GL JS 6.9.0，构建输出作为 Static Assets
- **测试**: 4 个集成测试（runtime, parity 37/37, differential, static-assets）
- **配置**: `wrangler.jsonc` 设置 `PUBLIC_PROVIDER=NONE`, `AGENT_MODE=DETERMINISTIC_GROUNDED_FALLBACK`
- **.env 状态**: 无任何 .env 文件

### 1.3 heatsafe-2030-deploy（部署发布仓库）

- **路径**: `/home/liuchang/Projects/heatsafe-2030-deploy`
- **Git**: branch `main`, 7 commits, clean tree
- **最新 commit**: `dc7667d Polish refusal wording for evidence consistency`
- **冻结 tag**: `competition-deploy-v3` @ `6d4b36a`
- **性质**: 正式部署快照，包含：
  - `cloudflare/` — 冻结的 TypeScript Worker 组件
  - `pages-frontdoor/` — Pages 前门（与独立目录内容一致）
  - `backend/` — Python/FastAPI 参考实现
  - `frontend/` — 原始 React 前端源码
  - `data/` — 冻结科学制品
  - `deployment/` — Docker 部署支持
- **文档**: README.md, CLOUDFLARE_DEPLOYMENT.md, DEPLOYMENT.md, ENVIRONMENT.md 齐全
- **.env 状态**: 仅 `deployment/.env.example` 模板，无真实 secrets

### 1.4 heatsafe-2030-pages-frontdoor（Pages 前门）

- **路径**: `/home/liuchang/Projects/heatsafe-2030-pages-frontdoor`
- **Git**: 非 git 仓库（与 heatsafe-2030-deploy/pages-frontdoor/ 内容一致）
- **性质**: 独立工作副本，用于本地开发和测试
- **核心文件**: `functions/[[path]].ts` — 6 行纯代理，转发至 HEATSAFE Service Binding
- **路由**: `public/_routes.json` — 仅 `/health` 和 `/api/*` 走 Function
- **字体优化**: `scripts/prepare-static.mjs` 移除 Google Fonts，替换为系统字体栈
- **测试**: 4 个 Node.js 测试（请求保真、SSE 透传、路由隔离、字体清洁）
- **.env 状态**: 无任何 .env 文件

---

## 2. 公网架构（已确认）

```
Browser
  -> Cloudflare Pages (heatsafe-2030.pages.dev)
       /, SPA routes, /assets/*  ->  Pages Static Assets (React SPA)
       /health, /api/*           ->  Pages Function (functions/[[path]].ts)
                                      ->  HEATSAFE Service Binding
                                            ->  TypeScript Worker (heatsafe-2030)
                                                  ->  bundled frozen JSON/GeoJSON
                                                  ->  8 deterministic tools
                                                  ->  evidence ledger
                                                  ->  validator
                                                  ->  SSE streaming
```

**关键事实**:
- 无数据库
- 无用户账户
- 无持久化用户数据
- 无 API Key 暴露
- 无外部模型服务调用
- 无付费 binding
- 无外部地图底图服务
- 中国大陆可访问（已移除 Google Fonts）

---

## 3. 科学制品状态（已冻结）

### 3.1 风险公式

```
R_i = 100 × [0.40 H_i + 0.25 E_i + 0.20 V_i + 0.15 (1 - A_i)]
```

- H: 0.7 × AOI LST empirical rank + 0.3 × ERA5-Land temporal severity
- E: robust normalization of log1p(population)
- V: 0.7 × elderly share + 0.3 × child share
- A: valid-land green fraction
- water_fraction >= 0.50 → NON_URBAN_WATER → risk = null

### 3.2 当前分析

| 指标 | 值 |
|------|-----|
| Grid | 20 × 20 = 400 |
| Analyzable land | 315 |
| Water excluded | 85 |
| Grid size | 250 m |
| Analysis area | 5 km × 5 km |
| Estimated population | ≈ 244,916 |

### 3.3 Top-1 格网

| 指标 | 值 |
|------|-----|
| Grid | R16-C13 |
| Risk | 90.2 |
| Population | ≈ 1,589 |
| Median LST | 51.2 °C |
| Green fraction | 22.6% |

### 3.4 SHA-256

| Artifact | Hash |
|----------|------|
| JSON | `85a568dc55c14288e9173d42815b4501369093ceda85ceb6edb47fa3e57632da` |
| GeoJSON | `7afb32b7a666cf7020576309c245822e3723085f7b36a83a9433146296ccb8ec` |

### 3.5 风险边界声明（必须保留）

> HeatSafe 2030 的风险结果用于当前分析区域内的相对优先级排序，不表示城市级绝对风险、个体健康概率、死亡概率或因果效应。

---

## 4. 最终文档状态

### 4.1 PPT

- **文件**: `reports/HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_FINAL.pptx`
- **大小**: 851 KB
- **日期**: 2026-09-13 23:02
- **页数**: 20 页
- **结构**: 01 研究背景 → 02 解决方案 → 03 智能体应用 → 04 成果展示 → 05 实践价值
- **渲染图**: `reports/championship_final_render/幻灯片1.PNG` ~ `幻灯片20.PNG`

### 4.2 PDF

- **文件**: `reports/HeatSafe2030_UN_Data_Marathon_CN_CHAMPIONSHIP_FINAL.pdf`
- **大小**: 3.1 MB
- **日期**: 2026-09-13 23:03

### 4.3 03 智能体访问说明

- **文件**: `reports/03_HeatSafe2030_智能体访问说明_正式提交版.docx`
- **大小**: 50 KB
- **日期**: 2026-10-05 18:27
- **内容**: 10 节，涵盖产品定位、快速体验、数据来源、地图说明、Agent 能力、运行环境、源码交付、验证状态、展示流程
- **状态**: 已较为成熟，但需按 PHASE D 进一步正式化

### 4.4 旧提交包

- **文件**: `reports/PLACEHOLDER_ID-热韧智行-HeatSafe2030.zip`
- **大小**: 8.7 MB
- **日期**: 2026-09-13 23:35
- **状态**: 使用旧命名规则，需替换为 `热韧智行-HeatSafe2030.zip`

---

## 5. 测试与验证状态

### 5.1 工程测试（来自各仓库报告）

| 类别 | 数字 | 来源 |
|------|------|------|
| Backend tests (主仓库最终) | 425 passed | M5D.1 report |
| Frontend tests (主仓库最终) | 32 passed (→ 后增至 29 在 M5D.1) | M6 submission audit |
| Offline Agent eval | 50/50 PASS | M5B qualification |
| Python-TS parity | 37/37 exact | Cloudflare tests |
| Agent exact match | 19/19 | RELEASE_MANIFEST |
| Unseen holdout | 12/18 | M5B.6 |
| Invalid Evidence | 0 | M5D.1 |
| Unsupported numeric | 0 | M5D.1 |

### 5.2 公网验证

| 检查项 | 状态 |
|--------|------|
| 公网 URL 可访问 | PASS |
| 400 grids 正确加载 | PASS |
| 中英双语 UI | PASS |
| AI Agent SSE 流式 | PASS |
| 无 Key 暴露 | PASS |
| 无数据库依赖 | PASS |
| 中国大陆可访问 | PASS |
| USD 0 月费 | PASS |

---

## 6. 已知问题与不一致

### 6.1 PPT 与公网实现不一致

| 位置 | 问题 | 严重性 |
|------|------|--------|
| P9 | 显示 "GLM AGENT" 作为架构核心组件 | HIGH — 公网 PUBLIC_PROVIDER=NONE |
| P9 | 显示 "LLM 负责理解与规划" 或类似表述 | HIGH — 实际为确定性意图路由 |
| P8 | 显示内部元数据 "PRELIMINARY_HEURISTIC" | MEDIUM — 需转为观众友好表述 |
| P8 | 显示 "RELATIVE_WITHIN_DEMO_AOI" | MEDIUM — "DEMO" 不应出现在正式材料 |
| P16 | 工程测试数字 425/425 + 32/32 需确认是否仍准确 | LOW — 数字本身来自 M5D.1 报告 |
| P15 | 截图可能与当前公网版本不完全一致 | MEDIUM — 需核验 |

### 6.2 术语问题

| 问题 | 位置 | 处理建议 |
|------|------|----------|
| "DEMO" 出现在内部标签中 | P8, 可能 P16 | 替换为 "当前分析区域" |
| "PRELIMINARY_HEURISTIC" | P8 | 保留科学谨慎性但用观众友好语言 |
| "v1" 在数据文件名中 | 数据层 | 技术内部可保留，PPT/视频不展示 |
| "fallback" | 可能出现在技术描述中 | 正式材料中避免 |

### 6.3 数据源合规

| 数据源 | PPT 中是否出现 | 是否有官方 URL | 需补全 |
|--------|---------------|---------------|--------|
| WorldPop | YES | 需检查 | 确保可点击官方链接 |
| Landsat 9 | YES | 需检查 | USGS EarthExplorer |
| Sentinel-2 | YES | 需检查 | Copernicus Browser |
| ERA5-Land | YES | 需检查 | CDS/ECMWF |
| WHO | 需检查 | 需检查 | 行动建议参考资料 |
| UN-Habitat | 需检查 | 需检查 | 行动建议参考资料 |

### 6.4 地图合规

- PPT 中未发现使用标准行政区划底图
- HeatSafe 自生成的风险格网、H/E/V/A 专题图属于 "项目专题分析结果"
- 需确认 PPT 和视频中不将自生成格网误标为 "标准地图"
- 如不涉及标准底图，则记录 "不涉及标准底图引用"

### 6.5 匿名性

- PPT 封面和尾页显示 "热韧智行" — 允许
- 未发现成员姓名、学校、机构、GitHub 个人账户
- 需核验截图中的浏览器环境是否干净

---

## 7. 提交材料清单（当前 vs 目标）

| 材料 | 当前状态 | 目标状态 |
|------|----------|----------|
| 01 参赛 PPT | 存在，需润色 | 最终冻结版 |
| 02 讲解视频 | 不存在 | 8-10 分钟 MP4 |
| 03 智能体访问说明 | DOCX 存在 | DOCX + PDF |
| 04 源代码与环境 | 旧 ZIP 存在 | Clean snapshot + docs |
| 05 公开数据与地图合规说明 | 不存在 | DOCX + PDF |
| 06 参赛承诺书 | 不存在 | PLACEHOLDER → 真实签名 PDF |
| README 提交材料说明 | 不存在 | PDF |
| final_submission/ 目录 | 不存在 | 完整组织 |
| 最终 ZIP | 旧命名 | 热韧智行-HeatSafe2030.zip |

---

## 8. 截止时间

- **提交截止**: 2026-10-10 18:00
- **提交邮箱**: rcisg@zhejianglab.com
- **剩余时间**: ~5 天

---

## 9. CURRENT ACCEPTED STATE 确认

以下状态已被审计确认：

- [x] TEAM = 热韧智行
- [x] PRODUCT = HeatSafe 2030
- [x] PRIMARY_PUBLIC_URL = https://heatsafe-2030.pages.dev
- [x] PUBLIC_PROVIDER = NONE
- [x] PUBLIC_MODEL_API_CALL = NO
- [x] 公网 Agent = Evidence-grounded deterministic runtime
- [x] 无数据库、无用户账户、无持久化、无 API Key、无外部模型、无付费 binding
- [x] Fixed monthly cost = USD 0
- [x] 科学公式冻结
- [x] SHA-256 哈希冻结
- [x] glm-5.3-flash 仅可描述为 optional / disabled research provider
- [x] 数据快照日期 2026-07-31

---

*审计完成。下一步：PHASE B — PPT 逐页审计。*
