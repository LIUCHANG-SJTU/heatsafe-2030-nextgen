# HeatSafe 2030 Environment

## Runtime profile

- Deployment model: one stateless container and one public origin
- Backend: Python 3.11, FastAPI, Uvicorn
- Scientific runtime: NumPy, pandas, Rasterio, Shapely and the existing source adapters
- Frontend: Node.js 22 build stage, React 18, Vite 6
- Data: frozen JSON, GeoJSON and provenance artifacts bundled read-only
- Database: not required
- Recommended memory: 1 GB minimum
- Recommended CPU: 1 shared vCPU minimum

The production image does not download or recompute source rasters. It serves the
frozen competition analysis and invokes the optional model provider only for
language understanding and planning.

## Required configuration

No secret is required for deterministic fallback mode. To enable the live GLM
provider, set these server-side variables:

```text
HEATSAFE_AGENT_PROVIDER=openai_compatible
HEATSAFE_AGENT_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
HEATSAFE_AGENT_API_KEY=<server-side secret>
HEATSAFE_AGENT_MODEL=glm-5.3-flash
```

Never expose `HEATSAFE_AGENT_API_KEY` through a `VITE_` variable or commit it to
source control. A sanitized configuration template is provided at
`deployment/.env.example`.

| Variable | Classification | Required | Notes |
|---|---|---|---|
| `APP_ENV` | public configuration | yes | Set to `production` in the image |
| `DATA_MODE` | public configuration | yes | Set to `REAL` for the frozen competition artifacts |
| `PORT` | platform configuration | yes on Render | Injected by Render; local default is 8010 |
| `FORWARDED_ALLOW_IPS` | public configuration | optional | Set to the trusted reverse proxy range |
| `HEATSAFE_AGENT_PROVIDER` | public configuration | optional | `openai_compatible` enables live planning |
| `HEATSAFE_AGENT_BASE_URL` | public configuration | optional | Provider endpoint; no secret |
| `HEATSAFE_AGENT_MODEL` | public configuration | optional | Provider model name |
| `HEATSAFE_AGENT_API_KEY` | server secret | optional | Must stay in Render Secrets and off the client |

## Local development

```bash
python3 -m venv .venv
.venv/bin/pip install -e './backend[test]'
cd frontend
npm ci
npm run build
cd ../backend
../.venv/bin/uvicorn app.production:app --host 127.0.0.1 --port 8010
```

Open `http://127.0.0.1:8010/`. Development with two processes remains available
through `scripts/run_local_demo.sh`.

## Verification

```bash
cd backend
../.venv/bin/python -m pytest
cd ../frontend
npm test -- --run
npm run build
```

The historical unseen-language planning holdout remains `12/18`. It is an Agent
planning generalization boundary, not a scientific-model accuracy measure.
