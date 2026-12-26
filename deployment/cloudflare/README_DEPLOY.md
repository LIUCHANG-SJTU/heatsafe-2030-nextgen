# HeatSafe 2030 · Cloudflare 部署与密钥配置指南

本仓库提供 **单一 Worker 原子化部署** 方案（位于 `deployment/cloudflare-worker/`），同时托管：
- 静态前端资源（`frontend/dist`）
- 空间分析、政策模拟与开放政府数据 API（`/api/*`）
- 内置双协议 LLM 循证智能体（`agentGuard.js` + 数值一致性校验闸门）

> 本目录与 Git 仓库**不包含任何明文密钥**。

## 1. 切换到目标 Cloudflare 账号（`384442803@qq.com`）

```bash
cd deployment/cloudflare-worker
npm install
npx wrangler logout
npx wrangler login
npx wrangler whoami   # 确认邮箱为 384442803@qq.com
```

## 2. 构建前端与同步守卫脚本

```bash
cd ../../frontend
npm test
npm run build

cd ../deployment/cloudflare-worker
npm run sync:guard
npm run typecheck
npm run dry-run
```

## 3. 配置服务端加密密钥（Encrypted Secrets）

```bash
npx wrangler secret put HEATSAFE_LLM_API_KEY
# 粘贴 Bohrium 网关密钥（建议比赛结束后在后台轮换）

npx wrangler secret put HEATSAFE_LLM_BASE_URL
# 输入: https://open.bohrium.com/openapi/model-gateway

npx wrangler secret put HEATSAFE_LLM_MODEL
# 输入: glm-5.3-flash

npx wrangler secret put HEATSAFE_LLM_PROTOCOL
# 输入: anthropic
```

## 4. 一键部署

```bash
npm run deploy
```

## 5. 部署后核验清单

```bash
curl https://<你的域名>/health
curl https://<你的域名>/api/capabilities
curl https://<你的域名>/api/agent/status
curl -X POST https://<你的域名>/api/simulate \
  -H "Content-Type: application/json" \
  -d '{"hazard":28,"exposure":18,"vulnerability":36,"adaptive":18,"elderly":80,"children":15,"working":5}'
```
