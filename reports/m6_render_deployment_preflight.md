# M6.5 Render Deployment Preflight

Audit date: 2026-09-13

## Decision

Render is the selected public compute target. Cloudflare Containers is not used;
Cloudflare may be added later only for DNS, HTTPS and edge rate limiting.

## Preflight Results

| Gate | Result | Evidence |
|---|---|---|
| `RENDER_DEPLOYMENT_PREPARED` | PASS | Root Dockerfile, production entrypoint and Render runbook are present |
| `ROOT_DOCKERFILE_READY` | READY_WITH_HOST_BUILD_PENDING | Multi-stage React/Vite + FastAPI image; Docker is unavailable locally |
| `PORT_CONTRACT` | PASS | `deployment/start.sh` uses `0.0.0.0` and `${PORT:-8010}`; Render injection takes precedence |
| `HEALTH_CHECK_PATH` | `/health` | Existing FastAPI endpoint returns 200 without a provider |
| `DATABASE_REQUIRED` | NO | Read-only frozen artifacts, no accounts, writes or required sessions |
| `SSE_READY` | PASS | `/api/v1/agent/stream` and `X-Accel-Buffering: no` verified locally |
| `PROVIDER_OPTIONAL` | PASS | Empty provider variables start successfully |
| `DETERMINISTIC_FALLBACK_READY` | PASS | Chinese/English, actions, comparison and refusal cases pass without a key |
| `GITHUB_READY_FOR_DEPLOYMENT` | PARTIAL | No remote is configured and the worktree is intentionally dirty; commit/tag remains a human gate |
| `PUBLIC_DEPLOYMENT_EXECUTED` | NO | This phase does not deploy or push |
| `PUBLIC_URL` | `null` | Render service has not been created |

## Local HTTP Verification

The real Uvicorn production path passed homepage, `/health`, demo summary, 400
grid data, Agent status, Chinese and English queries, selected-grid comparison,
`recommend_actions`, intervention-effect refusal, SSE streaming and
provider-unavailable fallback.

Existing regression gates also passed: backend 425 tests, frontend 32 tests and
the existing offline Agent evaluation 50/50. No new benchmark was created.

## Render Dashboard Values

```text
Service type: Web Service
Runtime: Docker
Dockerfile: ./Dockerfile
Health check: /health
Persistent disk: none
Database: none
```

Set the optional GLM values as Render server-side secrets. Never put the API key
in GitHub, `render.yaml`, the frontend bundle, reports or the competition ZIP.

## Known External Gates

The container image must be built once on Render or another Docker host. A real
Render URL, DNS record, external-network smoke test, video, signed commitment
form and numeric team ID remain pending. This report deliberately does not claim
public deployment or final competition submission readiness.

## GitHub Deployment File Lists

`FILES_TO_COMMIT_FOR_DEPLOYMENT`:

- `Dockerfile`
- `.dockerignore`
- `backend/`
- `frontend/`
- `data/processed/`
- `data/provenance/`
- `deployment/start.sh`
- `deployment/.env.example`
- `README.md`, `ENVIRONMENT.md`, `DEPLOYMENT.md`, `pytest.ini`, `.gitignore`

`FILES_NOT_TO_COMMIT`:

- `backend/.env`, `.env`, any provider key or host secret
- `frontend/node_modules/`, `frontend/dist/`, `.venv/`, `venv/`
- `data/raw/`, `data/interim/`, `data/manual/`, caches and logs
- `reports/`, `submission/`, ZIP archives, videos and render PNGs

The current repository has no configured remote and contains legitimate
uncommitted project work. A human-reviewed commit/tag is required before linking
the private repository to Render.
